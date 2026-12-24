# ABRADE

**A Benchmark for Novelty Loss and Machine Abduction in Human-LLM Co-Authored Research Writing**

ABRADE stands for ABduction, Retention And Drift Evaluation. It answers two questions about language models that take part in writing papers.

1. **Novelty loss.** Which claims disappear when a model polishes, rewrites or drafts a text, and are they the new ones?
2. **Machine abduction.** Can the same model find the authors' explanation when it sees only the puzzle?

Both are measured on the same papers, claim by claim.

![Concept](figures/fig1_concept.png)

## Results

<!-- results:start -->
Not available yet.
<!-- results:end -->

The paper is in [`paper/`](paper). Every number in it is read from [`results/main/summary.json`](results/main).

## How it works

![Data flow](figures/fig2_data_flow.png)

1. Abstracts are taken from arXiv: 2018-2019, before language models, and November-December 2026, after the training cutoff of every tested model.
2. Papers that state a puzzle and the authors' own explanation are kept. Each abstract is split into claims. Every claim has a role (background, puzzle, abductive, deductive, inductive, method) and a novelty weight, which is its distance from earlier literature.
3. Track A: three models polish, rewrite, rewrite with a list of protected claims, shorten to half, draft from notes, and rewrite five times in a row.
4. Track B: the same models get the puzzle without the explanation. They write five explanations, or choose one of four.
5. A judge decides for each claim whether it was kept, blurred, altered or lost, and names the change. The judge is admitted only after it passes controls with known answers.

## Use it

![User flow](figures/fig3_user_flow.png)

Python 3.11 or newer.

```
pip install -e .
cp .env.example .env        # put your Anthropic API key there
```

[`requirements-lock.txt`](requirements-lock.txt) holds the exact versions of the published run.

The spending cap is `budget.cap_usd` in [`configs/default.yaml`](configs/default.yaml). A request is not sent if its forecast would cross the cap. All responses are cached, so a second run costs nothing.

Reproduce the statistics and the figures from the published outputs, without a key:

```
python -m abrade analyse
jupyter lab notebooks
```

Test another Claude model: add its name to `models.under_test` and its price to `prices`, then run the stages in order.

```
python -m abrade harvest screen ledger roles setups neighbours novelty --split pilot
python -m abrade coauthor chain controls qualify abduce --split pilot
python -m abrade judge match supplied leaks analyse --split pilot --judge claude-opus-5-6
python -m abrade spend
```

The same commands with `--split main` run the full benchmark. `python -m abrade --help` lists the stages and shows which of them cost money.

Models of other vendors need one method: replace `LLM._run_sync` in [`abrade/llm.py`](abrade/llm.py) with a call to their API. Nothing else depends on the vendor.

## What is where

| Folder | Content |
|---|---|
| [`abrade/`](abrade) | arXiv parser, claim ledger, experiments, metrics, statistics, figures |
| [`abrade/prompts/`](abrade/prompts) | every prompt, one file each |
| [`configs/`](configs) | everything that defines a run |
| [`data/`](data) | candidates, items with claims, puzzle set-ups |
| [`results/`](results) | generated texts, verdicts, matches, cost ledger, summary |
| [`notebooks/`](notebooks) | five notebooks with the analysis, executed |
| [`docs/`](docs) | pre-analysis plan with deviation log, datasheet |
| [`annotation/`](annotation) | kit for checking the verdicts by people |
| [`paper/`](paper) | text, references, build script |
| [`tests/`](tests) | unit tests and a full run on made-up literature with planted effects |

## Limits

* No person has checked the claims, roles and verdicts yet. They come from models that passed the controls. The [annotation kit](annotation/GUIDELINES.md) is ready for this step.
* Abstracts only, English only, models of one vendor.
* The novelty weight is a distance from earlier text. It is not a judgement of merit.

## Tests

```
pip install -e ".[dev]"
pytest
```

The tests do not use the network or a key.

## Licence and citation

Code: MIT. Abstracts are arXiv metadata, which arXiv distributes under CC0 1.0. Claims, generated texts and verdicts: CC BY 4.0.

See [`CITATION.cff`](CITATION.cff). Study design and statistics were prepared with Scientific Agent Skills (Kassis et al., 2026, [arXiv:2609.00065](https://doi.org/10.48550/arXiv.2609.00065)).
