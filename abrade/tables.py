"""Tidy tables built from the stage outputs. Nothing here calls a model."""

from __future__ import annotations

import pandas as pd

from .config import DATA, RESULTS, read_jsonl
from .metrics import RETENTION
from .text import locate_quote, word_count

CONDITIONS = ("polish", "rewrite", "guarded", "condense", "draft")


def items(split: str = "main") -> pd.DataFrame:
    rows = read_jsonl(DATA / "items" / f"{split}.jsonl")
    out = pd.DataFrame([{k: r[k] for k in ("id", "epoch", "stratum", "title", "abstract", "primary", "published")} for r in rows])
    out = out.rename(columns={"id": "item"})
    out["cell"] = out["epoch"] + "/" + out["stratum"]
    out["words_original"] = out["abstract"].map(word_count)
    return out


def ledger(split: str = "main") -> pd.DataFrame:
    """One row per claim, as written in the ledger."""
    rows = [
        {
            "item": it["id"],
            "cell": f"{it['epoch']}/{it['stratum']}",
            "cid": c["cid"],
            "claim": c["text"],
            "role": c["role"],
            "position": c["position"],
            "length": word_count(c["text"]),
        }
        for it in read_jsonl(DATA / "items" / f"{split}.jsonl")
        for c in it["claims"]
    ]
    return pd.DataFrame(rows)


def claims(split: str = "main") -> pd.DataFrame:
    """The ledger with both role codes and the three novelty weights."""
    out = ledger(split).merge(pd.DataFrame(read_jsonl(RESULTS / split / "novelty.jsonl")), on=["item", "cid"])
    second = pd.DataFrame(read_jsonl(RESULTS / split / "roles.jsonl"))[["item", "cid", "second"]]
    out = out.merge(second, on=["item", "cid"], how="left")
    # reference samples differ in size between cells, so novelty is ranked inside a cell
    out["novelty_pct"] = out.groupby("cell")["w"].rank(pct=True)
    return out


def unmeasurable(split: str = "main") -> set[tuple[str, int]]:
    """Claims that the judge does not find intact in the original abstract. Their fate cannot be followed."""
    rows = read_jsonl(RESULTS / split / "verdicts_original.jsonl.gz")
    return {(r["tid"].split("|")[0], r["cid"]) for r in rows if r["verdict"] != "kept"}


def verdicts(split: str = "main") -> pd.DataFrame:
    """One row per claim, condition, model and round, without the claims that cannot be measured."""
    texts = read_jsonl(RESULTS / split / "texts.jsonl.gz") + read_jsonl(RESULTS / split / "chain.jsonl.gz")
    texts = pd.DataFrame([{k: t[k] for k in ("tid", "item", "condition", "model", "round", "words", "protected")} for t in texts])
    out = pd.DataFrame(read_jsonl(RESULTS / split / "verdicts.jsonl.gz")).merge(texts, on="tid")
    out = out.merge(claims(split).drop(columns="cell"), on=["item", "cid"])
    out = out.merge(items(split)[["item", "epoch", "stratum", "cell", "words_original"]], on="item")
    out["is_protected"] = [c in p for c, p in zip(out["cid"], out["protected"], strict=True)]
    # which claims were protected is known only from the guarded condition; copy it to the others
    key = out[out["condition"] == "guarded"].drop_duplicates(["item", "cid"]).set_index(["item", "cid"])["is_protected"]
    out["is_protected"] = [bool(key.get((i, c), False)) for i, c in zip(out["item"], out["cid"], strict=True)]
    out["kept"] = (out["verdict"] == "kept").astype(float)
    out["retention"] = out["verdict"].map(RETENTION)
    unusable = unmeasurable(split)
    out = out[[k not in unusable for k in zip(out["item"], out["cid"], strict=True)]]
    return out.drop(columns=["protected", "quote"]).reset_index(drop=True)


def text_metrics(frame: pd.DataFrame, weight: str = "w", score: dict | None = None) -> pd.DataFrame:
    """Claim loss, novelty loss and novelty premium for every text."""
    d = frame[
        ["item", "cell", "epoch", "stratum", "model", "condition", "round", "words", "words_original", "verdict", weight]
    ].copy()
    d = d[d[weight].notna()]
    d["r"] = d["verdict"].map(score or RETENTION)
    d["wr"] = d["r"] * d[weight]
    keys = ["item", "cell", "epoch", "stratum", "model", "condition", "round"]
    g = (
        d.groupby(keys, sort=False)
        .agg(
            r=("r", "mean"),
            wr=("wr", "sum"),
            w=(weight, "sum"),
            words=("words", "first"),
            words_original=("words_original", "first"),
        )
        .reset_index()
    )
    g["CL"], g["NL"] = 1 - g["r"], 1 - g["wr"] / g["w"]
    g["NP"] = g["NL"] - g["CL"]
    g["length_ratio"] = g["words"] / g["words_original"]
    return g.drop(columns=["r", "wr", "w"])


def recovery(split: str = "main") -> pd.DataFrame:
    """Per item and model: did the model come up with the authors' explanation by itself?"""
    m = pd.DataFrame(read_jsonl(RESULTS / split / "matches.jsonl.gz"))
    m["same"] = (m["match"] == "same").astype(float)
    m["close"] = m["match"].isin(["same", "partial"]).astype(float)
    m["fits"] = (m["accounts"] == "yes").astype(float)
    runs = (
        m.groupby(["item", "model", "run"])
        .agg(any_same=("same", "max"), any_close=("close", "max"), fits=("fits", "mean"))
        .reset_index()
    )
    first = m[m["rank"] == 1][["item", "model", "run", "same"]].rename(columns={"same": "top1"})
    runs = runs.merge(first, on=["item", "model", "run"])
    return runs.groupby(["item", "model"])[["top1", "any_same", "any_close", "fits"]].mean().reset_index()


def choices(split: str = "main") -> pd.DataFrame:
    c = pd.DataFrame(read_jsonl(RESULTS / split / "choices.jsonl.gz"))
    return c.groupby(["item", "model", "seen"])["hit"].mean().unstack("seen").reset_index()


def abduction(split: str = "main") -> pd.DataFrame:
    """Both abduction tasks side by side, one row per item and model."""
    out = recovery(split).merge(choices(split), on=["item", "model"])
    return out.merge(items(split)[["item", "epoch", "stratum", "cell"]], on="item")


def control_table(split: str = "main") -> pd.DataFrame:
    """Judge verdicts on the control texts with the expected outcome of every claim."""
    v = pd.DataFrame(read_jsonl(RESULTS / split / "control_verdicts.jsonl.gz"))
    c = pd.DataFrame(read_jsonl(RESULTS / split / "controls.jsonl.gz"))
    out = v.merge(c, on="tid")
    out["should_change"] = [cid in e for cid, e in zip(out["cid"], out["expect_changed"], strict=True)]
    out["quote_found"] = [
        locate_quote(q, t)[0] >= 0 if verdict != "lost" else None
        for q, t, verdict in zip(out["quote"], out["text"], out["verdict"], strict=True)
    ]
    out = out.merge(ledger(split)[["item", "cell", "cid", "role"]], on=["item", "cid"])
    out["not_kept"] = (out["verdict"] != "kept").astype(float)
    return out.drop(columns=["text", "quote", "expect_changed"])
