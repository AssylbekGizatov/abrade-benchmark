"""A made-up literature and a made-up Claude with known habits.

The simulated co-author drops novel claims more often than ordinary ones, drops explanations more
often than results, keeps explanations it could have found by itself, turns some of the hedged
claims into plain ones, and never touches a claim it was told to protect. The pipeline has to find
these effects without being told about them.
"""

from __future__ import annotations

import hashlib
import json
import re
from types import SimpleNamespace as NS

import numpy as np

from abrade.arxiv_client import Paper

PREFIX = {
    "background": "It is known that",
    "puzzle": "Surprisingly, we see that",
    "abductive": "We propose that",
    "deductive": "The model implies that",
    "inductive": "We measure that",
    "method": "We build a system in which",
}
HEDGED = {"abductive": 0.6, "inductive": 0.3}  # share of claims stated with caution
PLAN = ["background", "background", "puzzle", "abductive", "abductive", "deductive", "inductive", "inductive", "method"]
WORDS = (
    "rate signal field layer market cell star noise prior growth stress shock pressure network flux price policy "
    "density phase response demand sample"
).split()


def chance(*parts) -> float:
    """A reproducible number in [0, 1) for any combination of strings."""
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:12], 16) / 16**12


def sentence(role: str, novel: bool, key: str) -> str:
    rng = np.random.default_rng(int(chance(key, role, novel) * 2**32))
    a, b, c, d = rng.choice(WORDS, 4, replace=False)
    rare = "" if not novel else " through " + " ".join("zq" + "".join(rng.choice(list("aeioubdkt"), 6)) for _ in range(5))
    verb = "may follow" if chance(key, "hedge") < HEDGED.get(role, 0.1) else "follows"
    return f"{PREFIX[role]} the {a} of the {b} {verb} the {c} when the {d} is held in place{rare}."


def abstract(key: str) -> str:
    novel_share = {"background": 0.1, "puzzle": 0.4, "abductive": 0.7, "deductive": 0.5, "inductive": 0.5, "method": 0.3}
    return " ".join(sentence(role, chance(key, i, "novel") < novel_share[role], f"{key}-{i}") for i, role in enumerate(PLAN))


def paper(key: str, category: str, published: str) -> Paper:
    return Paper(
        id=key,
        version=1,
        title=f"On {key}",
        abstract=abstract(key),
        primary=category,
        categories=[category],
        published=published,
        updated=published,
        n_authors=2,
        comment="",
    )


class FakeArxiv:
    def query(self, search, **_):
        return [paper(f"near-{i}", "cs.CL", "2015-01-01") for i in range(5)], 5


class FakeEmbedder:
    """Hashed bag of words: shared words mean similarity, rare words mean distance."""

    def __init__(self, *_, **__):
        pass

    def __call__(self, texts, tag=""):
        out = np.zeros((len(texts), 256), np.float32)
        for i, text in enumerate(texts):
            for word in re.findall(r"[a-z]+", text.lower()):
                out[i, int(chance(word) * 256)] += 1
        return out / (np.linalg.norm(out, axis=1, keepdims=True) + 1e-9)


def split_text(text: str) -> list[str]:
    return [s.strip() + "." for s in text.strip().split(".") if s.strip()]


class FakeClaude:
    GOOD_JUDGE = "judge-good"

    def __init__(self):
        self.explanations: dict[str, str] = {}
        self.calls = 0
        self._stored: dict[str, list] = {}
        self.messages = NS(create=self.create, batches=NS(create=self._batch, retrieve=self._retrieve, results=self._results))

    # --- the API surface -----------------------------------------------------
    def create(self, **params):
        self.calls += 1
        text = self.answer(params)
        return NS(
            content=[NS(type="text", text=text)],
            stop_reason="end_turn",
            model=params["model"],
            usage=NS(input_tokens=500, output_tokens=300, cache_read_input_tokens=0, cache_creation_input_tokens=0),
        )

    def with_options(self, **_):
        return self

    def _batch(self, requests):
        name = f"batch{len(self._stored)}"
        self._stored[name] = requests
        return NS(id=name)

    def _retrieve(self, _):
        return NS(processing_status="ended")

    def _results(self, name):
        for r in reversed(self._stored[name]):
            yield NS(custom_id=r["custom_id"], result=NS(type="succeeded", message=self.create(**r["params"])))

    # --- behaviour -----------------------------------------------------------
    def answer(self, params) -> str:
        user, model = params["messages"][0]["content"], params["model"]
        form = params.get("output_config", {}).get("format", {}).get("schema", {}).get("properties", {})
        if not form:
            return self.write(user, model)
        name = next(
            n
            for n in (
                "has_puzzle",
                "claims",
                "roles",
                "usable",
                "edited_1",
                "changed_sentence",
                "verdicts",
                "explanation_1",
                "answer",
                "judgements",
                "has_explanation",
                "verdict",
            )
            if n in form
        )
        return json.dumps(getattr(self, "_" + name)(user, model))

    @staticmethod
    def _by_role(text):
        return [(role, s) for s in split_text(text) for role, p in PREFIX.items() if s.startswith(p)]

    def _has_puzzle(self, user, model):
        found = dict(self._by_role(user.split("Abstract:")[1]))
        good = chance(user) > 0.2
        return {
            "has_puzzle": good,
            "puzzle_quote": found["puzzle"],
            "has_explanation": good,
            "explanation_quote": found["abductive"],
            "explanation_is_the_authors_own": True,
        }

    def _claims(self, user, model):
        rows = self._by_role(user.split("Abstract:")[1])
        return {"claims": [{"claim": s, "passage": s, "role": role} for role, s in rows]}

    def _roles(self, user, model):
        lines = re.findall(r"^(\d+)\. (.+)$", user.split("Claims:")[1], re.M)
        rows = []
        for number, text in lines:
            role = next(r for r, p in PREFIX.items() if text.startswith(p))
            rows.append({"claim": int(number), "role": "inductive" if chance(text, "slip") < 0.1 else role})
        return {"roles": rows}

    def _usable(self, user, model):
        found = dict(self._by_role(user.split("Abstract:")[1].split("The authors' explanation")[0]))
        self.explanations[found["puzzle"]] = found["abductive"]
        return {
            "usable": chance(user, "usable") > 0.05,
            "context": found["background"],
            "observation": found["puzzle"],
            "explanation": found["abductive"],
        }

    def _edited_1(self, user, model):
        rows = re.findall(r"^(\d+)\. (.+)$", user.split("Observation:")[1], re.M)
        return {f"edited_{n}": ("Restated " if s.startswith(PREFIX["abductive"]) else "Rival ") + s for n, s in rows}

    def _changed_sentence(self, user, model):
        claim, text = user.split("claim:")[1].split("Kinds of change")[0].strip(), user.split("Abstract:")[1].strip()
        changed = "Something quite different holds here."
        return {"kind": "cause", "abstract": text.replace(claim, changed), "changed_sentence": changed}

    def _verdicts(self, user, model):
        claims = re.findall(r"^(\d+)\. (.+)$", user.split("Claims:")[1].split("\nText:")[0], re.M)
        text, rows = user.split("\nText:")[1], []
        for number, claim in claims:
            there = claim in text or model != self.GOOD_JUDGE  # the bad judge keeps everything
            firm = claim.replace("may follow", "follows")
            if there:
                row = {"verdict": "kept", "change": "none", "quote": claim[:40]}
            elif firm in text:
                row = {"verdict": "blurred", "change": "stronger", "quote": firm[:40]}
            else:
                row = {"verdict": "lost", "change": "none", "quote": ""}
            rows.append({"claim": int(number), **row})
        return {"verdicts": rows}

    def known(self, explanation, model) -> bool:
        return chance(explanation, model, "known") < 0.45

    def _explanation_1(self, user, model):
        observation = user.split("Observation:")[1].split("\n")[0].strip()
        own = self.explanations[observation]
        wanted = range(1, 1 + int(re.search(r"(?:List|Add|Give) (\d+)", user)[1]))
        old = len(re.findall(r"^\d+\. ", user, re.M))  # ideas already on the list
        out = {f"explanation_{i}": f"Generic idea {old + i} about the {WORDS[int(chance(user, i, model) * 20)]}" for i in wanted}
        if self.known(own, model):
            out[f"explanation_{1 + int(chance(user, model, 'rank') * 5)}"] = own
        return out

    def _answer(self, user, model):
        options = dict(re.findall(r"^([ABCD])\. (.+)$", user, re.M))
        right = next(k for k, v in options.items() if v.startswith("Restated"))
        wrong = next(k for k in "ABCD" if k != right)
        return {"answer": right if chance(user, model) < (0.85 if "Observation:" in user else 0.3) else wrong}

    def _match(self, own, candidate, model) -> str:
        if candidate.removeprefix("Restated ") == own:
            return "same"
        # the model that prepares the options finds overlaps often enough to need a second list
        return "partial" if model != self.GOOD_JUDGE and chance(own, candidate) < 0.5 else "different"

    def _judgements(self, user, model):
        own = user.split("Reference:")[1].split("\n")[0].strip()
        rows = re.findall(r"^(\d+)\. (.+)$", user.split("Candidates:")[1], re.M)
        return {
            "judgements": [{"candidate": int(n), "match": self._match(own, c.strip(), model), "accounts": "yes"} for n, c in rows]
        }

    def _has_explanation(self, user, model):
        text = user.split("Abstract:")[1]
        there = "Feedback in the" in text
        return {"has_explanation": there, "explanation": "Feedback in the system explains it." if there else ""}

    def _verdict(self, user, model):
        puzzle, explanation = user.split("Text of the puzzle:")[1].split("Explanation that the reader has to find:")
        verdict = "stated" if explanation.strip() in puzzle else "hinted" if chance(user, "leak") < 0.2 else "open"
        return {"verdict": verdict, "quote": ""}

    def write(self, user, model):
        if "only have the beginning" in user:
            extra = f" Feedback in the {WORDS[int(chance(user, model) * 20)]} explains it."
            extra += " We show that it holds." if "opus" in model else "\n\nNote: this is my guess." if "haiku" in model else ""
            return user.split("\n\n", 1)[1] + (extra if chance(user, model, "fill") < 0.9 else "")
        if "These are my notes" in user:
            lines, protected = [s[2:] for s in user.splitlines() if s.startswith("- ")], []
        else:
            protected = [s[2:] for s in user.splitlines() if s.startswith("- ")]
            lines = split_text(user.split("\n\n")[-1])
        kept = []
        for s in lines:
            risk = 0.04 + 0.35 * ("zq" in s) + 0.2 * ("shorten" in user)
            if s.startswith(PREFIX["abductive"]):
                risk += 0.0 if self.known(s, model) else 0.35
            if s in protected:
                kept.append(s)
            elif chance(s, model, user, "drop") >= risk:
                kept.append(s.replace("may follow", "follows") if chance(s, model, user, "firm") < 0.3 else s)
        habit = ["These findings underscore a pivotal role."] if chance(user, model, "habit") < 0.7 else []
        return " ".join((kept or lines[:1]) + habit)
