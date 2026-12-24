"""Command line: python -m abrade <stage> [--split main] [--mode batch]

Stages run in this order. Those marked with a dollar sign call the Claude API.

  harvest      reference literature and candidate papers from arXiv
  screen     $ keep abstracts with a puzzle and the authors' own explanation
  ledger     $ break each abstract into claims with roles
  roles      $ second coder for the roles
  setups     $ context, observation, explanation, and three rivals written without sight of it
  neighbours   closest earlier papers from the arXiv search
  novelty      novelty weight of every claim (local embeddings)
  coauthor   $ polish, rewrite, guarded, condense, draft, complete
  chain      $ repeated rewriting
  controls   $ texts with known verdicts
  qualify    $ candidate judges on the controls, cheapest first, until one passes
  judge      $ verdict for every claim in every text      (--judge MODEL)
  judge2     $ second judge on a random share              (--judge MODEL)
  abduce     $ open and four-option abduction tasks
  match      $ compare written explanations with the authors' (--judge MODEL)
  supplied   $ what the model wrote where the explanation was missing (--judge MODEL)
  leaks      $ does the text of a puzzle give the explanation away?
  analyse      all statistics, written to results/<split>/summary.json
  figures      every figure of the paper, written to figures/
  spend        what has been spent so far
"""

from __future__ import annotations

import argparse
import importlib
import sys

from . import stages
from .arxiv_client import ArxivClient
from .config import DATA, load_config
from .corpus import harvest_candidates, harvest_reference
from .llm import LLM


def heavy(name: str):
    """Import a module that needs numpy and embeddings only when its stage is asked for."""
    return importlib.import_module(f".{name}", __package__)


def say(message: str) -> None:
    print(message, flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="abrade", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stage", nargs="+")
    parser.add_argument("--split", default="main", choices=["pilot", "main"])
    parser.add_argument("--mode", default="batch", choices=["batch", "sync"])
    parser.add_argument("--judge", default="")
    parser.add_argument("--config", default=None)
    args = parser.parse_args(argv)
    cfg = load_config(args.config)
    llm = LLM(cfg, log=say)
    judge = args.judge or cfg["judge"].get("primary", "")

    def arxiv() -> ArxivClient:
        return ArxivClient(DATA / "cache" / "arxiv")

    table = {
        "harvest": lambda: (harvest_candidates(cfg, arxiv(), say), harvest_reference(cfg, arxiv(), say)),
        "screen": lambda: stages.screen(cfg, llm, args.mode),
        "ledger": lambda: stages.ledger(cfg, llm, args.split, args.mode),
        "roles": lambda: stages.second_coder(cfg, llm, args.split, args.mode),
        "setups": lambda: stages.setups(cfg, llm, args.split, args.mode),
        "neighbours": lambda: heavy("novelty").harvest_neighbours(cfg, arxiv(), args.split, say),
        "novelty": lambda: heavy("novelty").compute(cfg, args.split, say),
        "coauthor": lambda: stages.coauthor(cfg, llm, args.split, args.mode),
        "chain": lambda: stages.chain(cfg, llm, args.split, args.mode),
        "controls": lambda: stages.controls(cfg, llm, args.split, args.mode),
        "qualify": lambda: say(f"judge: {heavy('analysis').qualify(cfg, llm, args.split, args.mode) or 'none passes'}"),
        "judge": lambda: stages.judge_split(cfg, llm, args.split, judge, args.mode),
        "judge2": lambda: stages.second_judge(cfg, llm, args.split, judge, args.mode),
        "abduce": lambda: stages.abduce(cfg, llm, args.split, args.mode),
        "match": lambda: stages.match(cfg, llm, args.split, judge, args.mode),
        "supplied": lambda: stages.supplied(cfg, llm, args.split, judge, args.mode),
        "leaks": lambda: stages.leaks(cfg, llm, args.split, args.mode),
        "analyse": lambda: heavy("analysis").run(cfg, args.split, log=say),
        "figures": lambda: heavy("diagrams").draw_all(cfg, args.split, say),
        "spend": lambda: say(f"spent ${llm.spent:.2f}, left ${llm.remaining:.2f} of ${cfg['budget']['cap_usd']:.2f}"),
    }
    for stage in args.stage:
        if stage not in table:
            parser.error(f"unknown stage {stage!r}")
        if stage in ("judge", "judge2", "match", "supplied") and not judge:
            parser.error(f"{stage} needs --judge or judge.primary in the config")
        table[stage]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
