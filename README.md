# ABRADE

**A Benchmark for Novelty Loss and Machine Abduction in Human-LLM Co-Authored Research Writing**

ABRADE stands for ABduction, Retention And Drift Evaluation. It answers two questions about language models that take part in writing papers.

1. **Novelty loss.** Which claims disappear when a model polishes, rewrites or drafts a text, and are they the new ones?
2. **Machine abduction.** Can the same model find the authors' explanation when it sees only the puzzle?

Both are measured on the same papers, claim by claim.

![Concept](figures/fig1_concept.png)

## Results

<!-- results:start -->
144 papers, 1,789 claims, 32,163 verdicts, three models. Verdicts come from Claude Sonnet 5.6, not from people.

* New claims are not lost more often than familiar ones.
* Explanations are damaged more often than deductive and inductive results, 15.5 against 7.3 of 100 in a rewrite. The most frequent change is that they are stated with more certainty than the authors used.
* The models name the authors' explanation at the first attempt in 41% of cases. A model that can find an explanation does not keep it better.
* A list of three protected claims raises the share of them that stays intact from 88% to 99.7%.

What happened to the claims, by request (95% intervals in brackets):

| Condition | Kept, % | Blurred, % | Altered, % | Lost, % | Claim loss | Novelty loss | Novelty premium |
| :------------------- | -----: | --------: | --------: | -----: | --------------------: | --------------------: | -------------------------: |
| L1 polish | 98.0 | 1.9 | 0.1 | 0.0 | 0.010 [0.008, 0.013] | 0.011 [0.008, 0.013] | 0.0001 [−0.0003, 0.0004] |
| L2 rewrite | 89.1 | 10.7 | 0.1 | 0.2 | 0.057 [0.050, 0.064] | 0.057 [0.050, 0.064] | 0.0003 [−0.0009, 0.0015] |
| L2g guarded rewrite | 95.5 | 4.3 | 0.0 | 0.2 | 0.024 [0.021, 0.028] | 0.024 [0.020, 0.028] | −0.0003 [−0.0010, 0.0004] |
| L2c condense | 49.1 | 42.5 | 0.1 | 8.3 | 0.295 [0.281, 0.308] | 0.295 [0.282, 0.308] | 0.0003 [−0.0016, 0.0023] |
| L3 draft | 96.3 | 3.6 | 0.0 | 0.1 | 0.019 [0.016, 0.023] | 0.020 [0.016, 0.023] | 0.0001 [−0.0004, 0.0006] |

The seven tests that were fixed in advance:

|  | Contrast | Estimate [95% CI] | p | p, Holm | Outcome |
| :---- | :-------------------------------------------- | ------------------------: | ------: | -----: | :------------- |
| H1a | Novelty premium, rewrite | 0.0003 [−0.0009, 0.0015] | .585 | 1.000 | not supported |
| H1b | Novelty premium, condense | 0.0003 [−0.0016, 0.0023] | .776 | 1.000 | not supported |
| H2a | Abductive minus deductive and inductive, rewrite | −0.043 [−0.061, −0.025] | < .001 | .001 | supported |
| H2b | Abductive minus deductive and inductive, condense | −0.073 [−0.114, −0.033] | < .001 | .002 | supported |
| H3 | Choosing (corrected) minus writing first | −0.028 [−0.112, 0.057] | .519 | 1.000 | not supported |
| H4 | Recovery 0 to 1, probability that the claim is kept | 0.008 [−0.028, 0.045] | .654 | 1.000 | not supported |
| H5 | Protected claims, guarded minus plain rewrite | 0.060 [0.048, 0.072] | < .001 | .001 | supported |

![What happened to the claims](figures/fig4_verdicts.png)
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
git clone https://github.com/AssylbekGizatov/abrade-benchmark
cd abrade-benchmark
pip install -e .
cp .env.example .env        # put your Anthropic API key there
```

[`requirements-lock.txt`](requirements-lock.txt) holds the exact versions of the published run.

The spending cap is `budget.cap_usd` in [`configs/default.yaml`](configs/default.yaml). A request is not sent if its forecast would cross the cap. All responses are cached, so a second run costs nothing.

Reproduce the statistics and the figures from the published outputs, without a key. The first run downloads a small embedding model and takes about ten minutes on four cores. The numbers are the same as in the paper; similarities between texts can differ in the fifth decimal.

```
pip install -e ".[notebooks]"
python -m abrade analyse figures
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

Code: MIT. Abstracts are arXiv metadata, which arXiv distributes under CC0 1.0. Claims, generated texts and verdicts: CC BY 4.0. The citation style `paper/apa.csl` comes from the Citation Style Language project (CC BY-SA 3.0).

See [`CITATION.cff`](CITATION.cff). The code, the analysis and the draft of the paper were prepared with Claude Code, as stated in the paper. Study design and statistics follow Scientific Agent Skills (Kassis et al., 2026, [arXiv:2609.00065](https://doi.org/10.48550/arXiv.2609.00065)).
