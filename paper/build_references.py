"""Build paper/references.json (CSL-JSON) from Crossref and DataCite.

Records are fetched by identifier, so authors, titles, years and pages come from the registries.
The reviewed version is cited where Crossref has one, the preprint otherwise. Only the few works
without a DOI are entered by hand, with the source of each entry noted.

    python paper/build_references.py
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

import httpx

OUT = Path(__file__).with_name("references.json")

DOI = {
    "harman1965": "10.2307/2183532",
    "schurz2008": "10.1007/s11229-007-9223-4",
    "magnani2009": "10.1007/978-3-642-03631-6",
    "frankfurt1958": "10.2307/2021966",
    "holton1979": "10.1007/978-3-322-91080-6_9",
    "uzzi2013": "10.1126/science.1240474",
    "wang2017": "10.1016/j.respol.2017.06.006",
    "shi2023": "10.1038/s41467-023-36741-4",
    "park2023": "10.1038/s41586-022-05543-x",
    "doshi2024": "10.1126/sciadv.adn5290",
    "kobak2025": "10.1126/sciadv.adt3813",
    "kusumegi2025": "10.1126/science.adw3000",
    "hao2026": "10.1038/s41586-025-09922-y",
    "peters2025": "10.1098/rsos.241776",
    "feng2026": "10.1038/s41746-026-03556-8",
    "centonze2026": "10.18653/2026.wasp-1.15",
    "monroe2008": "10.1093/pan/mpn018",
    "liangzeger1986": "10.1093/biomet/73.1.13",
    "cohen1968": "10.1037/h0026256",
    "efron1993": "10.1007/978-1-4899-4541-9",
    "gebru2021": "10.1145/3458723",
    # reviewed versions of papers that are also on arXiv
    "agarwal2024": "10.1145/3706598.3713564",
    "anderson2024": "10.1145/3635636.3656204",
    "belem2026": "10.18653/2026.emnlp-main.931",
    "del2022": "10.18653/v1/2023.starsem-1.28",
    "gupta2025": "10.18653/v1/2025.acl-long.1249",
    "gururangan2018": "10.18653/v1/N18-2017",
    "isch2026": "10.18653/v1/2026.acl-long.746",
    "jiang2025": "10.52202/085713-2732",
    "liang2024": "10.52202/087200-0229",
    "liu2025": "10.18653/v1/2026.findings-acl.644",
    "min2023": "10.18653/v1/2023.emnlp-main.741",
    "mohamed2025": "10.18653/v1/2025.acl-long.371",
    "panickssery2024": "10.52202/079017-2197",
    "poliak2018": "10.18653/v1/S18-2023",
    "reuel2024": "10.52202/079017-0685",
    "sainz2023": "10.18653/v1/2023.findings-emnlp.722",
    "schopf2026": "10.63317/4c3gy3f7epnj",
    "wu2026": "10.18653/v1/2026.findings-acl.1607",
    "xiao2023": "10.1145/3626772.3657878",
    "zheng2023": "10.52202/075280-2020",
}
ARXIV = {
    "padmakumar2024": "2309.05196",
    "kirk2023": "2310.06452",
    "perez2024": "2407.04503",
    "abdulhai2026": "2603.18161",
    "kaliutau2026": "2611.37726",
    "lin2025": "2504.12317",
    "kosch2026": "2609.23090",
    "bao2026": "2606.08251",
    "sternlicht2026": "2610.02022",
    "si2024": "2409.04109",
    "bhagavatula2019": "1908.05739",
    "he2025": "2509.24096",
    "salimi2026survey": "2604.08016",
    "salimi2026bench": "2611.10705",
    "sood2025": "2507.08264",
    "zhong2026": "2607.15766",
    "chen2025": "2510.15614",
    "friedman2022": "2210.02410",
    "wang2020minilm": "2002.10957",
    "kassis2026": "2609.00065",
    "jo2026": "2604.03529",
    "jang2026": "2603.16131",
}
BY_HAND = [
    # record read on proceedings.mlr.press/v306/zahavy26a.html
    {
        "id": "zahavy2026",
        "type": "paper-conference",
        "title": "Position: LLMs can't jump",
        "author": [{"family": "Zahavy", "given": "Tom"}],
        "container-title": "Proceedings of the 43rd International Conference on Machine Learning",
        "collection-title": "Proceedings of Machine Learning Research",
        "volume": "306",
        "page": "172863-172872",
        "issued": {"date-parts": [[2026]]},
        "URL": "https://proceedings.mlr.press/v306/zahavy26a.html",
    },
    # cited by volume and paragraph, as is usual for this edition
    {
        "id": "peirce1934",
        "type": "book",
        "title": "Collected papers of Charles Sanders Peirce. Volume V: Pragmatism and pragmaticism",
        "author": [{"family": "Peirce", "given": "Charles Sanders"}],
        "editor": [{"family": "Hartshorne", "given": "Charles"}, {"family": "Weiss", "given": "Paul"}],
        "publisher": "Harvard University Press",
        "publisher-place": "Cambridge, MA",
        "issued": {"date-parts": [[1934]]},
    },
    {
        "id": "holm1979",
        "type": "article-journal",
        "title": "A simple sequentially rejective multiple test procedure",
        "author": [{"family": "Holm", "given": "Sture"}],
        "container-title": "Scandinavian Journal of Statistics",
        "volume": "6",
        "issue": "2",
        "page": "65-70",
        "issued": {"date-parts": [[1979]]},
        "URL": "https://www.jstor.org/stable/4615733",
    },
    {
        "id": "lipton2004",
        "type": "book",
        "title": "Inference to the best explanation",
        "edition": "2",
        "author": [{"family": "Lipton", "given": "Peter"}],
        "publisher": "Routledge",
        "publisher-place": "London",
        "issued": {"date-parts": [[2004]]},
        "DOI": "10.4324/9780203470855",
    },
]
KEEP = (
    "type",
    "title",
    "author",
    "editor",
    "container-title",
    "volume",
    "issue",
    "page",
    "publisher",
    "DOI",
    "issued",
    "article-number",
)
TYPES = {
    "journal-article": "article-journal",
    "proceedings-article": "paper-conference",
    "book-chapter": "chapter",
    "monograph": "book",
}
PEOPLE = {  # names that a registry splits in the wrong place
    ("Hal Daumé", "III"): {"family": "Daumé", "given": "Hal", "suffix": "III"},
    ("Ronan Le", "Bras"): {"family": "Le Bras", "given": "Ronan"},
}
YEAR = {"schurz2008": 2008}  # volume 164 of Synthese; Crossref gives the online date
PAGES = {"harman1965": "88-95", "frankfurt1958": "593-597"}  # Crossref gives the first page only
VOLUMES = {  # from the Crossref record of the whole book, 10.1007/978-3-322-91080-6
    "holton1979": {
        "container-title": "Albert Einstein: His influence on physics, philosophy and politics",
        "editor": [{"family": "Aichelburg", "given": "Peter C."}, {"family": "Sexl", "given": "Roman U."}],
    },
}


# --- titles in sentence case, as APA asks ------------------------------------
NAMES = {
    "Western",
    "Chinese",
    "Einstein's",
    "Peirce's",
    "Vendi",
    "Score",
    "Detective",
    "Chatbot",
    "Arena",
    "MT-Bench",
    "C-Pack",
    "Scientific Agent Skills",
}


def sentence_case(title: str) -> str:
    """Lower-case every word except the first of a title or subtitle, names, and words with inner capitals."""
    phrases = {f"\x00{i}\x00": name for i, name in enumerate(n for n in NAMES if " " in n)}
    for mark, name in phrases.items():
        title = title.replace(name, mark)

    def lower(word: str) -> str:
        special = sum(ch.isupper() for ch in word) > 1 or any(ch.isdigit() for ch in word)
        return word if special else word.lower()

    out, start = [], True
    for token in title.split():
        core = re.sub(r"^\W+|\W+$", "", token.replace("’", "'"))
        parts = token.split("-")
        if core not in NAMES and "\x00" not in token:
            parts = [part if start and i == 0 else lower(part) for i, part in enumerate(parts)]
        out.append("-".join(parts))
        start = token[-1] in ":?!"
    text = " ".join(out)
    for mark, name in phrases.items():
        text = text.replace(mark, name)
    return text


def plain(value) -> str:
    text = value[0] if isinstance(value, list) and value else value or ""
    return " ".join(re.sub(r"<[^>]+>", "", text).split())


def tidy(key: str, rec: dict, arxiv: str = "") -> dict:
    out = {k: rec[k] for k in KEEP if rec.get(k)}
    if "container-title" in out:
        # the style would capitalise a name that starts with a small letter
        out["container-title"] = re.sub(r"^npj\b", '<span class="nocase">npj</span>', plain(out["container-title"]))
    out["title"] = sentence_case(re.sub(r"\s*\(Just accepted.*?\)", "", plain(out["title"])).rstrip("."))
    out["title"] = re.sub("\u2019(\\w+)\u2019", "\u2018\\1\u2019", out["title"])  # a word between two closing quotes
    people = [{k: _case(a[k]) for k in ("family", "given", "literal") if a.get(k)} for a in rec.get("author", [])]
    out["author"] = [PEOPLE.get((a.get("given"), a.get("family")), a) for a in people]
    out["type"] = TYPES.get(out["type"], out["type"])
    if arxiv:
        out |= {
            "type": "article",
            "publisher": "arXiv",
            "number": f"arXiv:{arxiv}",
            "DOI": f"10.48550/arXiv.{arxiv}",
            "genre": "Preprint",
        }
        out.pop("container-title", None)
    if key in YEAR:
        out["issued"] = {"date-parts": [[YEAR[key]]]}
    if "article-number" in out and "page" not in out:
        out["page"] = out.pop("article-number")
    out.pop("article-number", None)
    if key in PAGES:
        out["page"] = PAGES[key]
    out |= VOLUMES.get(key, {})
    if out["type"] == "book":
        out.pop("container-title", None)  # the name of a series, not of a volume
    return {"id": key, **out}


def _case(name: str) -> str:
    return name.title() if name.isupper() and len(name) > 3 else name


def main() -> None:
    entries = list(BY_HAND)
    with httpx.Client(timeout=30, follow_redirects=True, headers={"User-Agent": "reference-builder/0.1"}) as client:

        def fetch(url: str) -> dict:
            for attempt in range(6):
                r = client.get(url)
                if r.status_code != 429 and r.status_code < 500:
                    break
                time.sleep(4 * (attempt + 1))
            r.raise_for_status()
            return r.json()

        for key, doi in DOI.items():
            entries.append(tidy(key, fetch(f"https://api.crossref.org/works/{doi}")["message"]))
            time.sleep(0.5)
        for key, number in ARXIV.items():
            url = f"https://api.datacite.org/dois/application/vnd.citationstyles.csl+json/10.48550/arXiv.{number}"
            entries.append(tidy(key, fetch(url), number))
    text = json.dumps(sorted(entries, key=lambda e: e["id"]), ensure_ascii=False, indent=1) + "\n"
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"{len(entries)} references")


if __name__ == "__main__":
    main()
