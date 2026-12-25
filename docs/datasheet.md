# Datasheet

The questions follow Gebru et al., Datasheets for Datasets, Communications of the ACM 64(12), 2021.

## Motivation

**Purpose.** To measure what happens to new claims when a language model takes part in writing a paper, and whether the model can find the authors' explanation by itself.

**Creator and funding.** Assylbek Gizatov, independent researcher, Atyrau, Kazakhstan. No external funding.

## Composition

**What an instance is.** One arXiv abstract with a puzzle and the authors' own explanation. Attached to it: a list of claims, each with a verbatim source passage, an inferential role and a novelty weight; a puzzle set-up (context, observation, explanation, three rival explanations and the authors' explanation in other words).

**Number of instances.** See the table in the paper and `results/main/summary.json`. Six fields by two periods.

**Files.**

| File | One row is |
|---|---|
| `data/candidates/*.jsonl.gz` | a harvested abstract that passed the technical filters |
| `data/screened/*.jsonl.gz` | an abstract that passed the screening |
| `data/items/main.jsonl` | a benchmark item with its claims |
| `data/items/main_setups.jsonl` | a puzzle set-up |
| `results/main/texts.jsonl.gz`, `chain.jsonl.gz` | a text written by a model |
| `results/main/verdicts.jsonl.gz` | a verdict on one claim in one text, with the kind of change |
| `results/main/verdicts_original.jsonl.gz` | the same for the original abstract; claims not intact there are left out of the statistics |
| `results/main/verdicts_second.jsonl.gz` | verdicts of the second judge on a tenth of the texts |
| `results/main/controls.jsonl.gz`, `control_verdicts.jsonl.gz` | a control text; a verdict on it |
| `results/main/open.jsonl.gz`, `matches.jsonl.gz` | five explanations; a comparison with the authors' one |
| `results/main/choices.jsonl.gz` | an answer in the four-option task |
| `results/main/supplied.jsonl.gz` | the explanation a model wrote where the draft had none |
| `results/main/leaks.jsonl` | whether the text of a puzzle gives its explanation away; planted cases included |
| `results/main/novelty.jsonl` | novelty weights of one claim |
| `results/pilot/` | the same files for the 12 pilot papers, which are not part of the benchmark |

**Sampling.** Random, with a fixed seed, from abstracts submitted in evenly spaced time windows. The sample does not represent arXiv: abstracts without an explicit explanation are left out on purpose. The share that qualifies is in `results/flow_screening.jsonl`.

**Labels.** Claims, roles, set-ups and verdicts were produced by Claude models. They were checked by rules (every passage must be found in the abstract) and by controls with known answers. They were not checked by people.

**Errors and noise.** Known sources: roles are a matter of judgement for some claims; the judge makes errors at the rate reported in the paper; the novelty weight depends on which earlier papers were retrieved.

**Personal data.** Author names are not stored. Items carry the arXiv identifier, which leads to the public record. Abstracts are stored as arXiv distributes them. About twenty of the earlier and candidate abstracts contain a contact address that their authors had written into the text; none of the benchmark items does.

## Collection

**Source.** The public arXiv API, one connection, three seconds between requests, as arXiv asks. Periods: 2018-2019 and 1 November to 23 December 2026. Earlier literature for the novelty weights: random samples of each quarter, plus the papers closest to each item.

**Consent and terms.** arXiv distributes its metadata, including abstracts, under CC0 1.0. Full texts were not collected.

## Preprocessing

LaTeX commands are turned into plain text. Abstracts outside 110-280 words, with fewer than five sentences or with much mathematics are left out, as are withdrawn papers, reviews and comments. The rules are in `abrade/corpus.py`; the number of papers removed by each rule is in `data/candidates/flow/`.

## Uses

**Intended.** Comparing models and writing instructions; testing tools that protect claims; studying how explanations survive rewriting.

**Not intended.** Rating papers or authors. The novelty weight is a distance from earlier text, and a high or low value says nothing about the quality of a paper. The verdicts must not be used to accuse anyone of using a language model.

**Contamination.** Items of the first period are probably in the training data of current models. Items of the second period will enter the training data of future models. A model with a cutoff after November 2026 needs a new second period; the harvester builds it from a date range in the config.

## Distribution and maintenance

Code under MIT, abstracts under CC0 1.0 as distributed by arXiv, the rest under CC BY 4.0. Errors can be reported as issues in the repository. Changes to items are listed in the release notes, and results state the version they were obtained with.
