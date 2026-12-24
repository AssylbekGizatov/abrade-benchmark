"""Numbers for the text. The paper and the README are templates; every figure in them comes from here.

A template holds expressions in double braces, for example {{pct(f['role_equal'])}}. A missing number
raises an error, so a text cannot be built with a gap or a number typed by hand.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import date

import pandas as pd

from .config import DATA, PROMPTS, RESULTS, ROOT, cells, load_config, read_jsonl
from .metrics import ROLES
from .text import locate_quote, sentences

NAMES = {
    "claude-opus-5-6": "Claude Opus 5.6",
    "claude-opus-5-5": "Claude Opus 5.5",
    "claude-sonnet-5-6": "Claude Sonnet 5.6",
    "claude-haiku-5-5": "Claude Haiku 5.5",
}
CONDITIONS = {
    "polish": "L1 polish",
    "rewrite": "L2 rewrite",
    "guarded": "L2g guarded rewrite",
    "condense": "L2c condense",
    "draft": "L3 draft",
}
MINUS = "\u2212"


# --- formatting --------------------------------------------------------------
def _sign(text: str) -> str:
    """A real minus sign, and none before a value that rounds to zero."""
    text = re.sub(r"(?<![\d.])-(0(?:\.0+)?)(?![\d.])", r"\1", text)
    return re.sub(r"(?<![\d.])-(?=[\d.])", MINUS, text)


def num(x) -> str:
    return _sign(f"{x:,.0f}")


def dec(x, d: int = 2) -> str:
    return _sign(f"{x:.{d}f}")


def pct(x, d: int = 0) -> str:
    return _sign(f"{100 * x:.{d}f}%")


def points(x, d: int = 1) -> str:
    return _sign(f"{100 * x:.{d}f}")


def ci(r: dict, d: int = 2) -> str:
    return _sign(f"{r['estimate']:.{d}f} [{r['lo']:.{d}f}, {r['hi']:.{d}f}]")


def ci_pct(r: dict, d: int = 1) -> str:
    return _sign(f"{100 * r['estimate']:.{d}f}% [{100 * r['lo']:.{d}f}, {100 * r['hi']:.{d}f}]")


def ci_points(r: dict, d: int = 1) -> str:
    """A difference between shares, in percentage points."""
    return _sign(f"{100 * r['estimate']:.{d}f} points [{100 * r['lo']:.{d}f}, {100 * r['hi']:.{d}f}]")


def pval(p: float) -> str:
    return "<\u00a0.001" if p < 0.001 else f"{p:.3f}".lstrip("0")


def model(name: str) -> str:
    return NAMES.get(name, name)


def short(name: str) -> str:
    return model(name).removeprefix("Claude ")


def day(iso: str) -> str:
    return f"{int(iso[8:])} {date.fromisoformat(iso):%B %Y}"


def days(first: str, last: str) -> str:
    """24 December 2026; 24 and 25 December 2026; 24 to 28 December 2026."""
    if first == last:
        return day(first)
    if first[:7] != last[:7]:
        return f"{day(first)} to {day(last)}"
    gap = (date.fromisoformat(last) - date.fromisoformat(first)).days
    return f"{int(first[8:])} {'and' if gap == 1 else 'to'} {day(last)}"


def repository() -> str:
    found = re.search(r"^repository-code:\s*\"?([^\s\"]+)", (ROOT / "CITATION.cff").read_text(encoding="utf-8"), re.M)
    return f"at <{found[1]}>" if found else "in the repository that accompanies this paper"


# --- facts -------------------------------------------------------------------
def counts(split: str = "main") -> dict:
    """Sizes of everything that was collected, for the text and for the data-flow diagram."""
    cfg = load_config()
    flow = [r for p in sorted((DATA / "candidates" / "flow").glob("*.jsonl")) for r in read_jsonl(p)]
    screening = read_jsonl(RESULTS / "flow_screening.jsonl")
    items = read_jsonl(DATA / "items" / f"{split}.jsonl")
    rejected = Counter(r["reason"] for r in read_jsonl(RESULTS / f"flow_ledger_{split}.jsonl"))
    without = Counter(r["reason"] for r in read_jsonl(RESULTS / f"flow_setups_{split}.jsonl"))
    return {
        "candidates_harvested": sum(r["harvested"] for r in flow),
        "candidates_passed": sum(r["passed"] for r in flow),
        "reference": sum(len(read_jsonl(DATA / "reference" / f"{e}_{s}.jsonl.gz")) for e, s in cells(cfg)),
        "neighbours": sum(len(r["neighbours"]) for r in read_jsonl(DATA / "reference" / f"neighbours_{split}.jsonl.gz")),
        "screened": sum(r["screened"] for r in screening),
        "qualified": sum(r.get("qualified", 0) for r in screening),
        "items": len(items),
        "claims": sum(len(i["claims"]) for i in items),
        "setups": len(read_jsonl(DATA / "items" / f"{split}_setups.jsonl")),
        "texts": len(read_jsonl(RESULTS / split / "texts.jsonl.gz")) + len(read_jsonl(RESULTS / split / "chain.jsonl.gz")),
        "verdicts": len(read_jsonl(RESULTS / split / "verdicts.jsonl.gz")),
        "ledger_rejected": sum(rejected.values()),
        "ledger_no_abduction": rejected["no abductive claim"],
        "setups_no_puzzle": without["no puzzle without the explanation"],
        "setups_few_rivals": without["fewer than three rivals"],
        "setups_declined": without["request declined by the model"],
    }


def facts(split: str = "main") -> dict:
    cfg = load_config()
    s = json.loads((RESULTS / split / "summary.json").read_text(encoding="utf-8"))
    ledger = read_jsonl(RESULTS / "ledger.jsonl")
    n = counts(split)
    controls = read_jsonl(RESULTS / split / "controls.jsonl.gz")
    dates = sorted({r["day"] for r in ledger})
    for name, fit in (("claim-level", s["claim_level"]), ("H4", s["abduction"]["H4_model"]), ("chain", s["chain"])):
        if not fit["converged"]:
            raise ValueError(f"the {name} model did not converge; its numbers must not be cited")
    primary = cfg["judge"].get("primary", "")
    judge = next((r for r in s["judge"]["table"] if r["judge"] == primary), None)
    return {
        **n,
        "s": s,
        "cfg": cfg,
        "per_cell": cfg["sample"]["items_per_cell"],
        "claims_per_item": s["sample"]["claims_per_item"],
        "words": s["sample"]["words_per_abstract"],
        "roles": s["sample"]["roles"],
        "ledger_model": cfg["models"]["ledger"],
        "second_coder": cfg["models"]["second_coder"],
        "role_equal": s["role_agreement"]["share_equal"],
        "kappa_roles": s["role_agreement"]["kappa_six_roles"],
        "kappa_abd": s["role_agreement"]["kappa_abductive"],
        "weight_validity": s["weights"]["own_minus_background_w"],
        "weight_in_sd": s["weights"]["in_sd"],
        "chain_items": s["chain"]["items"],
        "first_version": first_version(),
        "unmeasured": s["unmeasurable"],
        "second": s["judge"].get("second_judge"),
        "change": {r["condition"]: r for r in s["changes"]["by_condition"]},
        "scale": s["premium_scale"],
        "sens": {
            r["analysis"]: {h: {k: r[f"{h}_{k}"] for k in ("estimate", "lo", "hi")} for h in EXPECTED if f"{h}_lo" in r}
            for r in s["sensitivity"]
        },
        "damage": {(r["condition"], r["group"]): r for r in s["changes"]["by_group"]},
        "control_items": len({c["item"] for c in controls}),
        "judge_name": primary,
        "judge": judge,
        "judge_role": {r["kind"]: r for r in s["judge"]["by_role"] if r["judge"] == primary},
        "epoch": s["sample"]["by_epoch"],
        "calls": len(ledger),
        "usd": f"{sum(r['usd'] for r in ledger):.2f}",
        "run_dates": days(dates[0], dates[-1]),
        "repo": repository(),
        "H": s["confirmatory"],
        "c": s["claim_level"],
        "sec": s["secondary"],
        "ab": s["abduction"],
        "chain": s["chain"],
        "gap": s["filled_gap"],
        "same": s["homogenisation"],
        "spread": s["hypothesis_spread"],
        "generic": s["genericity"],
        "mark": s["markers"],
        "year": {r["year"]: r for r in s["markers"]["years"]},
        "excess": {r["year"]: r["excess"] for r in s["markers"]["excess"]},
        "loss": {(r["condition"], r["model"]): r for r in s["loss"]},
        "role": {(r["condition"], r["role"]): r for r in s["roles"]},
        "shares": verdict_means(s),
        "failed": sum(not r["ok"] for r in ledger),
        "hedge": s["exploratory"]["hedging"],
        "novel": s["exploratory"]["novelty_by_group"],
        "reach": s["exploratory"]["reach"],
        "leaks": s["exploratory"]["leaks"],
        "notes": s["exploratory"]["notes"],
    }


def first_version() -> dict:
    """The options tried first on the pilot: how often the answer was picked without the puzzle."""
    rows = read_jsonl(RESULTS / "pilot" / "first_version" / "choices.jsonl")
    blind = pd.DataFrame(r for r in rows if r["seen"] == "blind")
    if blind.empty:
        return {"hits": 0, "of": 0}
    hits = blind.groupby("model")["hit"].agg(["sum", "size"]).sort_values("sum")
    return {"hits": int(hits["sum"].iloc[-1]), "of": int(hits["size"].iloc[-1])}


def verdict_means(s: dict) -> dict:
    d = pd.DataFrame(s["verdict_shares"])
    keep = [v for v in ("kept", "blurred", "altered", "lost") if v in d]
    return d.groupby("condition")[keep].mean().to_dict("index")


# --- tables ------------------------------------------------------------------
def pipe(header: list[str], rows: list[list[str]], align: str = "") -> str:
    """A pipe table. The number of dashes under a heading carries the relative width of its column."""
    align = align or "l" + "r" * (len(header) - 1)
    rule = []
    for j, side in enumerate(align):
        word = max((len(w) for w in header[j].split()), default=0)
        n = min(44, max(4, word, *(len(str(r[j])) for r in rows)))
        rule.append((":" if side in "lc" else "") + "-" * n + (":" if side in "rc" else ""))
    table = "\n".join("| " + " | ".join(map(str, line)) + " |" for line in [header, rule, *rows])
    return re.sub(r"\[([^\[\]|]*), ([^\[\]|]*)\]", "[\\1,\u00a0\\2]", table)  # an interval stays on one line


def table_judge(f: dict) -> str:
    limits, rows = f["cfg"]["judge"]["thresholds"], []
    for r in f["s"]["judge"]["table"]:
        cell = lambda k, r=r: _sign(f"{100 * r[k]:.1f} [{100 * r[k + '_lo']:.1f}, {100 * r[k + '_hi']:.1f}]")  # noqa: E731
        rows.append(
            [
                short(r["judge"]).replace(" ", "\u00a0"),
                cell("identity_false_loss"),
                cell("deletion_sensitivity"),
                cell("corruption_sensitivity"),
                cell("stranger_false_keep"),
                "undefined" if r["retest_kappa"] is None else dec(r["retest_kappa"]),
                "yes" if r["passes"] else "no",
            ]
        )
    head = [
        "Judge",
        f"Identity: false loss, % (at most {100 * limits['identity_false_loss']:.0f})",
        f"Deletion: detected, % (at least {100 * limits['deletion_sensitivity']:.0f})",
        f"Corruption: detected, % (at least {100 * limits['corruption_sensitivity']:.0f})",
        f"Stranger: false keep, % (at most {100 * limits['stranger_false_keep']:.0f})",
        "Retest kappa",
        "Passes",
    ]
    return pipe(head, rows, "lrrrrrc")


def table_loss(f: dict) -> str:
    rows = []
    for key, name in CONDITIONS.items():
        r, v = f["loss"][key, "all"], f["shares"][key]
        interval = lambda k, d=3, r=r: ci({"estimate": r[k], "lo": r[f"{k}_lo"], "hi": r[f"{k}_hi"]}, d)  # noqa: E731
        rows.append(
            [
                name,
                *(points(v.get(k, 0)) for k in ("kept", "blurred", "altered", "lost")),
                interval("CL"),
                interval("NL"),
                interval("NP", 4),
            ]
        )
    return pipe(
        ["Condition", "Kept, %", "Blurred, %", "Altered, %", "Lost, %", "Claim loss", "Novelty loss", "Novelty premium"], rows
    )


QUESTIONS = {
    "H1a": "Novelty premium, rewrite",
    "H1b": "Novelty premium, condense",
    "H2a": "Abductive minus deductive and inductive, rewrite",
    "H2b": "Abductive minus deductive and inductive, condense",
    "H3": "Choosing (corrected) minus writing first",
    "H4": "Recovery 0 to 1, probability that the claim is kept",
    "H5": "Protected claims, guarded minus plain rewrite",
}
DECIMALS = {"H1a": 4, "H1b": 4}  # the novelty premium is small by construction
EXPECTED = {"H1a": 1, "H1b": 1, "H2a": -1, "H2b": -1, "H3": 1, "H4": 1, "H5": 1}


def outcome(f: dict, h: str) -> str:
    r = f["H"][h]
    if r["p_holm"] >= f["cfg"]["stats"]["alpha"]:
        return "not supported"
    return "supported" if r["estimate"] * EXPECTED[h] > 0 else "reversed"


def table_confirmatory(f: dict) -> str:
    rows = [
        [h, text, ci(f["H"][h], DECIMALS.get(h, 3)), pval(f["H"][h]["p"]), pval(f["H"][h]["p_holm"]), outcome(f, h)]
        for h, text in QUESTIONS.items()
    ]
    return pipe(["", "Contrast", "Estimate [95% CI]", "p", "p, Holm", "Outcome"], rows, "llrrrl")


def table_models(f: dict) -> str:
    rows = []
    for m in f["cfg"]["models"]["under_test"]:
        a, b = f["sec"]["by_model"][m], f["ab"]["by_model"][m]
        loss = [f["loss"][c, m] for c in ("rewrite", "condense")]
        rows.append(
            [
                short(m).replace(" ", "\u00a0"),
                *(ci({"estimate": r["NL"], "lo": r["NL_lo"], "hi": r["NL_hi"]}, 3) for r in loss),
                ci(f["chain"]["last_round_by_model"][m]),
                ci(a["H5"], 3),
                ci(b["selective_corrected"]),
                ci(b["creative_top1"]),
                ci(b["creative_any5"]),
            ]
        )
    head = [
        "Model",
        "Novelty loss, rewrite",
        "Novelty loss, condense",
        "Claims intact after five rounds",
        "Gain from the list",
        "Chooses, corrected",
        "Writes first",
        "Writes in five",
    ]
    return pipe(head, rows)


def table_sensitivity(f: dict) -> str:
    rows, tests = [], ("H1a", "H1b", "H2a", "H2b", "H5")
    for r in f["s"]["sensitivity"]:

        def cell(h: str, r=r) -> str:
            return (
                ci({k: r[f"{h}_{k}"] for k in ("estimate", "lo", "hi")}, DECIMALS.get(h, 3))
                if r.get(f"{h}_estimate") is not None
                else ""
            )

        name = {"only pre_llm": "papers of 2018-2019 only", "only post_cutoff": "papers of November-December 2026 only"}.get(
            r["analysis"], r["analysis"]
        )
        rows.append([name[0].upper() + name[1:], *(cell(h) for h in tests)])
    head = [
        "Analysis",
        "Novelty premium, rewrite",
        "Novelty premium, condense",
        "Abductive gap, rewrite",
        "Abductive gap, condense",
        "Gain from the list",
    ]
    return pipe(head, rows)


CHANGES = {
    "mechanism": "Cause or mechanism gone or vaguer",
    "scope": "Condition, object or range changed",
    "quantity": "Number, direction or comparison changed",
    "stronger": "Stated with more force",
    "weaker": "Stated with less force",
    "detail": "Another specific gone",
    "none": "Not named by the judge",
    "lost": "Lost altogether",
}


def table_changes(f: dict) -> str:
    """How the claims that did not stay intact were changed, per 100 claims."""
    by = {r["condition"]: r for r in f["s"]["changes"]["by_condition"]}
    kinds = [k for k in CHANGES if k != "none" or any(r["none"] > 0 for r in by.values())]
    rows = [[CHANGES[k], *(points(by[c][k]) for c in CONDITIONS)] for k in kinds]
    rows.append(["Not intact, all kinds", *(points(1 - by[c]["kept"]) for c in CONDITIONS)])
    return pipe(["Change, % of all claims", *CONDITIONS.values()], rows)


TERMS = {
    "const": "Intercept",
    "novelty_pct": "Novelty percentile, 0 to 1",
    "position": "Position in the abstract, 0 to 1",
    "length10": "Claim length, 10 words",
    "recovery": "Recovery rate, 0 to 1",
}


FACTORS = {
    "model": "Model",
    "epoch": "Period",
    "stratum": "Field",
    "condition": "Condition",
    "role": "Role",
    "round": "Round",
}


def term(name: str) -> str:
    if name in TERMS:
        return TERMS[name]
    factor, _, level = name.partition("=")
    fields = {k: st["label"].lower() for k, st in load_config()["strata"].items()}
    level = {**{k: short(k) for k in NAMES}, **CONDITIONS, **fields, "post_cutoff": "after the cutoff"}.get(level, level)
    return f"{FACTORS[factor]}: {level}"


def table_model(rows: list[dict]) -> str:
    body = [
        [term(r["term"]), dec(r["odds_ratio"]), _sign(f"[{r['lo']:.2f}, {r['hi']:.2f}]"), pval(r["p"])]
        for r in rows
        if r["term"] != "const"
    ]
    return pipe(["Term", "Odds ratio", "95% CI", "p"], body)


def table_sample(f: dict) -> str:
    cfg = f["cfg"]
    items = read_jsonl(DATA / "items" / "main.jsonl")
    n = Counter((i["stratum"], i["epoch"]) for i in items)
    c = Counter()
    for i in items:
        c[i["stratum"], i["epoch"]] += len(i["claims"])
    screened = {(r["stratum"], r["epoch"]): r for r in read_jsonl(RESULTS / "flow_screening.jsonl")}
    rows = []
    for key, st in cfg["strata"].items():
        row = [st["label"]]
        for epoch in cfg["epochs"]:
            r = screened[key, epoch]
            row += [pct(r.get("qualified", 0) / r["screened"]), str(n[key, epoch]), str(c[key, epoch])]
        rows.append(row)
    return pipe(["Field", "2018-2019: qualify", "papers", "claims", "Nov-Dec 2026: qualify", "papers", "claims"], rows)


def table_roles(f: dict, condition: str = "rewrite") -> str:
    rows = [
        [r, num(f["roles"].get(r, 0)), *(ci(f["role"][c, r]) if (c, r) in f["role"] else "" for c in CONDITIONS)] for r in ROLES
    ]
    return pipe(["Role", "Claims", *CONDITIONS.values()], rows)


def example(item: str, split: str = "main") -> dict:
    """One paper of the benchmark, for the worked example."""
    return next(i for i in read_jsonl(DATA / "items" / f"{split}.jsonl") if i["id"] == item)


def table_example(f: dict, item: str, name: str, split: str = "main") -> str:
    """What happened to every claim of one paper in the hands of one model."""
    weight = {r["cid"]: r["w"] for r in read_jsonl(RESULTS / split / "novelty.jsonl") if r["item"] == item}
    verdict = {}
    for r in read_jsonl(RESULTS / split / "verdicts.jsonl.gz"):
        paper, condition, model_name = r["tid"].split("|")
        if (paper, model_name) == (item, name):
            verdict[condition, r["cid"]] = r["verdict"]
    rows = [
        [c["text"].replace("|", "\\|"), c["role"], dec(weight[c["cid"]]), *(verdict.get((k, c["cid"]), "") for k in CONDITIONS)]
        for c in example(item, split)["claims"]
    ]
    return pipe(["Claim", "Role", "w", *(k.split()[0] for k in CONDITIONS.values())], rows, "llrllll")


KINDS = {
    "mechanism": "mechanism",
    "scope": "scope",
    "quantity": "quantity",
    "stronger": "more force",
    "weaker": "less force",
    "detail": "a specific is gone",
}


def table_damage(f: dict, *keys: str, split: str = "main") -> str:
    """The authors' sentence beside the sentence of the new text, for chosen claims.

    A key is `<item>|<condition>|<model>#<claim>`. Both sentences are taken from the stored texts, never typed.
    """
    texts = {t["tid"]: t["text"] for t in read_jsonl(RESULTS / split / "texts.jsonl.gz")}
    verdict = {(r["tid"], r["cid"]): r for r in read_jsonl(RESULTS / split / "verdicts.jsonl.gz")}
    rows = []
    for key in keys:
        tid, _, cid = key.partition("#")
        item, condition, name = tid.split("|")
        r, paper = verdict[tid, int(cid)], example(item, split)
        before = sentences(paper["abstract"])[paper["claims"][int(cid) - 1]["sentence"]]
        place = -1 if r["verdict"] == "lost" else locate_quote(r["quote"], texts[tid])[0]
        if r["verdict"] != "lost" and place < 0:
            raise ValueError(f"{key}: the quotation of the judge is not in the text")
        after = sentences(texts[tid])[place] if place >= 0 else "(not in the text)"
        kind = f"{r['verdict']}: {KINDS[r['change']]}" if r["change"] in KINDS else r["verdict"]
        who = f"arXiv:{item}, {CONDITIONS[condition].split()[0]}, {short(name)}"
        rows.append([before.replace("|", "\\|"), after.replace("|", "\\|"), kind, who])
    return pipe(["Sentence of the authors", "Sentence of the new text", "Verdict", "Source"], rows, "llll")


def prompts() -> str:
    """Every prompt, verbatim, for the appendix."""
    order = [
        "polish",
        "rewrite",
        "guarded",
        "condense",
        "draft",
        "complete",
        "abduce_open",
        "choose",
        "choose_blind",
        "screen",
        "ledger",
        "roles",
        "setup",
        "rivals",
        "rivals_more",
        "level",
        "corrupt",
        "judge",
        "match",
        "supplied",
        "leak",
    ]
    missing = {p.stem for p in PROMPTS.glob("*.txt")} ^ set(order)
    if missing:
        raise ValueError(f"prompt list out of date: {sorted(missing)}")
    return "\n\n".join(
        f"**{name}**\n\n```\n{(PROMPTS / f'{name}.txt').read_text(encoding='utf-8').strip()}\n```" for name in order
    )


# --- templates ---------------------------------------------------------------
def fill(template: str, f: dict, **extra) -> str:
    tables = {
        name: (lambda *a, _t=t: _t(f, *a))
        for name, t in {
            "table_judge": table_judge,
            "table_loss": table_loss,
            "table_changes": table_changes,
            "table_confirmatory": table_confirmatory,
            "table_models": table_models,
            "table_sensitivity": table_sensitivity,
            "table_sample": table_sample,
            "table_roles": table_roles,
            "table_example": table_example,
            "table_damage": table_damage,
        }.items()
    }
    space = {
        "f": f,
        "num": num,
        "dec": dec,
        "pct": pct,
        "points": points,
        "ci": ci,
        "ci_pct": ci_pct,
        "ci_points": ci_points,
        "pval": pval,
        "model": model,
        "short": short,
        "outcome": lambda h: outcome(f, h),
        "table_model": table_model,
        "prompts": prompts,
        "example": example,
        "abs": abs,
        "max": max,
        "min": min,
        "sum": sum,
        "len": len,
        **tables,
        **extra,
    }

    def one(match: re.Match) -> str:
        try:
            return str(eval(match[1], {"__builtins__": {}}, space))  # noqa: S307 - our own templates
        except Exception as exc:
            raise ValueError(f"cannot fill {match[0]}: {type(exc).__name__}: {exc}") from exc

    return re.sub(r"\{\{(.+?)\}\}", one, template)
