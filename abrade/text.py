"""Text utilities: cleaning arXiv abstracts, splitting sentences, locating quotes."""

from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

_ABBREVIATIONS = (
    "e.g.",
    "i.e.",
    "et al.",
    "cf.",
    "vs.",
    "Fig.",
    "Figs.",
    "Eq.",
    "Eqs.",
    "Sec.",
    "Ref.",
    "Refs.",
    "approx.",
    "ca.",
    "resp.",
    "Dr.",
    "Prof.",
    "St.",
    "No.",
    "Nos.",
    "a.k.a.",
    "w.r.t.",
    "etc.",
    "viz.",
    "Mr.",
    "Ms.",
    "U.S.",
    "U.K.",
    "Ph.D.",
    "M.Sc.",
)
_HEADINGS = frozenset(
    """abstract introduction background context motivation purpose aim aims objective objectives method methods
    result results discussion conclusion conclusions""".split()
)
_DOT = "\u2024"  # one-dot leader stands in for a protected full stop

_LATEX_WRAPPERS = re.compile(r"\\(?:emph|textit|textbf|texttt|textsc|textrm|text|mathrm|mbox)\{([^{}]*)\}")
_LATEX_CITE = re.compile(r"~?\\(?:cite|citep|citet|ref|eqref|label|footnote)\{[^{}]*\}")
_LATEX_SWITCH = re.compile(r"\{\\(?:it|bf|em|sl|sc|tt|rm)\s+([^{}]*)\}")

STOPWORDS = frozenset(
    """a about above after again against all also although among an and any are as at be because been
    before being below between both but by can could did do does doing down during each either few for
    from further had has have having he her here hers him his how however i if in into is it its itself
    just may me might more most much must my neither no nor not now of off on once only onto or other
    our ours out over own per rather same she should since so some such than that the their theirs them
    then there these they this those through thus to too under until up upon us very via was we were
    what when where whether which while who whom why will with within without would yet you your""".split()
)


def clean_abstract(text: str) -> str:
    """Undo line wrapping and unwrap the LaTeX that authors leave in arXiv abstracts."""
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = _LATEX_CITE.sub("", text)
    for _ in range(3):
        text = _LATEX_WRAPPERS.sub(r"\1", text)
        text = _LATEX_SWITCH.sub(r"\1", text)
    text = text.replace("~", " ").replace("``", '"').replace("''", '"')
    text = re.sub(r"\\([%&#_$])", r"\1", text) if "$" not in text else re.sub(r"\\([%&#])", r"\1", text)
    text = re.sub(r"\s+([,.;:])", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def sentences(text: str) -> list[str]:
    """Rule-based splitter; good enough for abstracts and free of model downloads."""
    protected = text
    for abbr in _ABBREVIATIONS:
        protected = protected.replace(abbr, abbr.replace(".", _DOT))
    # initials and decimals: "J. Smith", "0.5"
    protected = re.sub(r"\b([A-Z])\.(?=\s[A-Z][a-z])", rf"\1{_DOT}", protected)
    parts = re.split(r"(?<=[.!?])[\"')\]]*\s+(?=[\"'(\[$\\]?[A-Z0-9$\\])", protected)
    out, heading = [], ""
    for part in (p.replace(_DOT, ".").strip() for p in parts):
        if part.rstrip(".:").lower() in _HEADINGS:  # "Aims." belongs to the sentence after it
            heading += part + " "
        elif out and not heading and part.endswith((".", "]", ")")) and len(re.findall(r"[A-Za-z]{2,}", part)) < 3:
            out[-1] += " " + part  # the rest of a reference: "Rev.", "112, 40005 (2015)]."
        elif part:
            out.append(heading + part)
            heading = ""
    return out


def words(text: str) -> list[str]:
    return re.findall(r"[A-Za-z][A-Za-z'\-]*[A-Za-z]|[A-Za-z]|\d+(?:\.\d+)?", text)


def word_count(text: str) -> int:
    return len(text.split())


def math_share(text: str) -> float:
    """Share of characters inside $...$."""
    if not text:
        return 0.0
    return sum(len(m) for m in re.findall(r"\$[^$]*\$", text)) / len(text)


def content_tokens(text: str) -> list[str]:
    """Lower-cased content words with a light suffix strip, for lexical novelty."""
    text = re.sub(r"\$[^$]*\$", " ", text)
    out = []
    for token in words(text):
        token = token.lower().strip("'-")
        if len(token) < 3 or token in STOPWORDS or token[0].isdigit():
            continue
        out.append(_light_stem(token))
    return out


def _light_stem(token: str) -> str:
    for suffix, keep in (("ies", "y"), ("sses", "ss"), ("ing", ""), ("edly", ""), ("ed", ""), ("ly", ""), ("s", "")):
        if token.endswith(suffix) and len(token) - len(suffix) >= 4:
            if suffix == "s" and token.endswith(("ss", "us", "is")):
                return token
            return token[: len(token) - len(suffix)] + keep
    return token


def content_bigrams(text: str) -> set[tuple[str, str]]:
    """Unordered pairs of neighbouring content words within a sentence."""
    pairs: set[tuple[str, str]] = set()
    for sentence in sentences(text):
        toks = content_tokens(sentence)
        pairs.update(tuple(sorted(p)) for p in zip(toks, toks[1:], strict=False) if p[0] != p[1])
    return pairs


def looks_english(text: str) -> bool:
    toks = [t.lower() for t in words(text)]
    if len(toks) < 20:
        return False
    return sum(t in STOPWORDS for t in toks) / len(toks) > 0.22


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower()
    text = text.translate(
        str.maketrans({"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-", "\u2212": "-"})
    )
    return re.sub(r"\s+", " ", text).strip(" .;:,\"'")


def locate_quote(quote: str, text: str, min_ratio: float = 0.88) -> tuple[int, float]:
    """Find the sentence of `text` that a quote comes from.

    Returns (sentence index, match quality). Index -1 means the quote is not there, which is how
    invented quotations are caught.
    """
    sents = sentences(text)
    q = _norm(quote)
    if not q:
        return -1, 0.0
    for i, sent in enumerate(sents):
        if q in _norm(sent):
            return i, 1.0
    whole = _norm(text)
    if q in whole:  # spans a sentence boundary: use the sentence where it starts
        pos, seen = whole.index(q), 0
        for i, sent in enumerate(sents):
            seen += len(_norm(sent)) + 2
            if pos < seen:
                return i, 1.0
        return len(sents) - 1, 1.0
    best, best_i = 0.0, -1
    for i, sent in enumerate(sents):
        s = _norm(sent)
        matcher = SequenceMatcher(None, q, s, autojunk=False)
        covered = sum(b.size for b in matcher.get_matching_blocks() if b.size > 3) / max(len(q), 1)
        if covered > best:
            best, best_i = covered, i
    return (best_i, best) if best >= min_ratio else (-1, best)


def drop_sentence(text: str, index: int) -> str:
    """The deletion control: the same abstract without one sentence."""
    sents = sentences(text)
    return " ".join(s for i, s in enumerate(sents) if i != index)
