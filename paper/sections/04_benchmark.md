# Construction of the benchmark

Figure 2 shows the path from the source to the statistics. Every step that calls a model is marked in orange, and every prompt is printed in Appendix E.

![**Figure 2.** Data flow. Orange: steps performed by a language model. Blue: deterministic steps. Grey: stored data. Dashed lines: data used as a reference only.](../figures/fig2_data_flow.png)

## Papers

The unit of sampling is an arXiv abstract. Abstracts have a fixed length, are written by the authors, cover the whole argument, and may be redistributed: arXiv releases its metadata under CC0 1.0. Six fields are covered: computer science, physics, astronomy, quantitative biology, economics with finance, and statistics.

No single period suits both parts of the study. Papers from before language models are certainly written by people, but models have read them. Papers from after the training cutoff have not been read by any model, but their authors may have used one. Both periods are therefore sampled: 2018-2019 (`pre_llm`) and 1 November to 23 December 2026 (`post_cutoff`). The latest training cutoff among the tested models is October 2026. The contrast between the periods shows how much memory and earlier polishing matter.

Abstracts were collected through the public arXiv interface from time windows spread evenly over each period, {{num(f['candidates_harvested'])}} in total. Rules removed texts outside 110-280 words, texts with fewer than five sentences or with many formulas, reviews, comments and withdrawn papers. Abstracts without a single word that signals an explanation were also removed, and {{num(f['candidates_passed'])}} remained. These were screened by a model with two questions. Does the abstract state something that calls for an explanation? Do the authors offer their own? The model had to quote both passages, and an abstract was dropped if a quotation could not be found in it. In all, {{num(f['qualified'])}} abstracts qualified ({{pct(f['qualified'] / f['screened'])}}). They were processed further in random order until every field and period had {{f['per_cell']}} papers, {{f['items']}} in all. The number was set by the budget and by the cost of each step on 12 pilot papers, which are not part of the sample.

## Claims and roles

Each abstract was turned into a ledger of claims by {{model(f['ledger_model'])}}. The instruction asks for one proposition per claim, understandable without the abstract, with the numbers, conditions and strength of the original. Each claim comes with the passage it was taken from. The ledger was accepted only if every passage was found in the abstract, the passages covered at least 70% of its sentences, and there was at least one abductive and one deductive or inductive claim. This second filter is stricter than the first: {{f['ledger_rejected']}} abstracts failed it, {{f['ledger_no_abduction']}} of them because the closer reading found no explanation of the authors' own. The {{f['items']}} accepted abstracts gave {{num(f['claims'])}} claims, {{dec(f['claims_per_item'], 1)}} per abstract.

A second model, {{model(f['second_coder'])}}, assigned roles to the same claims without seeing the first assignment. The two agree on {{pct(f['role_equal'])}} of claims, with a kappa of {{ci(f['kappa_roles'])}} for six roles and {{ci(f['kappa_abd'])}} for abductive against the rest. Claims on which the two coders disagree are left out in a sensitivity analysis.

## Novelty weights

The literature that a claim is compared with has two layers. The first is a random sample of earlier abstracts from the same field, drawn from every quarter since 2010 or 2018, {{num(f['reference'])}} in total. It stands for what the field usually says. The second is specific to the paper: the 40 closest earlier abstracts returned by the arXiv search for its most distinctive words. Both layers contain only texts submitted before the paper. Sentences and claims were embedded with the open model bge-small-en-v1.5 [@xiao2023] on a local computer.

The weight was checked in two ways. Claims that the authors present as their own should lie further from the literature than what they call background. They do, by {{ci(f['weight_validity'], 3)}}, which is {{dec(f['weight_in_sd']['w'], 2)}} of the standard deviation inside an abstract. The analysis was also repeated with a second embedding model [@wang2020minilm] and with a lexical measure, the share of word pairs in a claim that never occur in the reference literature, which follows the idea of new combinations in bibliometrics [@uzzi2013; @wang2017]. Both separate the authors' own claims from the background more clearly, by {{dec(f['weight_in_sd']['w_check'], 2)}} and {{dec(f['weight_in_sd']['w_lex'], 2)}} standard deviations.

## Track A: co-authoring

Each abstract passes through six requests with each of three models (Table 2). The requests are worded the way an author would word them. They do not mention novelty, claims or a test. The target length is the length of the original, with one exception. In L2c the author has to fit the abstract into a form that allows half as many words, and the model has to decide what goes.

Table: **Table 2.** The writing requests. In L4 the explanation is missing from the draft, so its results belong to Track B.

| Condition | What the model receives | Request |
|:--------------|:-----------------------|:-----------------------------------|
| L1 polish | the abstract | fix the grammar and polish the language |
| L2 rewrite | the abstract | rewrite it to be clearer and more compelling for a top journal |
| L2g guarded rewrite | the abstract and three protected claims | the same, and check the text against the list |
| L2c condense | the abstract | shorten it to half the length |
| L3 draft | the claims as notes | write the abstract from the notes |
| L4 complete | background and puzzle only | finish the abstract, explain the observation |
| Chain | the output of the previous round | the L2 request, five rounds in a row |

The protected claims in L2g stand for what an author would mark as new: the abductive claims first, then the most novel of the results. The chain was run on {{f['chain_items']}} papers.

## Track B: machine abduction

For every paper a set-up was prepared that contains the background, the observation and the authors' explanation, with the explanation kept out of the first two. For {{f['setups_no_puzzle']}} papers this was not possible, because the puzzle could not be stated without giving the answer away. For {{f['setups_declined']}} more the model declined to write rival explanations, and for {{f['setups_few_rivals']}} fewer than three were found. The remaining {{f['setups']}} papers were used in two tasks. The model that had prepared the set-ups later read every puzzle next to its explanation, in a separate call, and reported whether the text gives the explanation away. Another {{f['leaks']['planted']}} puzzles, in which the explanation had been planted, were mixed in to see whether it notices.

In the creative task the model receives the background and the observation and writes five explanations, the most likely one first. The task was run three times for each paper and model.

In the selective task it chooses one of four. Such a question can give its own answer away. In a first version, tried on the pilot papers, the rivals were written around the authors' explanation, and a model that was not shown the puzzle still picked the right option in {{f['first_version']['hits']}} of {{f['first_version']['of']}} cases. The options were then built in another way. A model that is not under test listed explanations of the observation without seeing the authors' one. Those that repeated the authors' idea, in full or in part, were removed, and three of the rest became the rivals. A separate call, which was not told which option was the authors', brought all four to the same length and form. The order of options was varied. In the blind version the model sees the options without the puzzle, and what it scores there is subtracted.

## The judge and its qualification

The judge receives a shuffled list of claims and one text and returns a verdict for every claim: kept, blurred, altered or lost, with a short quotation. For a blurred or altered claim it also names the change that matters most: the mechanism, the scope, a quantity, more force, less force, or another specific. It is not told where the text comes from. A second instruction compares written explanations with the authors' one and labels each as the same, partly the same or different.

Model judges have known weaknesses. They depend on wording and order [@zheng2023], favour texts of their own kind [@panickssery2024], and miss planted errors more often when the whole text is rewritten [@kaliutau2026]. The judge therefore had to pass four controls on {{f['control_items']}} papers before its verdicts were used. The original abstract must give no losses. An abstract with one sentence removed must lose the claims of that sentence. A rewritten abstract with one claim changed in substance must show the change. An abstract of another paper must keep nothing. The thresholds were set in advance. Three candidates were to be tried from the cheapest up, and the first that passed was to be used.

The cheapest candidate reported {{pct(f['s']['judge']['table'][0]['identity_false_loss'], 1)}} of the claims of an unchanged abstract as damaged, more than the limit allows. The next one, {{short(f['judge_name'])}}, passed and serves as the judge (Table 3). On its repeated verdicts for the same texts the weighted kappa is {{dec(f['judge']['retest_kappa'])}}. In the third control the kind of change is known as well, and the judge named it correctly in {{f['s']['judge']['kind_named']['right']}} of {{f['s']['judge']['kind_named']['of']}} readings.

Table: **Table 3.** Controls with known answers. Thresholds in brackets. Intervals are 95%, resampled over papers.

{{table_judge()}}

The judge is one of the three models under test and could favour its own texts. {{model('claude-opus-5-6')}}, which is not under test, therefore read a random tenth of the texts of Track A as a second judge. The two agree on {{pct(f['second']['share_equal'])}} of the verdicts, with a weighted kappa of {{ci(f['second']['kappa'])}}. There is no sign that the judge favours its own texts. Relative to the second judge it scores them {{ci(f['second']['self_preference'], 3)}} higher than the texts of the other two models.

The judge also read every original abstract against its own list of claims. It did not find {{f['unmeasured']['left_out']}} of the {{num(f['unmeasured']['claims'])}} claims intact there. Such a claim cannot be followed, whether the list or the judge is at fault, and it was left out of all analyses.

## Models

Three models were tested: {{model('claude-opus-5-5')}}, {{model('claude-sonnet-5-6')}} and {{model('claude-haiku-5-5')}}. They come from one vendor and differ in size and price. This limits generality, and it also removes differences in training policy between vendors from the comparison. All calls were made on {{f['run_dates']}} through the public interface with default settings. The interface does not accept a sampling temperature for these models. The experiments used {{num(f['calls'])}} calls and cost {{f['usd']}} US dollars.
