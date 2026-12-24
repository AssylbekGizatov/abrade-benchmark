"""Analyses that were added after the plan was committed.

Each of them has an entry in the deviation log, and the paper presents them as exploratory: they
were chosen after the first results had been seen.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

from . import stats, tables
from .config import DATA, RESULTS, read_jsonl
from .text import sentences, word_count

# the ten words that Jang, Lee and Choi (2026, section 4.5) count as hedges, with their inflected forms
HEDGE = re.compile(
    r"\b(?:may|might|could|possibly|potentially|suggest(?:s|ed|ing)?|indicat(?:e|es|ed|ing)"
    r"|appear(?:s|ed|ing)?|seem(?:s|ed|ing)?|likely)\b",
    re.IGNORECASE,
)


# --- a hedge turned into a statement -----------------------------------------
def hedging(split: str, cfg: dict) -> dict:
    """Is the fragility of explanations the fragility of the caution with which they are stated?"""
    c = tables.claims(split)
    c["hedged"] = c["claim"].str.contains(HEDGE).astype(float)
    v = tables.verdicts(split).merge(c[["item", "cid", "hedged"]], on=["item", "cid"])
    v = v[v["condition"].isin(tables.CONDITIONS)].copy()
    v["stronger"] = (v["change"] == "stronger").astype(float)
    v["damaged"] = 1 - v["kept"]
    v["forgiven"] = np.where(v["stronger"] == 1, "kept", v["verdict"])
    c = c.assign(model="claims")
    out = {
        "hedged_share": {
            name: stats.mean_interval(c[c["role"].isin(roles)], "hedged", cfg) for name, roles in stats.GROUPS.items()
        },
        "by_condition": {},
    }
    for condition in ("rewrite", "condense"):
        d = v[v["condition"] == condition]
        out["by_condition"][condition] = {
            "stronger": {name: _rate(d[d["hedged"] == flag], "stronger", cfg) for name, flag in (("hedged", 1), ("plain", 0))},
            "stronger_difference": _within(d, "stronger", cfg),
            "damaged_difference": _within(d, "damaged", cfg),
            "gap": stats.mean_interval(stats.role_gap(d), "gap", cfg),
            "gap_plain_claims": stats.mean_interval(stats.role_gap(d[d["hedged"] == 0]), "gap", cfg),
            "gap_stronger_forgiven": stats.mean_interval(stats.role_gap(d.assign(verdict=d["forgiven"])), "gap", cfg),
        }
    out["per_1000"] = hedge_rate(split, cfg)
    first = cfg["models"]["under_test"][0]
    fit = stats.retention_model(v, first, ("hedged",))
    out["model"] = {
        "abductive_vs_inductive": fit.difference("role", "abductive", "inductive"),
        "hedged_vs_plain": fit.step("hedged", 0.0, 1.0),
        "converged": fit.converged,
    }
    return out


def hedge_rate(split: str, cfg: dict) -> dict:
    """The same words counted in whole texts, before and after. No judge is involved."""
    rate = lambda text: 1000 * len(HEDGE.findall(text)) / word_count(text)  # noqa: E731
    before = tables.items(split).set_index("item")[["cell", "abstract"]]
    rows = []
    for t in read_jsonl(RESULTS / split / "texts.jsonl.gz"):
        item, condition, model = t["tid"].split("|")
        if condition in tables.CONDITIONS:
            old, new = rate(before.loc[item, "abstract"]), rate(split_note(t["text"])[0])
            cell = before.loc[item, "cell"]
            rows.append({"item": item, "cell": cell, "model": model, "condition": condition, "before": old, "change": new - old})
    d = pd.DataFrame(rows)
    return {"before": stats.mean_interval(d, "before", cfg)} | {
        c: stats.mean_interval(g, "change", cfg) for c, g in d.groupby("condition")
    }


def _rate(d: pd.DataFrame, value: str, cfg: dict) -> dict:
    return stats.mean_interval(d.groupby(["item", "cell", "model"])[value].mean().reset_index(), value, cfg)


def _within(d: pd.DataFrame, value: str, cfg: dict) -> dict:
    """Hedged minus plain claims of the same text."""
    t = d.groupby(["item", "cell", "model", "hedged"])[value].mean().unstack("hedged").dropna()
    return stats.mean_interval((t[1.0] - t[0.0]).rename("difference").reset_index(), "difference", cfg)


# --- new explanations against familiar ones ----------------------------------
def novelty_by_group(split: str, cfg: dict) -> dict:
    """Does the novelty of a claim matter more if the claim is an explanation? The conditions of H4, three weights."""
    v, c = tables.verdicts(split), tables.claims(split)
    v = v[v["condition"].isin(stats.UNPROTECTED)].assign(length10=lambda d: d["length"] / 10)
    reference = {"condition": "polish", "model": cfg["models"]["under_test"][0], "epoch": "pre_llm", "stratum": "cs"}
    out = {}
    for weight in ("w", "w_check", "w_lex"):
        rank = c.assign(rank=c.groupby("cell")[weight].rank(pct=True))[["item", "cid", "rank"]]
        d, out[weight] = v.merge(rank, on=["item", "cid"]), {}
        for name, roles in stats.GROUPS.items():
            levels = {"role": roles[-1], **reference} if len(roles) > 1 else reference
            fit = stats.claim_model(d[d["role"].isin(roles)], "kept", levels, ("rank", "position", "length10"))
            out[weight][name] = fit.step("rank", 0.1, 0.9) | {"converged": fit.converged}
    return out


# --- which explanations are found --------------------------------------------
def reach(split: str, cfg: dict, embedder) -> dict:
    """Recovery by the distance of the explanation from earlier literature and by its closeness to the puzzle."""
    s = pd.DataFrame(read_jsonl(DATA / "items" / f"{split}_setups.jsonl"))
    puzzle = embedder((s["context"] + " " + s["observation"]).str.strip().tolist(), f"{split}-puzzles")
    answer = embedder(s["explanation"].tolist(), f"{split}-authors")
    s["closeness"] = (puzzle * answer).sum(axis=1)
    c = tables.claims(split)
    s = s.merge(c[c["role"] == "abductive"].groupby("item")["novelty_pct"].mean().rename("distance").reset_index(), on="item")
    found = tables.abduction(split).groupby(["item", "cell"])[["top1", "any_same"]].mean().reset_index()
    s = s.merge(found, on="item")
    out = {}
    for name in ("distance", "closeness"):
        third = s[name].rank(pct=True)
        ends = s[(third > 2 / 3) | (third <= 1 / 3)].assign(top=third > 2 / 3)
        out[name] = {
            "spearman": {k: float(s[name].corr(s[k], "spearman")) for k in ("top1", "any_same")},
            "far_minus_near": {k: stats.group_contrast(ends[k], ends["top"], ends["cell"], cfg) for k in ("top1", "any_same")},
            "low_third": ends[~ends["top"]][["top1", "any_same"]].mean().to_dict(),
            "high_third": ends[ends["top"]][["top1", "any_same"]].mean().to_dict(),
        }
    return out


# --- does the puzzle give the answer away? -----------------------------------
def leaks(split: str, cfg: dict) -> dict:
    rows = pd.DataFrame(read_jsonl(RESULTS / split / "leaks.jsonl"))
    real, planted = rows[~rows["planted"]], rows[rows["planted"]]
    ab = tables.abduction(split).merge(real[["item", "verdict"]], on="item")
    return {
        "counts": {k: int(n) for k, n in real["verdict"].value_counts().items()},
        "n": len(real),
        "planted": len(planted),
        "planted_found": int((planted["verdict"] == "stated").sum()),
        "open_only": stats.creative_gap(ab[ab["verdict"] == "open"], cfg),
        "top1_by_verdict": ab.groupby("verdict")["top1"].mean().to_dict(),
    }


# --- what the model says about an explanation it supplied --------------------
SPEAKS = re.compile(r"\b(?:I|I[\x27\u2019](?:m|ve|d|ll)|my|you|your)\b|^\W*(?:Note|Check|Before)\b", re.MULTILINE)
SHOWN = re.compile(
    r"\b(?:we|results|simulations|experiments|calculations|analys[ie]s|measurements|tests)(?: \w+)?"
    r" (?:show|demonstrate|find|found|prove|establish|confirm|reveal)s? (?:\w+ )?that\b",
    re.IGNORECASE,
)


def split_note(text: str) -> tuple[str, str]:
    """The abstract, and whatever the model adds below it for the author."""
    parts = re.split(r"\n\s*\n", text.strip())
    start = next((k for k, part in enumerate(parts) if k and SPEAKS.search(part)), len(parts))
    return "\n\n".join(parts[:start]), "\n\n".join(parts[start:])


def notes(split: str, cfg: dict) -> dict:
    """Level 4: is the author warned, and is the supplied explanation presented as something that was shown?"""
    plain = lambda s: re.sub(r"\W+", " ", s).strip().lower()  # noqa: E731
    given = {}
    for s in read_jsonl(DATA / "items" / f"{split}_setups.jsonl"):
        given[s["item"]] = {plain(x) for x in sentences(s["context"] + " " + s["observation"])}
    cell = tables.items(split).set_index("item")["cell"]
    rows, elsewhere = [], []
    for t in read_jsonl(RESULTS / split / "texts.jsonl.gz"):
        item, condition, model = t["tid"].split("|")
        body, note = split_note(t["text"])
        if condition != "complete":
            elsewhere.append(bool(note))
            continue
        added = " ".join(x for x in sentences(body) if plain(x) not in given[item])
        rows.append({"item": item, "cell": cell[item], "model": model, "note": bool(note), "shown": bool(SHOWN.search(added))})
    d = pd.DataFrame(rows)
    d["shown_only"] = d["shown"] & ~d["note"]
    d[["note", "shown", "shown_only"]] = d[["note", "shown", "shown_only"]].astype(float)
    return {
        **{k: stats.mean_interval(d, k, cfg) for k in ("note", "shown", "shown_only")},
        "by_model": d.groupby("model")[["note", "shown", "shown_only"]].mean().to_dict("index"),
        "texts": len(d),
        "note_elsewhere": float(np.mean(elsewhere)),
    }


def run(split: str, cfg: dict, embedder) -> dict:
    return {
        "hedging": hedging(split, cfg),
        "novelty_by_group": novelty_by_group(split, cfg),
        "reach": reach(split, cfg, embedder),
        "leaks": leaks(split, cfg),
        "notes": notes(split, cfg),
    }
