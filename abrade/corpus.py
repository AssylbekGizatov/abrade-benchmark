"""Corpus: reference literature, candidate papers, deterministic filters."""

from __future__ import annotations

import random
import re
from collections import Counter
from datetime import date, timedelta
from math import log

from .arxiv_client import ArxivClient, Paper, category_query, date_clause, in_stratum
from .config import DATA, cells, read_jsonl, write_jsonl
from .text import content_tokens, looks_english, math_share, sentences, word_count, words

# Papers that are not original research, or whose abstract is not about one result
_NOT_RESEARCH = re.compile(
    r"\b(withdrawn|erratum|corrigendum|retract(?:ed|ion)|lecture notes|proceedings of|book review|"
    r"this (?:survey|review|tutorial|chapter|thesis|dissertation)|we (?:survey|review)|"
    r"comment on|reply to|white paper|phd thesis)\b",
    re.I,
)

# Words that authors use when they explain something. Used only to decide which abstracts are
# worth a screening call; the decision itself is made on the text.
EXPLANATION_CUES = re.compile(
    r"\b(explain\w*|explanation\w*|hypothes[ei]\w*|conjectur\w*|we (?:argue|suggest|propose) that|"
    r"attribut(?:e|es|ed|ing|able)\b(?:\W+\w+){0,8}?\W+to|"
    r"arises? from|originat\w+|driven by|caused by|because|due to|mechanism\w*|"
    r"account(?:s|ed)? for|responsible for|underl(?:ies|ying|y)|surpris\w+|unexpected\w*|puzzl\w+|"
    r"paradox\w*|anomal\w+|counter-?intuitive\w*|contrary to|discrepan\w+|tension|interpret\w*)\b",
    re.I,
)


def quarter_starts(start: date, end: date) -> list[date]:
    out, year, month = [], start.year, 3 * ((start.month - 1) // 3) + 1
    while date(year, month, 1) <= end:
        out.append(date(year, month, 1))
        month += 3
        if month > 12:
            year, month = year + 1, 1
    return out


def check(paper: Paper, categories: list[str], rules: dict) -> str:
    """Name of the first rule a paper fails, or an empty string."""
    text = paper.abstract
    if not in_stratum(paper.primary, categories):
        return "primary category outside stratum"
    if _NOT_RESEARCH.search(text) or _NOT_RESEARCH.search(paper.title) or _NOT_RESEARCH.search(paper.comment):
        return "not original research"
    if not looks_english(text):
        return "not English"
    if not rules["min_words"] <= word_count(text) <= rules["max_words"]:
        return "length outside range"
    if len(sentences(text)) < rules["min_sentences"]:
        return "too few sentences"
    if math_share(text) > rules["max_math_share"]:
        return "mostly formulas"
    return ""


def harvest_reference(cfg: dict, client: ArxivClient, log=print) -> None:
    """Quarterly random windows of earlier literature for every cell."""
    for epoch, stratum in cells(cfg):
        out = DATA / "reference" / f"{epoch}_{stratum}.jsonl.gz"
        if out.exists():
            continue
        ep, st = cfg["epochs"][epoch], cfg["strata"][stratum]
        rng = random.Random(f"{cfg['seed']}-reference-{epoch}-{stratum}")
        want = ep["reference_per_quarter"]
        rows, seen = [], set()
        for quarter in quarter_starts(ep["reference_start"], ep["reference_end"]):
            width = st["window_days"]
            first = quarter + timedelta(days=rng.randrange(0, max(1, 90 - width)))
            last = min(first + timedelta(days=width), ep["reference_end"])
            papers, _ = client.query(f"{category_query(st['categories'])} AND {date_clause(first, last)}", max_results=want + 20)
            keep = [p for p in papers if p.id not in seen and len(p.abstract) > 200 and looks_english(p.abstract)]
            rng.shuffle(keep)
            for p in keep[:want]:
                seen.add(p.id)
                rows.append({k: v for k, v in p.to_dict().items() if k in ("id", "title", "abstract", "primary", "published")})
        write_jsonl(out, rows)
        log(f"reference {epoch}/{stratum}: {len(rows)} abstracts")


def harvest_candidates(cfg: dict, client: ArxivClient, log=print) -> None:
    """Candidate papers for every cell, with a count of what each filter removed."""
    flow = []
    for epoch, stratum in cells(cfg):
        out = DATA / "candidates" / f"{epoch}_{stratum}.jsonl.gz"
        ep, st = cfg["epochs"][epoch], cfg["strata"][stratum]
        if out.exists():
            continue
        rng = random.Random(f"{cfg['seed']}-candidates-{epoch}-{stratum}")
        span = (ep["end"] - ep["start"]).days
        n = ep["candidate_windows"]
        rows, seen, dropped, harvested = [], set(), Counter(), 0
        for i in range(n):
            lo = ep["start"] + timedelta(days=round(span * i / n))
            hi = ep["start"] + timedelta(days=round(span * (i + 1) / n))
            width = min(st["window_days"], max(1, (hi - lo).days))
            first = lo + timedelta(days=rng.randrange(0, max(1, (hi - lo).days - width + 1)))
            last = min(first + timedelta(days=width), ep["end"])
            papers, _ = client.query(f"{category_query(st['categories'])} AND {date_clause(first, last)}", max_results=150)
            for p in papers:
                if p.id in seen:
                    continue
                seen.add(p.id)
                harvested += 1
                reason = check(p, st["categories"], cfg["filters"])
                if not reason and not EXPLANATION_CUES.search(p.abstract):
                    reason = "no explanation cue"
                if reason:
                    dropped[reason] += 1
                else:
                    rows.append(p.to_dict())
        rng.shuffle(rows)
        write_jsonl(out, rows)
        flow.append({"epoch": epoch, "stratum": stratum, "harvested": harvested, "passed": len(rows), "dropped": dict(dropped)})
        write_jsonl(DATA / "candidates" / "flow" / f"{epoch}_{stratum}.jsonl", [flow[-1]])
        log(f"candidates {epoch}/{stratum}: {harvested} harvested, {len(rows)} pass the filters")


def load_reference(epoch: str, stratum: str) -> list[dict]:
    return read_jsonl(DATA / "reference" / f"{epoch}_{stratum}.jsonl.gz")


def load_candidates(epoch: str, stratum: str) -> list[dict]:
    return read_jsonl(DATA / "candidates" / f"{epoch}_{stratum}.jsonl.gz")


def neighbour_query(title: str, abstract: str, categories: list[str], before: date, corpus_df: Counter, n_docs: int) -> str:
    """Query for the closest earlier papers: the most distinctive words of the title and abstract.

    Frequencies are counted on stems, but the query uses the words as the authors wrote them,
    because the arXiv index does not know our stems. Title words count three times.
    """
    counts: Counter = Counter()
    surface: dict[str, Counter] = {}
    for text, weight in ((abstract, 1), (title, 3)):
        for word in words(re.sub(r"\$[^$]*\$", " ", text)):
            word = word.lower().strip("'-")
            stem = content_tokens(word)
            if len(stem) == 1 and word.isalpha() and len(word) > 3:
                counts[stem[0]] += weight
                surface.setdefault(stem[0], Counter())[word] += weight
    scored = {s: c * log((n_docs + 1) / (corpus_df.get(s, 0) + 1)) for s, c in counts.items()}
    top = sorted(scored, key=lambda s: (-scored[s], s))[:7]
    any_term = " OR ".join(f"abs:{surface[s].most_common(1)[0][0]}" for s in top)
    return f"({any_term}) AND {category_query(categories)} AND {date_clause(date(1995, 1, 1), before)}"
