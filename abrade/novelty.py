"""Novelty weights: how far each claim is from what the field had already written.

The reference for an item has two layers. A random sample of earlier abstracts from the same
stratum stands for the language of the field. The forty closest earlier papers, found through the
arXiv search, stand for related work. A claim that repeats either of them gets a low weight.
"""

from __future__ import annotations

from collections import Counter
from datetime import date, timedelta

import numpy as np

from .arxiv_client import ArxivClient, ArxivError
from .config import DATA, RESULTS, read_jsonl, write_jsonl
from .corpus import load_reference, neighbour_query
from .embed import Embedder
from .metrics import lexical_novelty, novelty_weights
from .text import content_bigrams, content_tokens, sentences


def harvest_neighbours(cfg: dict, client: ArxivClient, split: str, log=print) -> None:
    """The closest earlier papers for every item, from the arXiv search."""
    out = DATA / "reference" / f"neighbours_{split}.jsonl.gz"
    if out.exists():
        return
    rows, tables, empty = [], {}, 0
    for it in read_jsonl(DATA / "items" / f"{split}.jsonl"):
        cell = it["epoch"], it["stratum"]
        if cell not in tables:
            docs = load_reference(*cell)
            tables[cell] = Counter(t for d in docs for t in set(content_tokens(d["abstract"]))), len(docs)
        df, n = tables[cell]
        before = date.fromisoformat(it["published"]) - timedelta(days=1)
        query = neighbour_query(it["title"], it["abstract"], cfg["strata"][it["stratum"]]["categories"], before, df, n)
        try:
            papers, _ = client.query(
                query, max_results=cfg["novelty"]["neighbours_per_item"], sort_by="relevance", sort_order="descending"
            )
        except ArxivError as exc:
            log(f"neighbours {it['id']}: {exc}")
            papers = []
        papers = [p for p in papers if p.id != it["id"]]
        empty += not papers
        rows.append(
            {
                "item": it["id"],
                "neighbours": [{"id": p.id, "title": p.title, "abstract": p.abstract, "published": p.published} for p in papers],
            }
        )
    write_jsonl(out, rows)
    log(f"neighbours {split}: {len(rows)} items, {empty} without neighbours")


def reference_sentences(rows: list[dict]) -> list[str]:
    return [s for r in rows for s in [r["title"], *sentences(r["abstract"])] if len(s) > 25]


def compute(cfg: dict, split: str, log=print, second: bool = True) -> None:
    """One row per claim with the main weight and two alternatives for the sensitivity analysis.

    Without the second embedding model the main weight is the same and the run is much shorter. That
    is enough for the co-authoring stage; the statistics need the full run.
    """
    items = read_jsonl(DATA / "items" / f"{split}.jsonl")
    near = {r["item"]: r["neighbours"] for r in read_jsonl(DATA / "reference" / f"neighbours_{split}.jsonl.gz")}
    models = {"w": Embedder(cfg["novelty"]["embedder"])}
    if second:
        models["w_check"] = Embedder(cfg["novelty"]["embedder_check"])
    k, rows = cfg["novelty"]["top_k"], []
    for cell in dict.fromkeys((it["epoch"], it["stratum"]) for it in items):
        field = load_reference(*cell)
        field_sents = reference_sentences(field)
        field_pairs = set().union(*(content_bigrams(r["abstract"]) for r in field))
        tag = "ref-" + "-".join(cell)
        base = {name: model(field_sents, tag + "-check" * (name == "w_check")) for name, model in models.items()}
        for it in (i for i in items if (i["epoch"], i["stratum"]) == cell):
            claims = [c["text"] for c in it["claims"]]
            near_sents = reference_sentences(near.get(it["id"], []))
            own = {}
            for name, model in models.items():
                ref = np.vstack([base[name], model(near_sents)]) if near_sents else base[name]
                own[name] = novelty_weights(model(claims), ref, k)
            pairs = field_pairs.union(*(content_bigrams(n["abstract"]) for n in near.get(it["id"], [])))
            for i, c in enumerate(it["claims"]):
                rows.append(
                    {
                        "item": it["id"],
                        "cid": c["cid"],
                        **{name: round(float(w[i]), 5) for name, w in own.items()},
                        "w_lex": round(lexical_novelty(content_bigrams(c["text"]), pairs), 5),
                    }
                )
        log(f"novelty {split} {cell[0]}/{cell[1]}: {len(field_sents)} reference sentences")
    write_jsonl(RESULTS / split / "novelty.jsonl", rows)
