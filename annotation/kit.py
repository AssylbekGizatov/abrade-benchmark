"""Blind annotation sheets for people, and agreement once they are filled in.

python annotation/kit.py make --pairs 200 --coders 2
python annotation/kit.py score
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from abrade.config import DATA, HOME, RESULTS, load_config, read_jsonl  # noqa: E402
from abrade.metrics import ROLES  # noqa: E402
from abrade.stats import kappa_interval, level_kappa  # noqa: E402

LEVEL = {"lost": 0, "altered": 0, "blurred": 1, "kept": 2}
OUT = HOME / "annotation"
KEY = OUT / "key.json"


def make(cfg: dict, pairs: int, coders: int, split: str = "main") -> None:
    """Sample claim-text pairs so that every judge verdict and both kinds of claim are represented.

    Verdicts are very unequal in frequency, so rows are drawn in equal numbers per verdict. The key
    with the judge's verdicts stays in key.json and is not part of the sheets.
    """
    items = {i["id"]: i for i in read_jsonl(DATA / "items" / f"{split}.jsonl")}
    texts = {t["tid"]: t for t in read_jsonl(RESULTS / split / "texts.jsonl.gz")}
    groups = defaultdict(list)
    for v in read_jsonl(RESULTS / split / "verdicts.jsonl.gz"):
        if v["tid"] in texts:
            claim = items[texts[v["tid"]]["item"]]["claims"][v["cid"] - 1]
            groups[v["verdict"], claim["role"] == "abductive"].append(v)
    rng, chosen = random.Random(cfg["seed"]), []
    for rows in groups.values():
        chosen += rng.sample(rows, min(len(rows), pairs // len(groups)))
    key = {}
    sheet = []
    for n, v in enumerate(chosen, 1):
        text = texts[v["tid"]]
        item = items[text["item"]]
        claim = item["claims"][v["cid"] - 1]
        code = f"R{n:04d}"
        key[code] = {"item": item["id"], "judge": v["verdict"], "ledger_role": claim["role"], "tid": v["tid"], "cid": v["cid"]}
        sheet.append(
            {
                "row": code,
                "claim": claim["text"],
                "text": text["text"],
                "verdict": "",
                "original": item["abstract"],
                "role": "",
                "comment": "",
            }
        )
    OUT.mkdir(exist_ok=True)
    KEY.write_text(json.dumps(key, indent=1), encoding="utf-8")
    for coder in range(1, coders + 1):
        rng.shuffle(sheet)
        with open(OUT / f"sheet_coder{coder}.csv", "w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(sheet[0]))
            writer.writeheader()
            writer.writerows(sheet)
    print(f"{len(sheet)} rows for {coders} coders")


def score(cfg: dict) -> None:
    key = json.loads(KEY.read_text(encoding="utf-8"))
    sheets = {
        p.stem.removeprefix("sheet_"): pd.read_csv(p, encoding="utf-8-sig", dtype=str).set_index("row")
        for p in sorted(OUT.glob("sheet_coder*.csv"))
    }
    table = pd.DataFrame(key).T
    for name, sheet in sheets.items():
        table[name] = sheet["verdict"].str.strip().str.lower()
        table[f"{name}_role"] = sheet["role"].str.strip().str.lower()
    names = ["judge", *sheets]
    unknown = {n: sorted(set(table[n].dropna()) - set(LEVEL)) for n in sheets}
    if any(unknown.values()) or table[list(sheets)].isna().any().any():
        raise SystemExit(f"fill every row with kept, blurred, altered or lost; found {unknown}")
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            d = table[["item", a, b]].copy()
            d["a"], d["b"] = d[a].map(LEVEL), d[b].map(LEVEL)
            k = kappa_interval(d, "a", "b", [0, 1, 2], "linear", cfg)
            equal = (d[a] == d[b]).mean()
            print(f"verdict  {a:8s} {b:8s} kappa {k['estimate']:.2f} [{k['lo']:.2f}, {k['hi']:.2f}]  equal {equal:.0%}")
            assert abs(k["estimate"] - level_kappa(d[a], d[b])) < 1e-9
    roles = ["ledger_role", *(f"{n}_role" for n in sheets)]
    for i, a in enumerate(roles):
        for b in roles[i + 1 :]:
            d = table[table[[a, b]].isin(ROLES).all(axis=1)]
            if len(d):
                k = kappa_interval(d, a, b, list(ROLES), None, cfg)
                print(f"role     {a:13s} {b:13s} kappa {k['estimate']:.2f} [{k['lo']:.2f}, {k['hi']:.2f}]")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["make", "score"])
    parser.add_argument("--pairs", type=int, default=200)
    parser.add_argument("--coders", type=int, default=2)
    args = parser.parse_args()
    config = load_config()
    if args.action == "make":
        make(config, args.pairs, args.coders)
    else:
        score(config)
