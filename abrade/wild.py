"""Traces of polishing in arXiv abstracts, year by year. Descriptive, no causal claim.

The benchmark holds pairs of texts with the same content: an abstract and its co-authored
versions. Words that are more frequent in the second kind are markers of style, not of topic.
The rate of these words in random samples of arXiv abstracts since 2010 shows how far that style
has spread outside the laboratory.
"""

from __future__ import annotations

from collections import Counter, defaultdict

import numpy as np
import pandas as pd

from .config import RESULTS, cells, read_jsonl
from .corpus import EXPLANATION_CUES, load_reference
from .metrics import bootstrap
from .text import STOPWORDS, words


def tokens(text: str) -> list[str]:
    return [w.lower() for w in words(text) if len(w) > 2 and not w[0].isdigit()]


def log_odds(a: Counter, b: Counter, prior: Counter, strength: float = 1000.0) -> dict[str, float]:
    """z-scores of the log-odds ratio with an informative Dirichlet prior (Monroe et al., 2008).

    Positive values: the word is over-represented in `a`.
    """
    total_prior = sum(prior.values())
    na, nb = sum(a.values()), sum(b.values())
    out = {}
    for w in set(a) | set(b):
        alpha = strength * (prior.get(w, 0) + 0.5) / total_prior
        ya, yb = a.get(w, 0) + alpha, b.get(w, 0) + alpha
        delta = np.log(ya / (na + strength - ya)) - np.log(yb / (nb + strength - yb))
        out[w] = float(delta / np.sqrt(1 / ya + 1 / yb))
    return out


def background(cfg: dict) -> Counter:
    """Word counts of the literature before language models, used as the prior."""
    out = Counter()
    for epoch, stratum in cells(cfg):
        if epoch == "pre_llm":
            for r in load_reference(epoch, stratum):
                out.update(tokens(r["abstract"]))
    return out


def _papers(split: str) -> pd.DataFrame:
    from .tables import items

    it = items(split)
    return it[it["epoch"] == "pre_llm"].reset_index(drop=True)


def _texts(split: str, wanted) -> list[dict]:
    rows = read_jsonl(RESULTS / split / "texts.jsonl.gz")
    return [t for t in rows if t["item"] in wanted and t["condition"] in ("polish", "rewrite")]


def markers(split: str, prior: Counter, top: int = 40, min_items: int = 6, half: int | None = None) -> pd.DataFrame:
    """Words that polishing and rewriting add, learned on papers written before LLMs.

    A word qualifies if it appears in the outputs for at least `min_items` papers whose original did
    not contain it. `half` restricts learning to every second paper for a hold-out check.
    """
    it = _papers(split)
    if half is not None:
        it = it[it.index % 2 == half]
    original = {r.item: tokens(r.abstract) for r in it.itertuples()}
    texts = _texts(split, original)
    per_item = Counter(t["item"] for t in texts)
    new, old, added = Counter(), Counter(), defaultdict(set)
    for t in texts:
        toks = tokens(t["text"])
        for w, n in Counter(toks).items():
            new[w] += n / per_item[t["item"]]  # every paper weighs the same on both sides
            if w not in original[t["item"]]:
                added[w].add(t["item"])
    for toks in original.values():
        old.update(toks)
    z = log_odds(new, old, prior)
    rows = [
        {"word": w, "z": s, "papers": len(added[w])} for w, s in z.items() if len(added[w]) >= min_items and w not in STOPWORDS
    ]
    table = pd.DataFrame(rows, columns=["word", "z", "papers"])
    return table.sort_values("z", ascending=False).head(top).reset_index(drop=True)


def holdout(split: str, prior: Counter) -> pd.DataFrame:
    """Rate of marker words in papers that were not used to find them: original against co-authored."""
    it, rows = _papers(split), []
    for half in (0, 1):
        chosen = set(markers(split, prior, min_items=4, half=half)["word"])
        rate = lambda text: 1000 * np.mean([w in chosen for w in tokens(text)])  # noqa: B023, E731
        rest = it[it.index % 2 != half]
        texts = defaultdict(list)
        for t in _texts(split, set(rest["item"])):
            texts[t["item"]].append(rate(t["text"]))
        rows += [
            {"item": r.item, "cell": r.cell, "original": rate(r.abstract), "text": float(np.mean(texts[r.item]))}
            for r in rest.itertuples()
            if texts[r.item]
        ]
    return pd.DataFrame(rows)


def yearly(cfg: dict, marker_words: list[str]) -> pd.DataFrame:
    """Marker words per 1,000 words, and share of abstracts with explanation cues, by year."""
    chosen, rows = set(marker_words), []
    for epoch, stratum in cells(cfg):
        for d in load_reference(epoch, stratum):  # random samples; candidates were filtered for explanation cues
            toks = tokens(d["abstract"])
            hits = sum(t in chosen for t in toks)
            rows.append(
                {
                    "year": int(d["published"][:4]),
                    "stratum": stratum,
                    "epoch": epoch,
                    "words": len(toks),
                    "hits": hits,
                    "any": hits > 0,
                    "cue": bool(EXPLANATION_CUES.search(d["abstract"])),
                }
            )
    return pd.DataFrame(rows)


def yearly_table(frame: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Rates by year with equal weight for every stratum."""
    rows = []
    for year, g in frame.groupby("year"):
        data = g[["hits", "words"]].to_numpy(float)
        ci = bootstrap(data, g["stratum"], lambda x: 1000 * x[..., 0].sum(1) / x[..., 1].sum(1), n=2000, seed=cfg["seed"])
        share = bootstrap(g["any"].to_numpy(float), g["stratum"], n=2000, seed=cfg["seed"])
        rows.append(
            {
                "year": int(year),
                "abstracts": len(g),
                "rate": ci["estimate"],
                "lo": ci["lo"],
                "hi": ci["hi"],
                "any": share["estimate"],
                "any_lo": share["lo"],
                "any_hi": share["hi"],
                "cue": float(g["cue"].mean()),
            }
        )
    return pd.DataFrame(rows)


def excess(table: pd.DataFrame, baseline: tuple[int, int] = (2018, 2021)) -> pd.DataFrame:
    """Share of abstracts with a marker beyond what the years before ChatGPT predict.

    A lower bound on the share of processed abstracts, in the spirit of excess-vocabulary studies.
    """
    base = table[table["year"].between(*baseline)]["any"].mean()
    out = table[table["year"] > baseline[1]].copy()
    out["excess"] = (out["any"] - base) / (1 - base)
    return out[["year", "excess"]]
