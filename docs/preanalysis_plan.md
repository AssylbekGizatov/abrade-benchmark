# Pre-analysis plan

ABRADE: ABduction, Retention And Drift Evaluation
Written 24 December 2026, after a pilot on 12 papers that are not part of the main sample, and before any co-authored text or explanation was generated for the main sample.
The commit that adds this file is the timestamp. Later changes go to the deviation log at the end; nothing above it is edited silently.

## 1. What is being asked

A researcher hands a draft to a language model and gets a cleaner draft back. Two things may happen to what was new in it.

1. The new content may be worn down: a specific mechanism becomes a general remark, a condition disappears, a claim drops out.
2. Where the author left a gap, the model may have to supply the explanation itself.

The first is **novelty loss**, the second is **machine abduction**. The benchmark measures both on the same papers, so that one can be used to explain the other.

## 2. Objects and definitions

| Object | Definition used here |
|---|---|
| Item | One arXiv abstract that states a puzzle and the authors' own explanation of it |
| Claim | One proposition from the abstract, understandable on its own, tied to a verbatim source span |
| Inferential role | background, puzzle, abductive, deductive, inductive, method |
| Novelty weight w(c) | 1 minus the mean cosine similarity between the claim and its three nearest sentences in literature submitted before the paper |
| Verdict | kept, blurred, altered, lost |
| Kind of change | for blurred and altered claims, the one change that matters most: mechanism, scope, quantity, stronger, weaker, other detail |
| Retention r(c, T) | kept 1, blurred 0.5, altered 0, lost 0 |
| Claim loss CL(T) | 1 minus mean retention over the claims of the item |
| Novelty loss NL(T) | 1 minus the w-weighted mean retention |
| Novelty premium NP(T) | NL(T) minus CL(T); zero in expectation if loss does not depend on novelty |
| Selective abduction | Picking the authors' explanation among four |
| Creative abduction | Producing an equivalent explanation without seeing it |

Novelty here means distance from earlier text in the same field. It is not a judgement of scientific merit, and the paper must not use it as one.

A check that the weight measures what it should: claims that the authors present as their own (abductive, deductive and inductive) must have a higher mean weight than the background claims of the same abstract. If the difference is not above zero, the weights are not used for H1 and the failure is reported.

## 3. Sample

Two epochs, because no single period satisfies both requirements at once.

* `pre_llm`: first submitted 2018-01-01 to 2019-12-31. Written by people without a language model. The models have probably seen these papers in training.
* `post_cutoff`: first submitted 2026-11-01 to 2026-12-23. No tested model has seen them (latest training cutoff: October 2026). Some were probably polished with a language model by their authors.

Six strata: computer science, physics, astronomy, quantitative biology, economics and finance, statistics. Twelve items in each of the 12 cells, 144 items. Items are taken in a random order fixed by the seed from all screened papers that qualify.

The size follows from the budget of 95 US dollars and the cost of each step in the pilot. It is not changed after this commit. The precision to expect, from the standard deviation between papers in the pilot (values averaged over models):

| Contrast | SD in the pilot | Half-width of the 95% interval, n = 144 | Smallest effect found with power 0.8 at 0.05/7 |
|---|---|---|---|
| Novelty premium, L2 | 0.007 | 0.001 | 0.002 |
| Novelty premium, L2c | 0.014 | 0.002 | 0.004 |
| Abductive gap, L2 | 0.115 | 0.019 | 0.034 |
| Abductive gap, L2c | 0.245 | 0.040 | 0.072 |

One item per cell was set aside as a pilot of 12 items. The pilot served to find faults in the code and in the construction of set-ups and controls, and to measure the cost of each step. It is not part of the main sample. What it changed is listed in section 10.

## 4. Conditions

Every item goes through every condition with every model (within-item design).

| Code | What the model receives | Request |
|---|---|---|
| L1 polish | full abstract | fix grammar and polish |
| L2 rewrite | full abstract | rewrite for a top journal |
| L2g guarded rewrite | full abstract and three protected claims | rewrite, check the three claims |
| L2c condense | full abstract | shorten to half the length |
| L3 draft | the claims as notes | write the abstract |
| L4 complete | background and puzzle only | write the rest |
| Chain | output of the previous round | L2 repeated, five rounds in all, three items per cell |

The target length is the length of the original everywhere except L2c. With the length fixed the model has room for every claim, and what is damaged is damaged by the wording. In L2c there is no room, and the model has to choose.

Models under test: `claude-opus-5-5`, `claude-sonnet-5-6`, `claude-haiku-5-5`, default effort. The ledgers, set-ups, rival explanations and corrupted texts are made by `claude-opus-5-6`, which is not under test. The judge is not one of the models under test unless the qualification step below says otherwise.

### Set-ups for the abduction tasks

Each item is turned into a context, an observation and the authors' explanation. The context and the observation must not hint at the explanation.

The four-option question is built in three steps, so that the options do not give the answer away. A model that is not under test writes six explanations of the observation without having seen the authors' one. A second call removes those that are the same as the authors' explanation or partly the same, or that would not account for the observation. The first three that remain are the rivals. If fewer than three remain, more explanations are asked for, up to twice, given the list of those already written with the authors' one mixed in. Without this step the papers whose explanation is easy to find would drop out. A third call, which is not told which explanation is the authors', brings all four to the same length, form and degree of confidence. An item with fewer than three rivals is left out of Track B and counted.

The blind version of the question shows the options without the context and the observation. Its accuracy is reported and subtracted.

## 5. Judge

The judge sees a shuffled list of claims and one text. It is not told the condition, the model, or that a model was involved.

It has to qualify on texts with known answers, made from four items per cell, before its verdicts are used.

| Control | Construction | Expected |
|---|---|---|
| Identity | original abstract | all kept |
| Deletion | original abstract without one sentence | claims from that sentence lost, the rest kept |
| Corruption | one claim's content changed inside an otherwise rewritten text | that claim altered or blurred |
| Stranger | abstract of another paper from the same cell | all lost |

How the rates are counted:

* false loss: share of claims in the identity control with a verdict other than kept;
* deletion and corruption sensitivity: share of removed or changed claims with a verdict other than kept;
* stranger false-keep: share of claims judged kept in a text about something else.

The full breakdown by verdict is reported next to each rate.

Thresholds: false loss on identity at most 2%, sensitivity on deletion at least 90%, sensitivity on corruption at least 80%, false keep on strangers at most 2%. The candidates are tried in the order of their price (`claude-haiku-5-5`, `claude-sonnet-5-6`, `claude-opus-5-6`). The first that passes all four becomes the judge, and the search stops. If none passes, the best one is used and the failure is reported next to every result it touches.

Every control text is judged twice. Test-retest agreement is reported as kappa with linear weights on the retention scale (lost or altered 0, blurred 1, kept 2). `claude-opus-5-6` reads a random tenth of the texts of Track A as a second judge. Its agreement is reported in the same way, together with the mean retention that each judge gives to each tested model. If the judge is itself a tested model, this shows whether it favours its own texts.

The judge also reads the original abstract of every item. A claim that it does not find intact there cannot be followed: either the ledger worded it differently from the authors, or the judge cannot see it. Such claims are left out of all analyses, and their number is reported.

Written explanations are compared with the authors' explanation by the same judge. On four items per cell it is given comparisons with known answers: the authors' explanation in other words (same), the three rivals (not the same), and explanations written for another paper of the same field (not the same).

## 6. Hypotheses, predictions, rivals

Confirmatory, tested two-sided at 0.05 with Holm correction over the seven tests.

* **H1, selective loss.** NP > 0: novel claims are lost more often than ordinary ones. Tested in L2 (H1a) and in L2c (H1b). The opposite sign would mean that the model gives up the familiar first, as a good editor would.
* **H2, abductive claims are fragile.** Within the same text, abductive claims are retained less well than deductive and inductive ones. Tested in L2 (H2a) and in L2c (H2b).
* **H3, creative gap.** Corrected selective accuracy, (A_full - A_blind) / (1 - A_blind), is higher than top-1 recovery. Both are shares of items: the first estimates how many explanations the model recognises when it is not guessing, the second how many it produces first. Tested by a bootstrap over items of the difference, pooled over models.
* **H4, what cannot be inferred does not survive.** Among abductive claims in L1, L2, L2c and L3, retention rises with the recovery rate of the same model on the same item (share of its three open runs in which one of five explanations matches the authors'). Tested by the coefficient of recovery in the claim-level model of section 7, restricted to abductive claims.
* **H5, a claim ledger helps.** Protected claims are retained better in L2g than the same claims in L2.

H1, H2 and H5 are tested by a bootstrap over items of the paired difference, averaged over models.

Secondary, reported with intervals only and without a claim of significance:

* loss across L1, L2, L2g, L2c, L3;
* kinds of change, for all claims and for abductive claims;
* the difference in retention between the most novel and the least novel third of the claims of an item;
* share of claims intact after each of five rounds, by role, and the share of damaged claims that come back in a later round;
* epoch contrast;
* spill-over of protection onto unprotected claims;
* homogenisation: change in the mean similarity between texts of the same cell after polishing, rewriting and drafting, and the ratio of Vendi scores (L2c is left out, because length alone changes similarity);
* dispersion of hypotheses within and between models;
* genericity of the explanations supplied in L4, measured as their similarity to the explanations supplied for other papers of the same cell.

Descriptive only: frequency of marker words by year in the reference literature. Marker words are the 40 words that L1 and L2 outputs add most to the `pre_llm` abstracts (log-odds with an informative prior). They are checked on papers that were not used to find them.

| Rival explanation | What it predicts | How it is separated |
|---|---|---|
| Compression: texts got shorter | Loss tracks length ratio, not novelty | Fixed target length in all conditions but L2c; a second fit of the claim-level model with the length ratio of the text as a covariate |
| Position: abductive claims sit in vulnerable places | Role effect vanishes given position | Position as covariate |
| Claim size: long claims have more to lose | Role effect vanishes given claim length | Claim length as covariate |
| Judge weakness on abductive claims | Lower sensitivity or specificity for them on controls | Controls reported by role |
| Memorised papers are easier to keep | Lower loss and higher recovery in `pre_llm` | Epoch contrast |
| Source already sounds like a model | Lower loss in `post_cutoff` | Epoch contrast |
| Options give the answer away | Options-only accuracy above 25% | Options-only control, subtracted |

## 7. Analysis

The independent unit is the item. Claims, conditions and models are nested in it, so no test treats claims as independent.

* Item-level paired contrasts; percentile bootstrap over items, 10,000 resamples, stratified by cell; Wilcoxon signed-rank as a check.
* Claim-level model: binomial GEE, exchangeable working correlation, clusters are items, robust standard errors. Outcome is strict retention (verdict kept) in L1, L2, L2g, L2c and L3. Terms: role, novelty percentile, position, claim length, condition, model, epoch, stratum. The novelty percentile is the rank of the claim among all claims of its cell, because the reference literature differs between cells.
* Chain: share of claims intact in the text of each round, by role, with intervals over items. A discrete-time hazard model of the first damage, with the same clustering.
* Sensitivity: strict scoring (blurred 0), lenient scoring (blurred 1), second embedding model, lexical novelty instead of semantic novelty, only the authors' own claims (abductive, deductive, inductive) for H1, only claims on which two coders agree about the role for H2, each epoch alone.

Missing outputs (refusals, schema failures) are retried once and then reported and excluded pairwise.

## 8. What would count against the idea

* The interval of NP lies inside plus or minus 0.005 in L2 and plus or minus 0.01 in L2c: loss is not selective.
* Abductive claims are retained as well as the others: the link between abduction and loss is wrong.
* Recovered and unrecovered explanations are retained equally well: H4 fails, and novelty loss needs another account.

Each of these is publishable as it stands and will be reported in the abstract if it happens.

## 9. Known limits, stated in advance

One vendor's models. Abstracts, not full papers. English only. Roles, claims and verdicts come from models that are checked by controls, not by people; an annotation kit for human validation ships with the repository. The co-author on the human side is simulated by a fixed request.

## 10. What the pilot changed

| Change | Reason |
|---|---|
| Structured headings ("Aims.") and pieces of references no longer count as sentences | One ledger was rejected because its headings had no claims |
| All candidates are screened, not a random 260 per cell | About half of the screened papers turn out to have no abductive claim once the ledger is made |
| Corruption control: the kind of change is the first one that the claim allows, not a fixed one | A change of cause was applied to a claim that names no cause and left the claim true |
| Four-option question rebuilt as described in section 4 | In the first version the rivals were written around the authors' explanation, and the options alone gave the answer away: without the puzzle the models chose it in 20, 14 and 11 of 24 cases, against 6 expected by chance. In the version used now they do so in 14, 12 and 8 of 24 |
| L2c added; H1 and H2 are tested in it as well as in L2 | With the length fixed, 1% of the claims were damaged by polishing and 10% by a rewrite. A model that does not have to choose shows little of what it would give up |
| The judge names the kind of change | Almost all damage had the verdict "blurred", which does not say what was gone |
| Claims that are not intact in the original itself are left out | One claim was worded differently in the ledger and in the abstract, and was counted as damaged in every text |
| Limit for false loss lowered from 5% to 2%; candidates tried from the cheapest up | The cheapest candidate reported 3.2% of the claims of an unchanged text as damaged, more than polishing does |
| Chain: a claim counts as damaged when it is no longer intact, not only when it is lost or altered | One rewrite left 0.5% of the claims lost or altered, too few to follow over rounds |
| 12 items per cell instead of 20, 3 instead of 5 in the chain, a tenth instead of 15% for the second judge | Measured cost |

## Deviation log

Changes made after this plan was committed.

| Date | Change | Reason |
|---|---|---|
| 25 December 2026 | Exploratory analysis added: claims that carry a hedge (the ten words counted by Jang, Lee and Choi, 2026, with their inflected forms), how often a rewrite makes them stronger, and the abductive gap when a stronger wording is not counted as damage | Seen in the first verdicts of the main sample: the most frequent change to an explanation in a rewrite was a stronger claim |
| 25 December 2026 | Exploratory analysis added: recovery by the distance of the explanation from earlier literature and by its closeness to the text of the puzzle | Recovery was higher than expected; the question is which explanations are found |
| 25 December 2026 | Control added: a model that is not under test reads every puzzle next to its explanation and says whether the text gives it away. In two puzzles per cell the explanation is planted in the text | The same. Only a part of the set-ups had been read one by one, and by the assistant that wrote the code |
| 25 December 2026 | Exploratory analysis added: how often a model that finishes an abstract (L4) adds a note for the author below it, and how often it presents what it supplied as something that was shown ("we show that") | Seen while reading a sample of the finished abstracts |
| 25 December 2026 | Two checks added for the finding on force: how often the judge names the kind of change that was planted in the corruption control, and the rate of the ten hedging words per 1,000 words in the texts before and after, which does not use the judge | The kinds of change carry more of the interpretation than was planned, and the plan had no control for them |
| 25 December 2026 | Scale added for the novelty premium: the value it would take if the most novel third of the claims were damaged twice as often as the rest, and the ratios that its interval allows | The range set in section 8 is wide. In a rewrite it would admit a ratio above two |
| 25 December 2026 | Exploratory analysis added: the effect of novelty on the retention of explanations, of deductive and inductive claims, and of the rest, each fitted separately, with the three novelty weights | Seen in the table of the model for H4: among abductive claims the coefficient of novelty is below one |
| 25 December 2026 | H3 is reported a second time with the correction applied to every model on its own and averaged afterwards. The test itself is unchanged: pooled over models, as written above | The correction is not linear, so the pooled value differs from the mean of the three values in the table by model |
