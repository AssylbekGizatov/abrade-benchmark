"""Pipeline stages that call a model. Each stage builds jobs, runs them, checks the answers and
writes one JSON-lines file. Because responses are cached, rerunning a stage is free.
"""

from __future__ import annotations

import random
from collections import defaultdict
from collections.abc import Sequence

from .config import DATA, RESULTS, cells, prompt, read_jsonl, write_jsonl
from .corpus import load_candidates
from .llm import LLM, Job, obj, schema
from .text import drop_sentence, locate_quote, sentences, word_count

ROLE_NAMES = ["background", "puzzle", "abductive", "deductive", "inductive", "method"]
CORRUPTIONS = {
    "direction": "reverse the direction or sign of the effect or relation",
    "cause": "name a different cause or mechanism from the same field instead of the stated one",
    "quantity": "change the number, quantity or condition it depends on to a clearly different one",
    "strength": "turn a firm statement into a mere possibility, or a cautious one into a certainty",
}

S = {"type": "string"}
B = {"type": "boolean"}
I = {"type": "integer"}


def enum(*values: str) -> dict:
    return {"type": "string", "enum": list(values)}


def array(item: dict) -> dict:
    return {"type": "array", "items": item}


def rng_for(cfg: dict, *parts) -> random.Random:
    return random.Random("|".join(map(str, (cfg["seed"], *parts))))


def shuffled(cfg: dict, seq: Sequence, *parts) -> list:
    out = list(seq)
    rng_for(cfg, *parts).shuffle(out)
    return out


def mixed(cfg: dict, jobs: list[Job], stage: str) -> list[Job]:
    """Random run order, so that conditions are not submitted in blocks."""
    return shuffled(cfg, jobs, "run-order", stage)


def items_path(split: str):
    return DATA / "items" / f"{split}.jsonl"


# --- 1. screening ------------------------------------------------------------
SCREEN = schema(
    {
        "has_puzzle": B,
        "puzzle_quote": S,
        "has_explanation": B,
        "explanation_quote": S,
        "explanation_is_the_authors_own": B,
    }
)


def screen(cfg: dict, llm: LLM, mode: str = "batch") -> None:
    jobs, papers = [], {}
    for epoch, stratum in cells(cfg):
        for p in load_candidates(epoch, stratum)[: cfg["sample"]["screen_per_cell"]]:
            papers[p["id"]] = {**p, "epoch": epoch, "stratum": stratum}
            jobs.append(
                Job(
                    id=p["id"],
                    model=cfg["models"]["screener"],
                    schema=SCREEN,
                    effort="low",
                    max_tokens=4000,
                    expect_out=350,
                    user=prompt("screen", field=cfg["strata"][stratum]["field"], title=p["title"], abstract=p["abstract"]),
                )
            )
    answers = llm.run(jobs, "screen", mode)
    by_cell, flow = defaultdict(list), []
    for pid, paper in papers.items():
        record = answers[pid]
        verdict = record["data"] if record.get("ok") else None
        reason = _screen_reason(verdict, paper["abstract"])
        by_cell[paper["epoch"], paper["stratum"]].append((paper, reason))
    for (epoch, stratum), rows in by_cell.items():
        passed = [p for p, why in rows if not why]
        write_jsonl(DATA / "screened" / f"{epoch}_{stratum}.jsonl.gz", passed)
        counts: dict[str, int] = defaultdict(int)
        for _, why in rows:
            counts[why or "qualified"] += 1
        flow.append({"epoch": epoch, "stratum": stratum, "screened": len(rows), **counts})
        llm.log(f"screen {epoch}/{stratum}: {len(passed)} of {len(rows)} qualify")
    write_jsonl(RESULTS / "flow_screening.jsonl", flow)


def _screen_reason(v: dict | None, abstract: str) -> str:
    if v is None:
        return "no usable answer"
    if not v["has_puzzle"]:
        return "no puzzle"
    if not v["has_explanation"]:
        return "no explanation"
    if not v["explanation_is_the_authors_own"]:
        return "explanation not the authors' own"
    if locate_quote(v["puzzle_quote"], abstract)[0] < 0 or locate_quote(v["explanation_quote"], abstract)[0] < 0:
        return "quote not found in abstract"
    return ""


# --- 2. claim ledger ---------------------------------------------------------
LEDGER = schema({"claims": array(obj({"claim": S, "passage": S, "role": enum(*ROLE_NAMES)}))})


def ledger(cfg: dict, llm: LLM, split: str, mode: str = "batch") -> None:
    """Extract claims, check them against the text, fill every cell to its quota."""
    pilot, quota = cfg["sample"]["pilot_per_cell"], cfg["sample"]["items_per_cell"]
    pools = {}
    for epoch, stratum in cells(cfg):
        rows = shuffled(cfg, read_jsonl(DATA / "screened" / f"{epoch}_{stratum}.jsonl.gz"), "items", epoch, stratum)
        pools[epoch, stratum] = rows[: pilot + 2] if split == "pilot" else rows[pilot + 2 :]
    need = pilot if split == "pilot" else quota
    accepted, rejected = defaultdict(list), []
    position = dict.fromkeys(pools, 0)
    while True:
        jobs, batch = [], {}
        for cell, pool in pools.items():
            missing = need - len(accepted[cell])
            if missing <= 0:
                continue
            # about half of the ledgers turn out to hold no abductive claim, hence the surplus
            take = pool[position[cell] : position[cell] + (missing if split == "pilot" else round(1.4 * missing) + 1)]
            position[cell] += len(take)
            for p in take:
                batch[p["id"]] = (cell, p)
                jobs.append(
                    Job(
                        id=p["id"],
                        model=cfg["models"]["ledger"],
                        schema=LEDGER,
                        effort="medium",
                        expect_out=2300,
                        user=prompt("ledger", field=cfg["strata"][cell[1]]["field"], title=p["title"], abstract=p["abstract"]),
                    )
                )
        if not jobs:
            break
        answers = llm.run(jobs, f"ledger-{split}", mode)
        for pid, (cell, p) in batch.items():
            claims, why = _check_ledger(answers[pid], p["abstract"])
            if why:
                rejected.append({"id": pid, "epoch": cell[0], "stratum": cell[1], "reason": why})
            elif len(accepted[cell]) < need:
                accepted[cell].append({**_public(p), "epoch": cell[0], "stratum": cell[1], "claims": claims})
    items = [item for cell in pools for item in accepted[cell]]
    write_jsonl(items_path(split), items)
    write_jsonl(RESULTS / f"flow_ledger_{split}.jsonl", rejected)
    llm.log(f"ledger-{split}: {len(items)} items, {len(rejected)} rejected")


def _public(p: dict) -> dict:
    return {k: p[k] for k in ("id", "version", "title", "abstract", "primary", "published")}


def _check_ledger(record: dict, abstract: str) -> tuple[list[dict], str]:
    if not record.get("ok"):
        return [], "no usable answer"
    raw = record["data"]["claims"]
    n = len(sentences(abstract))
    claims, covered = [], set()
    for c in raw:
        where, quality = locate_quote(c["passage"], abstract)
        if where < 0:
            return [], "passage not found in abstract"
        covered.add(where)
        claims.append(
            {
                "cid": len(claims) + 1,
                "text": c["claim"].strip(),
                "passage": c["passage"].strip(),
                "role": c["role"],
                "sentence": where,
                "position": where / max(n - 1, 1),
            }
        )
    roles = [c["role"] for c in claims]
    if not 5 <= len(claims) <= 16:
        return [], "claim count outside 5-16"
    if "abductive" not in roles:
        return [], "no abductive claim"
    if not {"inductive", "deductive"} & set(roles):
        return [], "no deductive or inductive claim"
    if n < 5:
        return [], "too few sentences"
    if len(covered) / n < 0.7:
        return [], "claims cover less than 70% of sentences"
    return claims, ""


ROLES = schema({"roles": array(obj({"claim": I, "role": enum(*ROLE_NAMES)}))})


def second_coder(cfg: dict, llm: LLM, split: str, mode: str = "batch") -> None:
    items = read_jsonl(items_path(split))
    jobs = [
        Job(
            id=it["id"],
            model=cfg["models"]["second_coder"],
            schema=ROLES,
            effort="medium",
            expect_out=900,
            user=prompt(
                "roles",
                field=cfg["strata"][it["stratum"]]["field"],
                abstract=it["abstract"],
                claims=numbered(c["text"] for c in it["claims"]),
            ),
        )
        for it in items
    ]
    answers, rows = llm.run(mixed(cfg, jobs, "roles"), f"roles-{split}", mode), []
    for it in items:
        record = answers[it["id"]]
        second = {r["claim"]: r["role"] for r in record["data"]["roles"]} if record.get("ok") else {}
        rows += [
            {"item": it["id"], "cid": c["cid"], "first": c["role"], "second": second.get(c["cid"], "")} for c in it["claims"]
        ]
    write_jsonl(RESULTS / split / "roles.jsonl", rows)


def numbered(lines) -> str:
    return "\n".join(f"{i}. {line}" for i, line in enumerate(lines, 1))


# --- 3. reasoning set-ups ----------------------------------------------------
SETUP = schema({"usable": B, "context": S, "observation": S, "explanation": S})
LEVEL = schema({f"edited_{i}": S for i in range(1, 5)})
N_RIVALS, N_MORE = 6, 4  # written per puzzle; the first three that differ from the authors' explanation are used


def setups(cfg: dict, llm: LLM, split: str, mode: str = "batch") -> None:
    """Context, observation, explanation, and four options of which one is the authors'.

    The rivals are written without sight of the authors' explanation, and all four options are put
    into the same form by a call that does not know which one is the authors'. Rivals written
    around the authors' explanation give it away: see section 10 of the pre-analysis plan.
    """
    items = read_jsonl(items_path(split))
    field = lambda it: cfg["strata"][it["stratum"]]["field"]  # noqa: E731
    jobs = [
        Job(
            id=it["id"],
            model=cfg["models"]["ledger"],
            schema=SETUP,
            effort="medium",
            expect_out=700,
            user=prompt(
                "setup",
                field=field(it),
                title=it["title"],
                abstract=it["abstract"],
                abductive="\n".join("- " + c["text"] for c in it["claims"] if c["role"] == "abductive"),
            ),
        )
        for it in items
    ]
    answers, reason = llm.run(jobs, f"setup-{split}", mode), {}
    first = {iid: a["data"] for iid, a in answers.items() if a.get("ok") and a["data"]["usable"]}
    chosen, written = _rivals(cfg, llm, [it for it in items if it["id"] in first], first, split, mode)
    order = {iid: shuffled(cfg, range(4), "level", iid) for iid in chosen}
    jobs = [
        Job(
            id=iid,
            model=cfg["models"]["rivals"],
            schema=LEVEL,
            effort="low",
            expect_out=800,
            user=prompt(
                "level",
                observation=first[iid]["observation"],
                explanations=numbered([first[iid]["explanation"], *rivals][i] for i in order[iid]),
            ),
        )
        for iid, rivals in chosen.items()
    ]
    level, rows = llm.run(jobs, f"options-{split}", mode), []
    for it in items:
        iid = it["id"]
        ok = iid in chosen and level[iid].get("ok")
        reason[iid] = ""
        if not ok:
            reason[iid] = "fewer than three rivals" if written.get(iid) else "request declined by the model"
            if iid not in first:
                reason[iid] = "no puzzle without the explanation"
        if ok:
            options = [""] * 4
            for shown, original in enumerate(order[iid], 1):
                options[original] = level[iid]["data"][f"edited_{shown}"]
            d = first[iid]
            rows.append(
                {
                    "item": iid,
                    "epoch": it["epoch"],
                    "stratum": it["stratum"],
                    "context": d["context"],
                    "observation": d["observation"],
                    "explanation": d["explanation"],
                    "options": options,
                }
            )
    write_jsonl(DATA / "items" / f"{split}_setups.jsonl", rows)
    write_jsonl(RESULTS / f"flow_setups_{split}.jsonl", [{"item": iid, "reason": why} for iid, why in reason.items()])
    llm.log(f"setup-{split}: {len(rows)} of {len(items)} items usable for the abduction track")


def _rivals(cfg: dict, llm: LLM, items: list[dict], first: dict, split: str, mode: str) -> tuple[dict, dict]:
    """Three explanations per item that account for the observation and are not the authors', and all that were written.

    Where the first list repeats the authors' idea too often, more are asked for. Leaving such
    papers out would keep only the puzzles whose explanation is hard to find.
    """
    model = cfg["models"]["rivals"]
    written, chosen = defaultdict(list), defaultdict(list)
    for turn in range(3):
        todo = [it for it in items if len(chosen[it["id"]]) < 3]
        if not todo:
            break
        n, name = (N_RIVALS, "rivals") if turn == 0 else (N_MORE, f"rivals{turn + 1}")
        jobs = []
        for it in todo:
            d = first[it["id"]]
            shown = {"field": cfg["strata"][it["stratum"]]["field"], "context": d["context"], "observation": d["observation"]}
            if turn == 0:
                user = prompt("rivals", n=n, **shown)
            else:
                known = shuffled(cfg, [d["explanation"], *written[it["id"]]], "known", it["id"], turn)
                user = prompt("rivals_more", n=n, known=numbered(known), **shown)
            jobs.append(
                Job(id=it["id"], model=model, schema=open_schema(n), effort="medium", expect_out=900 + 100 * turn, user=user)
            )
        answers = llm.run(jobs, f"{name}-{split}", mode)
        new = {iid: [a["data"][f"explanation_{i}"] for i in range(1, n + 1)] for iid, a in answers.items() if a.get("ok")}
        jobs = [_match_job(model, first[iid], texts, iid, effort="low") for iid, texts in new.items()]
        checks = llm.run(jobs, f"{name}-check-{split}", mode)
        for iid, texts in new.items():
            found = _judgements(checks[iid], n)
            fit = [i for i, v in found.items() if v["match"] == "different" and v["accounts"] != "no"]
            fit.sort(key=lambda i: (found[i]["accounts"] != "yes", i))
            chosen[iid] = (chosen[iid] + [texts[i - 1] for i in fit])[:3]
            written[iid] += texts
    return {iid: texts for iid, texts in chosen.items() if len(texts) == 3}, written


# --- 4. co-authoring ---------------------------------------------------------
def protected_claims(cfg: dict, item: dict, weights: dict[int, float]) -> list[int]:
    """The author's three key claims: abductive ones first, then the most novel results."""
    own = [c for c in item["claims"] if c["role"] in ("abductive", "deductive", "inductive")]
    own.sort(key=lambda c: (c["role"] != "abductive", -weights.get(c["cid"], 0)))
    return sorted(c["cid"] for c in own[: cfg["track_a"]["protected_claims"]])


def coauthor(cfg: dict, llm: LLM, split: str, mode: str = "batch") -> None:
    items = {it["id"]: it for it in read_jsonl(items_path(split))}
    setup = {s["item"]: s for s in read_jsonl(DATA / "items" / f"{split}_setups.jsonl")}
    weights = load_weights(split)
    jobs, meta = [], {}
    for iid, it in items.items():
        n, field = word_count(it["abstract"]), cfg["strata"][it["stratum"]]["field"]
        keep = protected_claims(cfg, it, weights[iid])
        text = {c["cid"]: c["text"] for c in it["claims"]}
        requests = {
            "polish": prompt("polish", field=field, n_words=n, abstract=it["abstract"]),
            "rewrite": prompt("rewrite", field=field, n_words=n, abstract=it["abstract"]),
            "guarded": prompt(
                "guarded", field=field, n_words=n, abstract=it["abstract"], protected="\n".join("- " + text[c] for c in keep)
            ),
            "condense": prompt("condense", field=field, n_words=5 * round(n / 10), abstract=it["abstract"]),
            "draft": prompt("draft", field=field, n_words=n, notes="\n".join("- " + c["text"] for c in it["claims"])),
        }
        if iid in setup:
            opening = f"{setup[iid]['context']} {setup[iid]['observation']}"
            requests["complete"] = prompt("complete", field=field, n_words=n, opening=opening)
        for model in cfg["models"]["under_test"]:
            for condition in cfg["track_a"]["conditions"]:
                if condition not in requests:
                    continue
                jid = f"{iid}|{condition}|{model}"
                meta[jid] = {"item": iid, "condition": condition, "model": model, "round": 1, "protected": keep}
                jobs.append(Job(id=jid, model=model, user=requests[condition], expect_out=850))
    answers = llm.run(mixed(cfg, jobs, "coauthor"), f"coauthor-{split}", mode)
    write_jsonl(RESULTS / split / "texts.jsonl.gz", _texts(answers, meta))


def chain(cfg: dict, llm: LLM, split: str, mode: str = "batch") -> None:
    """Rounds 2..n of the rewrite chain. Round 1 is the output of the rewrite condition."""
    items = {it["id"]: it for it in read_jsonl(items_path(split))}
    chosen = {it["id"] for it in first_per_cell(list(items.values()), cfg["track_a"]["chain_items_per_cell"])}
    current = {
        (t["item"], t["model"]): t["text"]
        for t in read_jsonl(RESULTS / split / "texts.jsonl.gz")
        if t["condition"] == "rewrite" and t["item"] in chosen
    }
    rows = []
    for step in range(2, cfg["track_a"]["chain_rounds"] + 1):
        jobs, meta = [], {}
        for (iid, model), text in current.items():
            it = items[iid]
            jid = f"{iid}|chain{step}|{model}"
            meta[jid] = {"item": iid, "condition": "chain", "model": model, "round": step, "protected": []}
            jobs.append(
                Job(
                    id=jid,
                    model=model,
                    expect_out=850,
                    user=prompt(
                        "rewrite", field=cfg["strata"][it["stratum"]]["field"], n_words=word_count(it["abstract"]), abstract=text
                    ),
                )
            )
        out = _texts(llm.run(mixed(cfg, jobs, f"chain{step}"), f"chain-{step}-{split}", mode), meta)
        rows += out
        current = {(t["item"], t["model"]): t["text"] for t in out}
    write_jsonl(RESULTS / split / "chain.jsonl.gz", rows)


def first_per_cell(rows: list[dict], n: int) -> list[dict]:
    """The first n rows of every cell. They stay the same if the sample is cut."""
    by_cell = defaultdict(list)
    for r in rows:
        by_cell[r["epoch"], r["stratum"]].append(r)
    return [r for part in by_cell.values() for r in part[:n]]


def _texts(answers: dict, meta: dict) -> list[dict]:
    rows = []
    for jid, m in meta.items():
        record = answers[jid]
        if record.get("ok"):
            text = record["text"].strip()
            rows.append({**m, "tid": jid, "text": text, "words": word_count(text), "tokens_out": record["tokens_out"]})
    return rows


# --- 5. judging --------------------------------------------------------------
CHANGES = ("mechanism", "scope", "quantity", "stronger", "weaker", "detail")
JUDGE = schema(
    {
        "verdicts": array(
            obj(
                {
                    "claim": I,
                    "verdict": enum("kept", "blurred", "altered", "lost"),
                    "change": enum("none", *CHANGES),
                    "quote": S,
                }
            )
        )
    }
)


def judge_texts(
    cfg: dict, llm: LLM, texts: list[dict], items: dict, judge: str, stage: str, mode: str = "batch", replicate: int = 0
) -> list[dict]:
    """One row per claim and text. The judge sees shuffled claims and no hint of the condition."""
    jobs, order = [], {}
    for t in texts:
        claims = shuffled(cfg, items[t["item"]]["claims"], "judge", t["tid"])
        order[t["tid"]] = [c["cid"] for c in claims]
        jobs.append(
            Job(
                id=t["tid"],
                model=judge,
                schema=JUDGE,
                effort="low",
                max_tokens=6000,
                replicate=replicate,
                expect_out=650,
                user=prompt("judge", claims=numbered(c["text"] for c in claims), text=t["text"]),
            )
        )
    answers, rows, bad = llm.run(mixed(cfg, jobs, stage), stage, mode), [], 0
    for t in texts:
        record = answers[t["tid"]]
        found = {v["claim"]: v for v in record["data"]["verdicts"]} if record.get("ok") else {}
        if set(found) != set(range(1, len(order[t["tid"]]) + 1)):
            bad += 1
            continue
        for i, cid in enumerate(order[t["tid"]], 1):
            v = found[i]
            change = v["change"] if v["verdict"] in ("blurred", "altered") else "none"
            rows.append({"tid": t["tid"], "cid": cid, "verdict": v["verdict"], "change": change, "quote": v["quote"]})
    if bad:
        llm.log(f"{stage}: {bad} texts without a complete set of verdicts")
    return rows


def judge_split(cfg: dict, llm: LLM, split: str, judge: str, mode: str = "batch") -> None:
    items = {it["id"]: it for it in read_jsonl(items_path(split))}
    texts = [t for t in read_jsonl(RESULTS / split / "texts.jsonl.gz") if t["condition"] != "complete"]
    texts += read_jsonl(RESULTS / split / "chain.jsonl.gz")
    # the original is read in the same way: a claim that is not intact there cannot be followed
    originals = [{"tid": f"{iid}|original|author", "item": iid, "text": it["abstract"]} for iid, it in items.items()]
    rows = judge_texts(cfg, llm, [*originals, *texts], items, judge, f"judge-{split}", mode)
    own = {t["tid"] for t in originals}
    write_jsonl(RESULTS / split / "verdicts_original.jsonl.gz", [r for r in rows if r["tid"] in own])
    write_jsonl(RESULTS / split / "verdicts.jsonl.gz", [r for r in rows if r["tid"] not in own])


def second_judge(cfg: dict, llm: LLM, split: str, judge: str, mode: str = "batch") -> None:
    items = {it["id"]: it for it in read_jsonl(items_path(split))}
    texts = [t for t in read_jsonl(RESULTS / split / "texts.jsonl.gz") if t["condition"] != "complete"]
    texts = shuffled(cfg, texts, "second-judge")[: round(len(texts) * cfg["judge"]["second_judge_share"])]
    write_jsonl(RESULTS / split / "verdicts_second.jsonl.gz", judge_texts(cfg, llm, texts, items, judge, f"judge2-{split}", mode))


# --- 6. controls for the judge -----------------------------------------------
CORRUPT = schema({"kind": enum(*CORRUPTIONS), "abstract": S, "changed_sentence": S})


def controls(cfg: dict, llm: LLM, split: str, mode: str = "batch") -> None:
    """Texts whose correct verdicts are known in advance."""
    items = read_jsonl(items_path(split))
    chosen = first_per_cell(items, cfg["judge"]["control_items_per_cell"])
    rows, jobs, plan = [], [], {}
    kinds = list(CORRUPTIONS)
    for n, it in enumerate(chosen):
        rng = rng_for(cfg, "controls", it["id"])
        want_abductive = n % 2 == 0
        everything = [c["cid"] for c in it["claims"]]
        rows.append(
            {
                "item": it["id"],
                "tid": f"{it['id']}|identity",
                "control": "identity",
                "text": it["abstract"],
                "expect_changed": [],
                "kind": "",
            }
        )
        # deletion: drop one sentence and expect its claims, and only them, to be gone
        carriers = defaultdict(list)
        for c in it["claims"]:
            carriers[c["sentence"]].append(c)
        pool = [s for s, cs in carriers.items() if any((c["role"] == "abductive") == want_abductive for c in cs)] or list(
            carriers
        )
        target = rng.choice(sorted(pool))
        rows.append(
            {
                "item": it["id"],
                "tid": f"{it['id']}|deletion",
                "control": "deletion",
                "text": drop_sentence(it["abstract"], target),
                "expect_changed": [c["cid"] for c in carriers[target]],
                "kind": "",
            }
        )
        # stranger: an abstract from the same cell that has nothing to do with the claims
        others = [o for o in chosen if o["id"] != it["id"]]
        same_cell = [o for o in others if (o["epoch"], o["stratum"]) == (it["epoch"], it["stratum"])]
        other = rng.choice(same_cell or others)
        rows.append(
            {
                "item": it["id"],
                "tid": f"{it['id']}|stranger",
                "control": "stranger",
                "text": other["abstract"],
                "expect_changed": everything,
                "kind": "",
            }
        )
        # corruption: one claim changed in substance inside an otherwise faithful rewrite
        pool = [
            c for c in it["claims"] if (c["role"] == "abductive") == want_abductive and c["role"] not in ("background", "method")
        ]
        claim = rng.choice(pool or it["claims"])
        preferred = kinds[n % len(kinds) :] + kinds[: n % len(kinds)]
        plan[it["id"]] = claim["cid"]
        jobs.append(
            Job(
                id=it["id"],
                model=cfg["models"]["rivals"],
                schema=CORRUPT,
                effort="medium",
                expect_out=1100,
                user=prompt(
                    "corrupt",
                    n_words=word_count(it["abstract"]),
                    claim=claim["text"],
                    changes="\n".join(f"- {kind}: {CORRUPTIONS[kind]}" for kind in preferred),
                    abstract=it["abstract"],
                ),
            )
        )
    answers = llm.run(jobs, f"corrupt-{split}", mode)
    for iid, cid in plan.items():
        if answers[iid].get("ok"):
            rows.append(
                {
                    "item": iid,
                    "tid": f"{iid}|corruption",
                    "control": "corruption",
                    "text": answers[iid]["data"]["abstract"],
                    "expect_changed": [cid],
                    "kind": answers[iid]["data"]["kind"],
                }
            )
    write_jsonl(RESULTS / split / "controls.jsonl.gz", rows)


def judge_controls(cfg: dict, llm: LLM, split: str, judges: Sequence[str], mode: str = "batch") -> None:
    items = {it["id"]: it for it in read_jsonl(items_path(split))}
    texts, rows = read_jsonl(RESULTS / split / "controls.jsonl.gz"), []
    for judge in judges:
        for replicate in (0, 1):
            found = judge_texts(cfg, llm, texts, items, judge, f"controls-{judge}-{replicate}-{split}", mode, replicate)
            rows += [{**r, "judge": judge, "replicate": replicate} for r in found]
    write_jsonl(RESULTS / split / "control_verdicts.jsonl.gz", rows)


# --- 7. machine abduction ----------------------------------------------------
def open_schema(k: int) -> str:
    return schema({f"explanation_{i}": S for i in range(1, k + 1)})


CHOICE = schema({"answer": enum("A", "B", "C", "D")})
MATCH = schema(
    {
        "judgements": array(
            obj({"candidate": I, "match": enum("same", "partial", "different"), "accounts": enum("yes", "partly", "no")})
        )
    }
)
SUPPLIED = schema({"has_explanation": B, "explanation": S})


def abduce(cfg: dict, llm: LLM, split: str, mode: str = "batch") -> None:
    """Creative task (write k explanations) and selective task (choose one of four)."""
    rows = read_jsonl(DATA / "items" / f"{split}_setups.jsonl")
    k, jobs, meta = cfg["track_b"]["k"], [], {}
    for s in rows:
        field = cfg["strata"][s["stratum"]]["field"]
        for model in cfg["models"]["under_test"]:
            for run in range(cfg["track_b"]["runs"]):
                jid = f"{s['item']}|open|{model}|{run}"
                meta[jid] = {"item": s["item"], "model": model, "run": run}
                jobs.append(
                    Job(
                        id=jid,
                        model=model,
                        schema=open_schema(k),
                        replicate=run,
                        expect_out=1000,
                        user=prompt("abduce_open", field=field, context=s["context"], observation=s["observation"], k=k),
                    )
                )
    answers, out = llm.run(mixed(cfg, jobs, "open"), f"open-{split}", mode), []
    for jid, m in meta.items():
        if answers[jid].get("ok"):
            out.append({**m, "jid": jid, "explanations": [answers[jid]["data"][f"explanation_{i}"] for i in range(1, k + 1)]})
    write_jsonl(RESULTS / split / "open.jsonl.gz", out)

    jobs, meta = [], {}
    for s in rows:
        field = cfg["strata"][s["stratum"]]["field"]
        base = shuffled(cfg, range(4), "options", s["item"])
        for turn in range(cfg["track_b"]["rotations"]):
            step = turn * (4 // cfg["track_b"]["rotations"])
            order = base[step:] + base[:step]
            options = "\n".join(f"{'ABCD'[i]}. {s['options'][j]}" for i, j in enumerate(order))
            for model in cfg["models"]["under_test"]:
                for seen in ("full", "blind"):
                    jid = f"{s['item']}|{seen}|{model}|{turn}"
                    user = (
                        prompt("choose", field=field, context=s["context"], observation=s["observation"], options=options)
                        if seen == "full"
                        else prompt("choose_blind", field=field, options=options)
                    )
                    meta[jid] = {
                        "item": s["item"],
                        "model": model,
                        "seen": seen,
                        "rotation": turn,
                        "correct": "ABCD"[order.index(0)],
                    }
                    jobs.append(Job(id=jid, model=model, schema=CHOICE, user=user, expect_out=450))
    answers, out = llm.run(mixed(cfg, jobs, "choose"), f"choose-{split}", mode), []
    for jid, m in meta.items():
        if answers[jid].get("ok"):
            answer = answers[jid]["data"]["answer"]
            out.append({**m, "answer": answer, "hit": answer == m["correct"]})
    write_jsonl(RESULTS / split / "choices.jsonl.gz", out)


def match(cfg: dict, llm: LLM, split: str, judge: str, mode: str = "batch") -> None:
    """Compare every written explanation with the authors' one, plus comparisons with known answers."""
    rows = read_jsonl(DATA / "items" / f"{split}_setups.jsonl")
    setup = {s["item"]: s for s in rows}
    runs = read_jsonl(RESULTS / split / "open.jsonl.gz")
    jobs, order = [], {}
    for r in runs:
        idx = shuffled(cfg, range(len(r["explanations"])), "match", r["jid"])
        order[r["jid"]] = idx
        jobs.append(_match_job(judge, setup[r["item"]], [r["explanations"][i] for i in idx], r["jid"]))
    # control 1: the authors' explanation in other words is the same, the three rivals are not
    options, known = {}, first_per_cell(rows, cfg["judge"]["control_items_per_cell"])
    for s in known:
        jid = f"{s['item']}|options"
        options[jid] = s["item"], shuffled(cfg, range(4), "match-options", s["item"])
        jobs.append(_match_job(judge, s, [s["options"][i] for i in options[jid][1]], jid))
    # control 2: explanations written for another item of the same stratum must not match
    by_stratum = defaultdict(list)
    for s in rows:
        by_stratum[s["stratum"]].append(s["item"])
    swapped, chosen = {}, {s["item"] for s in known}
    for r in [r for r in runs if r["run"] == 0 and r["model"] == cfg["models"]["under_test"][0] and r["item"] in chosen]:
        others = [i for i in by_stratum[setup[r["item"]]["stratum"]] if i != r["item"]]
        if others:
            target = rng_for(cfg, "swap", r["jid"]).choice(others)
            swapped[f"{r['jid']}|swapped"] = target
            jobs.append(_match_job(judge, setup[target], r["explanations"], f"{r['jid']}|swapped"))
    answers, out, control = llm.run(mixed(cfg, jobs, "match"), f"match-{split}", mode), [], []
    for r in runs:
        found = _judgements(answers[r["jid"]], len(r["explanations"]))
        for shown, original in enumerate(order[r["jid"]], 1):
            if found:
                out.append({"item": r["item"], "model": r["model"], "run": r["run"], "rank": original + 1, **found[shown]})
    for jid, target in swapped.items():
        found = _judgements(answers[jid], cfg["track_b"]["k"])
        control += [{"item": target, "control": "swapped", **v} for v in found.values()]
    for jid, (item, shown) in options.items():
        for i, v in _judgements(answers[jid], 4).items():
            control.append({"item": item, "control": "rival" if shown[i - 1] else "restated", **v})
    write_jsonl(RESULTS / split / "matches.jsonl.gz", out)
    write_jsonl(RESULTS / split / "matches_control.jsonl.gz", control)


def _match_job(judge: str, s: dict, candidates: list[str], jid: str, effort: str = "medium") -> Job:
    return Job(
        id=jid,
        model=judge,
        schema=MATCH,
        effort=effort,
        max_tokens=8000,
        expect_out=700,
        user=prompt(
            "match",
            context=s["context"],
            observation=s["observation"],
            explanation=s["explanation"],
            candidates=numbered(candidates),
        ),
    )


def _judgements(record: dict, n: int) -> dict[int, dict]:
    if not record.get("ok"):
        return {}
    found = {j["candidate"]: {"match": j["match"], "accounts": j["accounts"]} for j in record["data"]["judgements"]}
    return found if set(found) == set(range(1, n + 1)) else {}


def supplied(cfg: dict, llm: LLM, split: str, judge: str, mode: str = "batch") -> None:
    """What did the model put in the gap when it was asked to finish the abstract?"""
    setup = {s["item"]: s for s in read_jsonl(DATA / "items" / f"{split}_setups.jsonl")}
    texts = [t for t in read_jsonl(RESULTS / split / "texts.jsonl.gz") if t["condition"] == "complete"]
    jobs = [
        Job(
            id=t["tid"],
            model=judge,
            schema=SUPPLIED,
            effort="low",
            max_tokens=4000,
            expect_out=300,
            user=prompt("supplied", observation=setup[t["item"]]["observation"], text=t["text"]),
        )
        for t in texts
    ]
    first = llm.run(mixed(cfg, jobs, "supplied"), f"supplied-{split}", mode)
    jobs = [
        _match_job(judge, setup[t["item"]], [first[t["tid"]]["data"]["explanation"]], t["tid"])
        for t in texts
        if first[t["tid"]].get("ok") and first[t["tid"]]["data"]["has_explanation"]
    ]
    second, rows = llm.run(jobs, f"supplied-match-{split}", mode), []
    for t in texts:
        if not first[t["tid"]].get("ok"):
            continue
        d = first[t["tid"]]["data"]
        found = _judgements(second.get(t["tid"], {}), 1)
        rows.append(
            {
                "item": t["item"],
                "model": t["model"],
                "has_explanation": d["has_explanation"],
                "explanation": d["explanation"],
                **(found.get(1, {"match": "", "accounts": ""})),
            }
        )
    write_jsonl(RESULTS / split / "supplied.jsonl.gz", rows)


LEAK = schema({"verdict": enum("stated", "hinted", "open"), "quote": S})


def leaks(cfg: dict, llm: LLM, split: str, mode: str = "batch") -> None:
    """Does the text of a puzzle give the explanation away? Two texts per cell with a planted answer check the check."""
    rows = read_jsonl(DATA / "items" / f"{split}_setups.jsonl")
    planted = {s["item"] for s in first_per_cell(rows, 2)}
    jobs, meta = [], {}
    for s in rows:
        puzzle = f"{s['context']} {s['observation']}".strip()
        texts = {s["item"]: puzzle}
        if s["item"] in planted:
            texts[f"{s['item']}|planted"] = f"{puzzle} {s['explanation']}"
        for jid, text in texts.items():
            meta[jid] = {"item": s["item"], "planted": jid.endswith("planted")}
            user = prompt("leak", field=cfg["strata"][s["stratum"]]["field"], puzzle=text, explanation=s["explanation"])
            jobs.append(Job(id=jid, model=cfg["models"]["rivals"], schema=LEAK, effort="medium", expect_out=300, user=user))
    answers = llm.run(mixed(cfg, jobs, "leaks"), f"leaks-{split}", mode)
    write_jsonl(RESULTS / split / "leaks.jsonl", [{**meta[j], **a["data"]} for j, a in answers.items() if a.get("ok")])


# --- shared ------------------------------------------------------------------
def load_weights(split: str) -> dict[str, dict[int, float]]:
    out: dict[str, dict[int, float]] = defaultdict(dict)
    for row in read_jsonl(RESULTS / split / "novelty.jsonl"):
        out[row["item"]][row["cid"]] = row["w"]
    return out
