"""arXiv API client: polite, cached, restartable.

The API is free and needs no key. It asks clients to wait three seconds between calls, so the
raw feeds are cached on disk and a second run costs nothing. Author names are not kept: the
benchmark needs the text and the identifier, not the people.
"""

from __future__ import annotations

import gzip
import hashlib
import time
import urllib.parse
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

import httpx

from .text import clean_abstract

API = "https://export.arxiv.org/api/query"
NS = {
    "a": "http://www.w3.org/2005/Atom",
    "x": "http://arxiv.org/schemas/atom",
    "o": "http://a9.com/-/spec/opensearch/1.1/",
}


@dataclass(frozen=True)
class Paper:
    id: str
    version: int
    title: str
    abstract: str
    primary: str
    categories: list[str]
    published: str
    updated: str
    n_authors: int
    comment: str

    def to_dict(self) -> dict:
        return asdict(self)


class ArxivError(RuntimeError):
    pass


class ArxivClient:
    def __init__(self, cache_dir: str | Path, delay: float = 3.1, timeout: float = 90.0, retries: int = 7):
        self.cache = Path(cache_dir)
        self.cache.mkdir(parents=True, exist_ok=True)
        self.delay, self.retries = delay, retries
        self._last = 0.0
        self._http = httpx.Client(
            timeout=timeout,
            follow_redirects=True,
            headers={"User-Agent": "abrade-benchmark/0.1 (research; arXiv API client)"},
        )

    def query(
        self,
        search: str,
        start: int = 0,
        max_results: int = 100,
        sort_by: str = "submittedDate",
        sort_order: str = "ascending",
    ) -> tuple[list[Paper], int]:
        """Return (papers, total number of matches)."""
        params = {
            "search_query": search,
            "start": start,
            "max_results": max_results,
            "sortBy": sort_by,
            "sortOrder": sort_order,
        }
        xml = self._get(params)
        return parse_feed(xml)

    def _get(self, params: dict) -> bytes:
        url = f"{API}?{urllib.parse.urlencode(params)}"
        path = self.cache / f"{hashlib.sha256(url.encode()).hexdigest()[:24]}.xml.gz"
        if path.exists():
            return gzip.decompress(path.read_bytes())
        wait, last_error = self.delay, "no response"
        for _ in range(self.retries):
            pause = self._last + self.delay - time.monotonic()
            if pause > 0:
                time.sleep(pause)
            try:
                response = self._http.get(url)
                self._last = time.monotonic()
                if response.status_code == 200:
                    papers, total = parse_feed(response.content)
                    # the API sometimes answers a valid query with an empty page; ask again
                    if papers or total <= params["start"]:
                        path.write_bytes(gzip.compress(response.content, mtime=0))
                        return response.content
                    last_error = f"empty page, {total} matches announced"
                else:
                    last_error = f"HTTP {response.status_code}"
            except (httpx.HTTPError, ET.ParseError) as exc:
                self._last = time.monotonic()
                last_error = type(exc).__name__
            wait = min(wait * 2, 90)
            time.sleep(wait)
        raise ArxivError(f"{last_error} after {self.retries} tries: {url}")


def parse_feed(xml: bytes) -> tuple[list[Paper], int]:
    root = ET.fromstring(xml)
    total = int(root.findtext("o:totalResults", default="0", namespaces=NS))
    papers = []
    for entry in root.findall("a:entry", NS):
        raw_id = entry.findtext("a:id", default="", namespaces=NS)
        if "/abs/" not in raw_id:
            continue  # error entries
        arxiv_id = raw_id.split("/abs/")[1]
        base, _, version = arxiv_id.rpartition("v")
        primary = entry.find("x:primary_category", NS)
        papers.append(
            Paper(
                id=base or arxiv_id,
                version=int(version) if version.isdigit() else 1,
                title=" ".join(entry.findtext("a:title", default="", namespaces=NS).split()),
                abstract=clean_abstract(entry.findtext("a:summary", default="", namespaces=NS)),
                primary=primary.get("term", "") if primary is not None else "",
                categories=[c.get("term", "") for c in entry.findall("a:category", NS)],
                published=entry.findtext("a:published", default="", namespaces=NS)[:10],
                updated=entry.findtext("a:updated", default="", namespaces=NS)[:10],
                n_authors=len(entry.findall("a:author", NS)),
                comment=" ".join(entry.findtext("x:comment", default="", namespaces=NS).split()),
            )
        )
    return papers, total


def category_query(categories: list[str]) -> str:
    return "(" + " OR ".join(f"cat:{c}" for c in categories) + ")"


def date_clause(start: date, end: date) -> str:
    return f"submittedDate:[{start:%Y%m%d}0000 TO {end:%Y%m%d}2359]"


def in_stratum(primary: str, categories: list[str]) -> bool:
    """True if the primary category belongs to the stratum ('cond-mat.*' matches any subfield)."""
    for cat in categories:
        if cat.endswith(".*"):
            head = cat[:-2]
            if primary == head or primary.startswith(head + "."):
                return True
        elif primary == cat:
            return True
    return False
