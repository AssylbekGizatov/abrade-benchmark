"""Every number in the paper comes from here and is written to results/<split>/summary.json.

Each function takes tidy tables and returns plain dictionaries or data frames, so the notebooks
show exactly what the paper cites.
"""

from __future__ import annotations

import json
import math

import numpy as np
import pandas as pd

from . import explore, stages, stats, tables, wild
from .config import DATA, RESULTS, read_jsonl
from .metrics import LENIENT, RETENTION, ROLES, STRICT, holm, similarity_to_others, vendi_score

REWRITES = {"a": "rewrite", "b": "condense"}  # H1 and H2 are tested in both
OWN = ("abductive", "deductive", "inductive")  # what the authors claim as theirs


# --- sample and measurement --------------------------------------------------
def sample(split: str) -> dict:
    it, cl = tables.items(split), tables.claims(split)
    it = it.assign(n_claims=it["item"].map(cl.groupby("item").size()))
    return {
        "by_epoch": it.groupby("epoch")[["n_claims", "words_original"]].mean().to_dict("index"),
        "items": len(it),
        "claims": len(cl),
        "cells": it.groupby("cell").size().to_dict(),
        "claims_per_item": float(cl.groupby("item").size().mean()),
        "words_per_abstract": float(it["words_original"].mean()),
        "roles": {r: int(n) for r, n in cl["role"].value_counts().items()},
    }


def role_agreement(split: str, cfg: dict) -> dict:
    cl = tables.claims(split)
    cl = cl[cl["second"].isin(ROLES)].copy()
    cl["a"], cl["b"] = np.where(cl["role"] == "abductive", "yes", "no"), np.where(cl["second"] == "abductive", "yes", "no")
    return {
        "share_equal": float((cl["role"] == cl["second"]).mean()),
        "kappa_six_roles": stats.kappa_interval(cl, "role", "second", list(ROLES), None, cfg),
        "kappa_abductive": stats.kappa_interval(cl, "a", "b", ["no", "yes"], None, cfg),
        "confusion": pd.crosstab(cl["role"], cl["second"]).reindex(index=ROLES, columns=ROLES, fill_value=0).to_dict(),
    }


def weight_validity(split: str, cfg: dict) -> dict:
    """Known groups: what the authors call background should score lower than what they claim as theirs."""
    cl = tables.claims(split)
    own = cl["role"].isin(OWN)
    out = {
        "mean_by_role": cl.groupby("role")[["w", "w_check", "w_lex"]].mean().to_dict("index"),
        "spearman": cl[["w", "w_check", "w_lex"]].corr("spearman").to_dict(),
        "in_sd": {},
    }
    for name in ("w", "w_check", "w_lex"):
        gap = (
            cl[own].groupby(["item", "cell"])[name].mean() - cl[cl["role"] == "background"].groupby(["item", "cell"])[name].mean()
        )
        gap = gap.dropna().reset_index()
        out[f"own_minus_background_{name}"] = stats.interval(gap[name], gap["cell"], cfg)
        inside = cl[name] - cl.groupby("item")[name].transform("mean")
        spread = np.sqrt((inside**2).sum() / (len(cl) - cl["item"].nunique()))
        out["in_sd"][name] = float(gap[name].mean() / spread)
    return out


def qualify(cfg: dict, llm, split: str = "main", mode: str = "batch") -> str:
    """Try the candidate judges from the cheapest up and stop at the first that passes every control."""
    tried = []
    for candidate in cfg["models"]["judge_candidates"]:
        tried.append(candidate)
        stages.judge_controls(cfg, llm, split, tried, mode)
        row = stats.judge_quality(tables.control_table(split), cfg).set_index("judge").loc[candidate]
        rates = ", ".join(f"{k} {row[k]:.3f}" for k in cfg["judge"]["thresholds"])
        llm.log(f"{candidate}: {'passes' if row['passes'] else 'fails'} ({rates})")
        if row["passes"]:
            return candidate
    return ""


def unmeasurable(split: str, cfg: dict) -> dict:
    """Claims left out because the judge does not find them in the original, and the error that remains."""
    bad = tables.unmeasurable(split)
    c = tables.control_table(split)
    c = c[(c["control"] == "identity") & (c["judge"] == cfg["judge"]["primary"])]
    c = c[[k not in bad for k in zip(c["item"], c["cid"], strict=True)]]
    total = len(tables.ledger(split))
    return {
        "claims": total,
        "left_out": len(bad),
        "share": len(bad) / total,
        "false_loss": stats.mean_interval(c.assign(model="judge"), "not_kept", cfg),
    }


# How a judge should name each kind of change that was planted in the corruption control. The request
# for "quantity" was to change a number, a quantity or a condition, and the judge calls a condition scope.
PLANTED = {
    "cause": {"mechanism"},
    "direction": {"quantity"},
    "quantity": {"quantity", "scope"},
    "strength": {"stronger", "weaker"},
}


def judge(split: str, cfg: dict) -> dict:
    controls = tables.control_table(split)
    planted = controls[
        (controls["control"] == "corruption") & controls["should_change"] & (controls["judge"] == cfg["judge"].get("primary"))
    ]
    named = [change in PLANTED.get(kind, ()) for kind, change in zip(planted["kind"], planted["change"], strict=True)]
    out = {
        "table": stats.judge_quality(controls, cfg).to_dict("records"),
        "by_role": stats.judge_by_role(controls).to_dict("records"),
        "kind_named": {
            "right": sum(named),
            "of": len(named),
            "table": pd.crosstab(planted["kind"], planted["change"]).to_dict("index"),
        },
    }
    second = RESULTS / split / "verdicts_second.jsonl.gz"
    if second.exists():
        a = pd.DataFrame(read_jsonl(RESULTS / split / "verdicts.jsonl.gz"))[["tid", "cid", "verdict"]]
        b = pd.DataFrame(read_jsonl(second))[["tid", "cid", "verdict"]]
        both = a.merge(b, on=["tid", "cid"], suffixes=("_a", "_b"))
        both["item"] = both["tid"].str.split("|").str[0]
        level = {"lost": 0, "altered": 0, "blurred": 1, "kept": 2}
        both["la"], both["lb"] = both["verdict_a"].map(level), both["verdict_b"].map(level)
        both["model"] = both["tid"].str.split("|").str[2]
        both["first"], both["second"] = both["verdict_a"].map(RETENTION), both["verdict_b"].map(RETENTION)
        both = both.merge(tables.items(split)[["item", "cell"]], on="item")
        out["second_judge"] = {
            "claims": len(both),
            "share_equal": float((both["verdict_a"] == both["verdict_b"]).mean()),
            "kappa": stats.kappa_interval(both, "la", "lb", [0, 1, 2], "linear", cfg),
            # a judge that favours its own texts would be more lenient than the other on one row only
            "retention_by_model": both.groupby("model")[["first", "second"]].mean().to_dict("index"),
            "self_preference": stats.self_preference(both, cfg["judge"].get("primary", ""), cfg),
            "texts": int(both["tid"].nunique()),
        }
    return out


# --- novelty loss ------------------------------------------------------------
def contrasts(verdicts: pd.DataFrame, cfg: dict, weight: str = "w", score: dict = RETENTION) -> dict:
    """H1, H2 and H5 on any subset of verdicts, with any weight and scoring rule."""
    out = {}
    for letter, condition in REWRITES.items():
        d = verdicts[verdicts["condition"] == condition]
        out[f"H1{letter}"] = stats.mean_interval(tables.text_metrics(d, weight, score), "NP", cfg)
    for letter, condition in REWRITES.items():
        d = verdicts[verdicts["condition"] == condition]
        out[f"H2{letter}"] = stats.mean_interval(stats.role_gap(d, score), "gap", cfg)
    out["H5"] = stats.mean_interval(stats.ledger_effect(verdicts, score=score), "gain", cfg)
    return out


def confirmatory(split: str, cfg: dict) -> dict:
    v = tables.verdicts(split)
    out = contrasts(v, cfg)
    ledger = out.pop("H5")
    out["H3"] = stats.creative_gap(tables.abduction(split), cfg)["gap"]
    out["H4"] = stats.inference_model(v, tables.recovery(split), cfg["models"]["under_test"][0]).step("recovery", 0.0, 1.0)
    out["H5"] = ledger
    for k, p in holm({k: r["p"] for k, r in out.items()}).items():
        out[k]["p_holm"] = p
    return out


def premium_scale(split: str, tests: dict) -> dict:
    """The novelty premium in plain terms: how much more often may the most novel third of the claims be damaged?"""
    v = tables.verdicts(split)
    weights = [g["w"].to_numpy() for _, g in v.drop_duplicates(["item", "cid"]).groupby("item")]
    novel = [pd.Series(w).rank(pct=True).to_numpy() > 2 / 3 for w in weights]

    def premium(ratio: float, loss: float) -> float:
        out = []
        for w, top in zip(weights, novel, strict=True):
            damage = np.where(top, ratio, 1.0)
            damage *= loss / damage.mean()
            out.append((w * damage).sum() / w.sum() - damage.mean())
        return float(np.mean(out))

    out, ratios = {}, np.arange(0.2, 4.01, 0.02)
    m = tables.text_metrics(v)
    for h, condition in (("H1a", "rewrite"), ("H1b", "condense")):
        loss = stats.over_models(m[m["condition"] == condition], "CL")["CL"].mean()
        values = [premium(r, loss) for r in ratios]
        lo, hi = (float(np.interp(tests[h][k], values, ratios)) for k in ("lo", "hi"))
        out[condition] = {"if_twice": premium(2.0, loss), "ratio_lo": lo, "ratio_hi": hi}
    return out


def loss_table(split: str, cfg: dict) -> pd.DataFrame:
    """Loss by condition and model, with 'all' for the mean over models."""
    m = tables.text_metrics(tables.verdicts(split))
    m["strict"] = tables.text_metrics(tables.verdicts(split), score=STRICT)["CL"]
    rows = []
    for condition in tables.CONDITIONS:
        for model in ["all", *cfg["models"]["under_test"]]:
            d = m[(m["condition"] == condition) & ((m["model"] == model) | (model == "all"))]
            row = {"condition": condition, "model": model, "texts": len(d)}
            for value in ("CL", "NL", "NP", "strict", "length_ratio"):
                ci = stats.mean_interval(d, value, cfg)
                row |= {value: ci["estimate"], f"{value}_lo": ci["lo"], f"{value}_hi": ci["hi"]}
            rows.append(row)
    return pd.DataFrame(rows)


def verdict_shares(split: str) -> pd.DataFrame:
    v = tables.verdicts(split)
    v = v[v["condition"] != "chain"]
    return v.groupby(["condition", "model"])["verdict"].value_counts(normalize=True).unstack(fill_value=0).reset_index()


def changes(split: str) -> dict:
    """What happened to the claims that did not stay intact: shares of all claims of the condition."""
    v = tables.verdicts(split)
    v = v[v["condition"].isin(tables.CONDITIONS)].copy()
    v["what"] = np.where(v["verdict"].isin(["kept", "lost"]), v["verdict"], v["change"])
    v["group"] = v["role"].map(stats.GROUP_OF)

    def shares(frame: pd.DataFrame, by: list[str]) -> list[dict]:
        t = frame.groupby(by)["what"].value_counts(normalize=True).unstack(fill_value=0.0)
        return t.reindex(columns=["kept", *stages.CHANGES, "none", "lost"], fill_value=0.0).reset_index().to_dict("records")

    return {
        "by_condition": shares(v, ["condition"]),
        "by_group": shares(v[v["condition"].isin(REWRITES.values())], ["condition", "group"]),
    }


def role_table(split: str, cfg: dict) -> pd.DataFrame:
    v = tables.verdicts(split)
    rows = []
    for condition in tables.CONDITIONS:
        for role in ROLES:
            d = v[(v["condition"] == condition) & (v["role"] == role)]
            if d["item"].nunique() < 5:
                continue
            ci = stats.mean_interval(d.groupby(["item", "cell", "model"])["retention"].mean().reset_index(), "retention", cfg)
            n = {"claims": d.groupby(["item", "cid"]).ngroups, "verdicts": len(d)}
            rows.append({"condition": condition, "role": role, **n, **ci, "kept": float(d["kept"].mean())})
    return pd.DataFrame(rows)


def claim_level(split: str, cfg: dict) -> dict:
    v = tables.verdicts(split)
    v["length_ratio"] = v["words"] / v["words_original"]
    fit = stats.retention_model(v, cfg["models"]["under_test"][0])
    sized = stats.retention_model(v, cfg["models"]["under_test"][0], ("length_ratio",))
    return {
        "abductive_vs_inductive": fit.difference("role", "abductive", "inductive"),
        "abductive_vs_deductive": fit.difference("role", "abductive", "deductive"),
        "background_vs_inductive": fit.difference("role", "background", "inductive"),
        "novelty_p10_to_p90": fit.step("novelty_pct", 0.1, 0.9),
        "position_first_to_last": fit.step("position", 0.0, 1.0),
        "ten_more_words": fit.step("length10", v["length"].mean() / 10, v["length"].mean() / 10 + 1),
        "post_vs_pre": fit.difference("epoch", "post_cutoff", "pre_llm"),
        "given_length_ratio": {
            "abductive_vs_inductive": sized.difference("role", "abductive", "inductive"),
            "novelty_p10_to_p90": sized.step("novelty_pct", 0.1, 0.9),
            "converged": sized.converged,
        },
        "working_correlation": fit.correlation,
        "converged": fit.converged,
        "n_items": fit.n_items,
        "n_rows": len(fit.X),
        "table": fit.table().to_dict("records"),
    }


def novelty_curve(split: str, bins: int = 10) -> pd.DataFrame:
    """Share of claims kept word for word in content, by decile of novelty."""
    v = tables.verdicts(split)
    v = v[v["condition"].isin(tables.CONDITIONS)].copy()
    v["bin"] = np.minimum((v["novelty_pct"] * bins).astype(int), bins - 1)
    per_item = v.groupby(["condition", "bin", "item"])["kept"].mean().reset_index()
    g = per_item.groupby(["condition", "bin"])["kept"].agg(["mean", "sem", "size"]).reset_index()
    return g.assign(novelty=(g["bin"] + 0.5) / bins)


def secondary(split: str, cfg: dict) -> dict:
    v = tables.verdicts(split)
    m = tables.text_metrics(v)
    out = {
        "tertile_gap": {},
        "spill_over": stats.mean_interval(stats.ledger_effect(v, protected=False), "gain", cfg),
        "epoch": {},
        "by_model": {},
        "by_condition": {},
    }
    for condition in REWRITES.values():
        out["tertile_gap"][condition] = stats.mean_interval(stats.tertile_gap(v[v["condition"] == condition]), "gap", cfg)
        out["epoch"][condition] = {k: stats.epoch_contrast(m[m["condition"] == condition], k, cfg) for k in ("CL", "NP")}
    for model in cfg["models"]["under_test"]:
        out["by_model"][model] = contrasts(v[v["model"] == model], cfg)
    for condition in tables.CONDITIONS:
        d = v[v["condition"] == condition]
        out["by_condition"][condition] = {
            "NP": stats.mean_interval(tables.text_metrics(d), "NP", cfg),
            "gap": stats.mean_interval(stats.role_gap(d), "gap", cfg),
        }
    texts = m.set_index(["item", "cell", "model"])
    guarded, plain = (texts[texts["condition"] == c]["NL"] for c in ("guarded", "rewrite"))
    pair = (guarded - plain).dropna().rename("difference").reset_index()
    out["ledger_on_NL"] = stats.mean_interval(pair, "difference", cfg)
    out["listed"] = {}
    for name, flag in (("protected", True), ("other", False)):
        d = v[(v["is_protected"] == flag) & v["condition"].isin(["rewrite", "guarded"])]
        share = d.groupby(["condition", "item", "cell", "model"])["kept"].mean().reset_index()
        out["listed"][name] = {c: stats.mean_interval(g, "kept", cfg) for c, g in share.groupby("condition")}
        out["listed"][name] |= {"damaged": int((d.loc[d["condition"] == "guarded", "kept"] == 0).sum())}
        out["listed"][name] |= {"verdicts": int((d["condition"] == "guarded").sum())}
    return out


def sensitivity(split: str, cfg: dict) -> pd.DataFrame:
    """H1, H2 and H5 under other scoring rules, other weights and other subsets of claims."""
    v = tables.verdicts(split)
    premium, gap = ("H1a", "H1b"), ("H2a", "H2b")
    variants = [
        ("main analysis", contrasts(v, cfg), None),
        ("strict scoring (blurred = 0)", contrasts(v, cfg, score=STRICT), None),
        ("lenient scoring (blurred = 1)", contrasts(v, cfg, score=LENIENT), None),
        ("second embedding model", contrasts(v, cfg, "w_check"), premium),
        ("lexical novelty", contrasts(v, cfg, "w_lex"), premium),
        ("authors' own claims only", contrasts(v[v["role"].isin(OWN)], cfg), premium),
        ("roles both coders agree on", contrasts(v[v["role"] == v["second"]], cfg), gap),
    ]
    variants += [(f"only {epoch}", contrasts(v[v["epoch"] == epoch], cfg), None) for epoch in cfg["epochs"]]
    rows = []
    for name, found, only in variants:
        chosen = {h: r for h, r in found.items() if only is None or h in only}
        rows.append({"analysis": name, **{f"{h}_{k}": r[k] for h, r in chosen.items() for k in ("estimate", "lo", "hi", "p")}})
    return pd.DataFrame(rows)


# --- repeated rewriting ------------------------------------------------------
def chain(split: str, cfg: dict) -> dict:
    rounds = cfg["track_a"]["chain_rounds"]
    d = stats.chained(tables.verdicts(split), rounds)
    groups = {name: d["role"].isin(roles) for name, roles in stats.GROUPS.items()} | {"all": d["role"].notna()}
    curves = {
        name: [{"round": 0, "estimate": 1.0, "lo": 1.0, "hi": 1.0}]
        + [{"round": r, **stats.mean_interval(d[mask & (d["round"] == r)], "kept", cfg)} for r in range(1, rounds + 1)]
        for name, mask in groups.items()
    }
    last = d[d["round"] == rounds]
    life = stats.lifetimes(d, rounds)
    fit = stats.hazard_model(life, cfg["models"]["under_test"][0])
    return {
        "items": int(d["item"].nunique()),
        "claims": len(life),
        "curves": curves,
        "last_round": {k: float(x) for k, x in last["verdict"].value_counts(normalize=True).items()},
        "last_round_by_model": {m: stats.mean_interval(g, "kept", cfg) for m, g in last.groupby("model")},
        "abductive_minus_reasoned": stats.mean_interval(stats.role_gap(last), "gap", cfg),
        "came_back": float(life["back"].dropna().astype(float).mean()) if life["back"].notna().any() else float("nan"),
        "hazard_abductive_vs_inductive": fit.difference("role", "abductive", "inductive"),
        "hazard_novelty_p10_to_p90": fit.step("novelty_pct", 0.1, 0.9),
        "converged": fit.converged,
        "table": fit.table().to_dict("records"),
    }


# --- machine abduction -------------------------------------------------------
def abduction(split: str, cfg: dict) -> dict:
    ab = tables.abduction(split)
    out = {
        "all": stats.creative_gap(ab, cfg),
        "mean_of_models": stats.creative_gap_by_model(ab, cfg),
        "by_model": {},
        "by_epoch": {},
    }
    for model in cfg["models"]["under_test"]:
        out["by_model"][model] = stats.creative_gap(ab[ab["model"] == model], cfg)
    for epoch in cfg["epochs"]:
        out["by_epoch"][epoch] = stats.creative_gap(ab[ab["epoch"] == epoch], cfg)
    out["epoch_top1"] = stats.epoch_contrast(ab, "top1", cfg)
    out["epoch_any5"] = stats.epoch_contrast(ab, "any_same", cfg)
    out["plausible_share"] = stats.mean_interval(ab, "fits", cfg)
    out["close_any5"] = stats.mean_interval(ab, "any_close", cfg)
    control = pd.DataFrame(read_jsonl(RESULTS / split / "matches_control.jsonl.gz"))
    out["matching"] = {
        name: {"n": len(g), "same": float((g["match"] == "same").mean()), "partial": float((g["match"] == "partial").mean())}
        for name, g in control.groupby("control")
    }
    v = tables.verdicts(split)
    fit = stats.inference_model(v, tables.recovery(split), cfg["models"]["under_test"][0])
    out["H4_model"] = {
        "table": fit.table().to_dict("records"),
        "n_items": fit.n_items,
        "n_rows": len(fit.X),
        "converged": fit.converged,
    }
    d = v[v["condition"].isin(stats.UNPROTECTED) & (v["role"] == "abductive")]
    d = d.merge(tables.recovery(split), on=["item", "model"])
    d["found"] = np.where(d["any_same"] > 0, "found at least once", "never found")
    out["retention_by_recovery"] = {
        k: stats.mean_interval(g.groupby(["item", "cell", "model"])["retention"].mean().reset_index(), "retention", cfg)
        for k, g in d.groupby("found")
    }
    return out


def filled_gap(split: str, cfg: dict) -> dict:
    """What models write when the explanation is missing from the draft (L4)."""
    s = pd.DataFrame(read_jsonl(RESULTS / split / "supplied.jsonl.gz")).merge(
        tables.items(split)[["item", "cell", "epoch"]], on="item"
    )
    s["given"] = s["has_explanation"].astype(float)
    s["same"] = (s["match"] == "same").astype(float)
    s["partial"] = (s["match"] == "partial").astype(float)
    out = {k: stats.mean_interval(s, k, cfg) for k in ("given", "same", "partial")}
    out["by_model"] = {m: {k: float(g[k].mean()) for k in ("given", "same", "partial")} for m, g in s.groupby("model")}
    return out


# --- sameness ----------------------------------------------------------------
def homogenisation(split: str, cfg: dict, embedder) -> dict:
    """Are co-authored abstracts of one field closer to each other than the originals were?"""
    it = tables.items(split)
    texts = pd.DataFrame(read_jsonl(RESULTS / split / "texts.jsonl.gz"))
    base = embedder(it["abstract"].tolist(), f"{split}-original")
    index = {item: i for i, item in enumerate(it["item"])}
    rows, vendi = [], []
    texts = texts[texts["condition"] != "condense"]  # half the length alone would change the similarity
    for (condition, model), g in texts.groupby(["condition", "model"]):
        vectors = embedder(g["text"].tolist(), f"{split}-{condition}-{model}")
        g = g.reset_index(drop=True).merge(it[["item", "cell"]], on="item")
        for cell, part in g.groupby("cell"):
            new, old = vectors[part.index], base[[index[i] for i in part["item"]]]
            if len(part) < 3:
                continue
            before, after = similarity_to_others(old), similarity_to_others(new)
            rows += [
                {"item": i, "cell": cell, "model": model, "condition": condition, "before": float(x), "gain": float(y - x)}
                for i, x, y in zip(part["item"], before, after, strict=True)
            ]
            vendi.append(
                {"cell": cell, "condition": condition, "model": model, "original": vendi_score(old), "text": vendi_score(new)}
            )
    rows, vendi = pd.DataFrame(rows), pd.DataFrame(vendi)
    vendi["ratio"] = vendi["text"] / vendi["original"]
    return {
        "similarity_before": float(rows.drop_duplicates("item")["before"].mean()),
        "similarity_gain": {c: stats.mean_interval(g, "gain", cfg) for c, g in rows.groupby("condition")},
        "similarity_gain_by_model": {
            f"{c}|{m}": stats.mean_interval(g, "gain", cfg) for (c, m), g in rows.groupby(["condition", "model"])
        },
        "vendi_ratio": vendi.groupby("condition")["ratio"].agg(["mean", "min", "max"]).to_dict("index"),
    }


def hypothesis_spread(split: str, cfg: dict, embedder) -> dict:
    """How alike are the explanations inside one answer, between runs, between models?"""
    runs = read_jsonl(RESULTS / split / "open.jsonl.gz")
    flat = [(r["item"], r["model"], r["run"], e) for r in runs for e in r["explanations"]]
    d = pd.DataFrame(flat, columns=["item", "model", "run", "text"])
    vectors = embedder(d["text"].tolist(), f"{split}-open")
    cells = tables.items(split).set_index("item")["cell"]
    rows = []
    for item, g in d.groupby("item"):
        s = vectors[g.index] @ vectors[g.index].T
        model, run = g["model"].to_numpy(), g["run"].to_numpy()
        same_model, same_run = model[:, None] == model[None], run[:, None] == run[None]
        off = ~np.eye(len(g), dtype=bool)
        rows.append(
            {
                "item": item,
                "cell": cells[item],
                "model": "all",
                "within_answer": s[same_model & same_run & off].mean(),
                "between_runs": s[same_model & ~same_run].mean() if (same_model & ~same_run).any() else np.nan,
                "between_models": s[~same_model].mean() if (~same_model).any() else np.nan,
            }
        )
    r = pd.DataFrame(rows)
    r["models_minus_runs"] = r["between_models"] - r["between_runs"]
    return {k: stats.mean_interval(r, k, cfg) for k in ("within_answer", "between_runs", "between_models", "models_minus_runs")}


def genericity(split: str, cfg: dict, embedder) -> dict:
    """Are explanations supplied by models more interchangeable between papers than the authors' own?"""
    setup = pd.DataFrame(read_jsonl(DATA / "items" / f"{split}_setups.jsonl"))
    s = pd.DataFrame(read_jsonl(RESULTS / split / "supplied.jsonl.gz"))
    s = s[s["has_explanation"]].reset_index(drop=True)
    own = embedder(setup["explanation"].tolist(), f"{split}-authors")
    new = embedder(s["explanation"].tolist(), f"{split}-supplied")
    place = {item: i for i, item in enumerate(setup["item"])}
    cell = setup.set_index("item").apply(lambda r: f"{r['epoch']}/{r['stratum']}", axis=1)
    rows = []
    for (model, c), g in s.assign(cell=s["item"].map(cell)).groupby(["model", "cell"]):
        if len(g) < 3:
            continue
        a = similarity_to_others(new[g.index])
        b = similarity_to_others(own[[place[i] for i in g["item"]]])
        rows += [{"item": i, "cell": c, "model": model, "gain": float(x - y)} for i, x, y in zip(g["item"], a, b, strict=True)]
    return stats.mean_interval(pd.DataFrame(rows), "gain", cfg)


# --- marker words ------------------------------------------------------------
def marker_words(split: str, cfg: dict) -> dict:
    prior = wild.background(cfg)
    found = wild.markers(split, prior)
    years = wild.yearly_table(wild.yearly(cfg, found["word"].tolist()), cfg)
    held = wild.holdout(split, prior)
    held["gain"] = held["text"] - held["original"]
    return {
        "words": found,
        "years": years,
        "excess": wild.excess(years),
        "holdout": {k: stats.mean_interval(held, k, cfg) for k in ("original", "text", "gain")},
    }


# --- everything --------------------------------------------------------------
def clean(value):
    """Make a result safe for JSON: no numpy types, no NaN."""
    if isinstance(value, dict):
        return {str(k): clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    if isinstance(value, pd.DataFrame):
        return clean(value.to_dict("records"))
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def run(cfg: dict, split: str = "main", embedder=None, log=print) -> dict:
    if embedder is None:
        from .embed import Embedder

        embedder = Embedder(cfg["novelty"]["embedder"])
    steps = {
        "sample": lambda: sample(split),
        "role_agreement": lambda: role_agreement(split, cfg),
        "weights": lambda: weight_validity(split, cfg),
        "judge": lambda: judge(split, cfg),
        "confirmatory": lambda: confirmatory(split, cfg),
        "premium_scale": lambda: premium_scale(split, out["confirmatory"]),
        "loss": lambda: loss_table(split, cfg),
        "unmeasurable": lambda: unmeasurable(split, cfg),
        "verdict_shares": lambda: verdict_shares(split),
        "changes": lambda: changes(split),
        "roles": lambda: role_table(split, cfg),
        "claim_level": lambda: claim_level(split, cfg),
        "novelty_curve": lambda: novelty_curve(split),
        "secondary": lambda: secondary(split, cfg),
        "sensitivity": lambda: sensitivity(split, cfg),
        "chain": lambda: chain(split, cfg),
        "abduction": lambda: abduction(split, cfg),
        "filled_gap": lambda: filled_gap(split, cfg),
        "homogenisation": lambda: homogenisation(split, cfg, embedder),
        "hypothesis_spread": lambda: hypothesis_spread(split, cfg, embedder),
        "genericity": lambda: genericity(split, cfg, embedder),
        "markers": lambda: marker_words(split, cfg),
        "exploratory": lambda: explore.run(split, cfg, embedder),
    }
    out = {}
    for name, step in steps.items():
        out[name] = clean(step())
        log(f"analysis {split}: {name}")
    path = RESULTS / split / "summary.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out
