"""Configuration and paths. Every stage reads the same YAML file."""

from __future__ import annotations

import gzip
import json
import os
import re
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
# set ABRADE_HOME to keep your own runs apart from the published ones
HOME = Path(os.environ.get("ABRADE_HOME", ROOT))
DATA = HOME / "data"
RESULTS = HOME / "results"
PROMPTS = Path(__file__).resolve().parent / "prompts"


def load_config(path: str | os.PathLike | None = None) -> dict[str, Any]:
    own = HOME / "configs" / "default.yaml"
    path = Path(path) if path else own if own.exists() else ROOT / "configs" / "default.yaml"
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def cells(cfg: dict) -> Iterator[tuple[str, str]]:
    """All (epoch, stratum) cells in a fixed order."""
    for epoch in cfg["epochs"]:
        for stratum in cfg["strata"]:
            yield epoch, stratum


def write_jsonl(path: str | os.PathLike, rows: Iterable[dict]) -> int:
    """Write rows as JSON lines; a .gz suffix turns compression on."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    n = 0
    if path.suffix == ".gz":
        # mtime=0 keeps the archive byte-identical between runs
        with open(tmp, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as fh:
            for row in rows:
                fh.write((json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8"))
                n += 1
    else:
        with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            for row in rows:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                n += 1
    os.replace(tmp, path)
    return n


def read_jsonl(path: str | os.PathLike) -> list[dict]:
    path = Path(path)
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def prompt(name: str, **values: Any) -> str:
    """Fill a prompt template. Uses <<name>> so that braces in text stay untouched."""
    text = (PROMPTS / f"{name}.txt").read_text(encoding="utf-8").strip()
    return re.sub(r"<<(\w+)>>", lambda m: str(values[m[1]]), text)  # one pass: abstracts may contain << themselves
