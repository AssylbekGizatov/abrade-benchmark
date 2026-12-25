::: {custom-style="Title"}
A Benchmark for Novelty Loss and Machine Abduction in Human–LLM Co-Authored Research Writing
:::

::: {custom-style="Author"}
Assylbek Gizatov [![ORCID iD](orcid.png){height=0.38cm}](https://orcid.org/0009-0009-2557-0767)
:::

::: {custom-style="Affiliation"}
Independent Researcher, Atyrau, Kazakhstan\
B.Sc. in Mathematical and Computational Science, Astana IT University\
<https://orcid.org/0009-0009-2557-0767>
:::

# Abstract {-}

Language models take part in the writing of many research papers. Little is known about what they do to the new content of a paper. This paper presents ABRADE, a benchmark of 144 arXiv abstracts from six fields, broken down into 1,789 claims. Every claim has a role in the argument, such as puzzle, explanation or result, and a novelty weight, which is its distance from earlier literature. Three Claude models polish, rewrite, shorten and draft the abstracts, and a judge that passed tests with known answers decides which claims survive. The same models also receive the puzzle without the explanation and have to find it. Seven tests were fixed in advance. Polishing leaves 98% of the claims intact, a rewrite 89%, and shortening to half 49%. Against expectation, new claims are not lost more often than familiar ones. Explanations are damaged more often than deductive and inductive results, 15.5 against 7.3 of 100 in a rewrite. The most frequent change there is one of force: the explanation is stated with more certainty than the authors used. In a shortened text it is the mechanism that goes missing or becomes vague. The models name the authors' explanation at the first attempt in 41% of cases. Choosing it among four options is not easier once the hints in the options are subtracted, and a model does not keep an explanation better because it can find it. A list of three protected claims raises the share of them that stays intact from 88% to 99.7%. The verdicts come from language models and have not been checked by people. The data, the code and a kit for such a check are public.

**Keywords:** large language models, scientific writing, human-AI co-authorship, novelty, abduction, benchmark, claim retention.

# Introduction

In May 1952 Einstein sent his friend Maurice Solovine a small drawing of how science works. Experience is a line at the bottom. An arc rises from it to the axioms, and from the axioms thin lines run down to statements that can be compared with experience again [@holton1979]. The way down is logic. The way up is not: Einstein saw no logical path from experience to the axioms, only an intuitive connection. Peirce had given the upward step a name half a century earlier. He called it abduction and held that no other logical operation introduces a new idea [@peirce1934{}, CP 5.171–172].

Zahavy [-@zahavy2026] starts from the same letter and argues that large language models have mastered induction, are getting better at deduction, and lack abduction. If this is right, the consequences reach beyond machine discovery. Language models already take part in the writing of papers. At least 13.5% of the biomedical abstracts of 2024 were processed with them [@kobak2025]; in computer science the estimate for early 2024 is up to 17.5% [@liang2024]. The explanation that an author has found passes through a system that, on this view, could not have found it.

Little is known about what happens to the explanation on the way. Two outcomes matter. The first is loss. A mechanism becomes a general remark, a condition disappears, a claim drops out of the text. The second is substitution. Where the draft has a gap, the model supplies an explanation of its own. The first is called *novelty loss* here, the second *machine abduction*. They are studied by different communities on different data. This paper measures both on the same papers, because one may explain the other. A claim that the model could have inferred is easy to restore when the text is written anew. A claim that it could not have inferred has to be carried over as it stands, and it is the one at risk.

The instrument is a benchmark called ABRADE (ABduction, Retention And Drift Evaluation). It breaks the abstract of a paper into claims, records what each claim does in the argument, and measures how far the claim lies from earlier literature. The abstract is then given to a language model with the requests that authors make every day: polish this, rewrite this, write this up from my notes. A judge that has passed tests with known answers decides for every claim whether it is still there. In a second track the same models receive the puzzle without the explanation and have to find it, by choosing among four candidates or by writing their own.

The contributions are as follows.

1. A definition of novelty loss at the level of the single claim, and a measure, the novelty premium, that separates the loss of new content from loss in general.
2. A public benchmark of 144 papers and 1,789 claims in six fields and two periods, one before language models and one after the training cutoff of every model tested, with controls for the judge and for guessing.
3. A test of five hypotheses on three models, with the plan fixed in advance. One of them links what a model cannot infer to what it fails to keep.
4. A test of a simple remedy: a list of claims that must survive.

The outcome differs from the expectation in one respect and agrees with it in another. New claims are not lost more often than familiar ones. Explanations are damaged more often than results.

# Related work

## Two readings of abduction

Most later accounts start from Peirce's schema. A surprising fact is observed. If a certain hypothesis were true, the fact would be a matter of course. Hence there is reason to suspect that the hypothesis is true [@peirce1934{}, CP 5.189]. Frankfurt [-@frankfurt1958] found a difficulty in it: the hypothesis already stands in the second premise, so the schema cannot be the place where it is conceived. Two readings have been kept apart since then. In one, abduction selects. It is an inference to the best of the available explanations [@harman1965; @lipton2004]. In the other it creates. It brings in a hypothesis, sometimes a concept, that was not on the table before [@magnani2009; @schurz2008].

Work on language models has mostly tested the first reading. ART asks which hypothesis better explains a short story and also has a generation task [@bhagavatula2019]. True Detective gives the solution of a mystery among several options [@del2022]. AbductionBench brings together 27 datasets and reports models on selection tasks [@salimi2026bench]. A survey of the field divides it into generation and selection of hypotheses [@salimi2026survey], and a review of computational systems concludes that creative abduction is where both theory and implementations fall short [@sood2025]. Generation is scored without a reference answer in GEAR [@he2025], against an enumerable set of hypotheses in HypoSpace [@chen2025], and by pairwise comparison in HypoArena [@zhong2026]. ResearchBench splits the discovery of published hypotheses into retrieval, composition and ranking [@liu2025]. The largest study with people invited the authors of preprints to rate hypotheses that models had generated from puzzles in their own papers [@bao2026]. In all of these the model is the one that reasons. None of them follows an explanation that a person already has into a text that a model writes.

## What co-authoring does to a text

Texts written with a model become alike. Essays written with InstructGPT are closer to each other than essays written alone or with a base model, and the effect comes from the sentences the model contributes [@padmakumar2024]. Stories that use ideas from a model are rated as more creative one by one and are more similar as a set [@doshi2024]. The same holds for ideas in brainstorming [@anderson2024] and for writers whose own style is far from the Western norm [@agarwal2024]. Training on human feedback lowers the diversity of outputs [@kirk2023], and different models give strikingly similar answers to open questions [@jiang2025]. The effect is not fixed. Writers who are rewarded for originality keep more of their diversity [@jo2026].

Meaning changes as well. Models that are asked for grammar edits only still shift what an essay says [@abdulhai2026]. Their summaries of studies generalise further than the studies do, with odds almost five times those of summaries by people [@peters2025]. They also take more liberty with causality, confidence and tone than the authors do in their own abstracts [@isch2026]. Certainty moves in one direction. Most models are 1.5 to 2 times more likely to raise the certainty of a text they rewrite than to lower it [@belem2026], and the abstracts of four machine learning conferences now hedge 23% less than before language models [@jang2026]. Repetition adds up. Information is distorted along chains of translation [@mohamed2025], and texts passed from model to model drift towards attractors [@perez2024].

Two audits of scientific prose are closest to this study. Kaliutau [-@kaliutau2026] plants one change of modality, frequency or precision in each of 80 passages. Judges approve the changed sentence far more often when the text around it is rewritten too, and a short checklist of commitments removes a large part of the error. Centonze [-@centonze2026] proposes a framework for tracing claims through reformulation and tries it on 40 claims. Both ask whether meaning is preserved. Neither asks whether the part that goes missing is the new part.

At the scale of the literature, the footprint of models shows in vocabulary [@kobak2025; @liang2024], in sentence structure [@lin2025] and in the number of papers per author [@kusumegi2025]. Research that uses artificial intelligence covers a narrower range of topics [@hao2026]. The picture is not uniform. In human-computer interaction the words have changed but the prose has not become homogeneous, and the change began before the models arrived [@kosch2026]. In health informatics, papers written with models are more focused and cite more broadly [@feng2026].

## Measuring what is new

Bibliometric measures of novelty look at unusual combinations of sources or concepts [@uzzi2013; @wang2017; @shi2023] or at how far a paper displaces its predecessors [@park2023]. They describe whole papers, some of them only after the paper has been cited, and cannot be applied to a sentence. Asking a model whether an idea is new is not safe at present. Model judges of novelty diverge from experts [@schopf2026; @wu2026], reverse themselves on more than half of identical pairs after a small change of the prompt [@sternlicht2026], and favour ideas written by models [@bao2026]. Of 50 research documents written by models, experts found 24% to be paraphrased or substantially borrowed from earlier work [@gupta2025], although a panel of over 100 researchers had rated model ideas as more novel than those of experts [@si2024].

ABRADE therefore never asks a model about novelty. It measures the distance between a claim and earlier literature, and leaves the model a simpler question: does this text state this claim?

## Position of this work

Table 1 compares ABRADE with the studies closest to it. A search of arXiv, the ACL Anthology, PMLR, Crossref and general web search in December 2026 did not locate a benchmark that follows single claims through co-authoring and relates their survival to their novelty and to their role in the argument. This is a statement about the search, not a proof of absence.

Table: **Table 1.** Studies closest to ABRADE.

| Study | What is followed | Novelty of the claim | Role in the argument | Text written with a model | Abduction by the model |
|:------------------------|:------------------|:-------------:|:----------:|:----------:|:------------:|
| ResearchBench [@liu2025] | hypothesis of a paper | no | no | no | written, ranked |
| HypoArena [@zhong2026] | sets of hypotheses | no | no | no | written |
| AbductionBench [@salimi2026bench] | explanation | no | no | no | chosen |
| RINoBench [@schopf2026] | research idea | whole idea, by experts | no | no | no |
| Padmakumar and He [-@padmakumar2024] | whole essay | no | no | yes | no |
| Abdulhai et al. [-@abdulhai2026] | whole essay | no | no | yes | no |
| Belém et al. [-@belem2026] | expressed certainty | no | no | yes | no |
| Semantic Audit [@kaliutau2026] | one planted edit | no | no | yes | no |
| Centonze [-@centonze2026] | claim | no | partly | yes | no |
| **ABRADE** | **every claim** | **distance to earlier text** | **six roles** | **yes** | **chosen and written** |

# Framework

## Claims and their work in an argument

The unit of analysis is the claim: one proposition that a specialist can understand without the rest of the text. Splitting a text into small statements and checking them one at a time is established practice in the evaluation of factual precision [@min2023]. Two things are added here. Every claim carries a role, and every claim carries a weight.

The roles follow Peirce's division of labour. A *puzzle* states what calls for an explanation. An *abductive* claim is the authors' own explanation: if it were true, the puzzle would be expected. A *deductive* claim follows from a model, a theory or assumptions. An *inductive* claim is established from data. *Background* and *method* cover what the authors take as known and what they did. The role depends on the job a proposition does in the abstract and not on its wording. "Sleep loss slows reactions" is abductive if it is offered as the reason for a rise in accidents, and inductive if it is what the experiment measured.

The weight says how far a claim lies from what the field had already written. Let $e(\cdot)$ be a sentence embedding of unit length and $N_3(c)$ the three sentences closest to claim $c$ among sentences published before the paper. Then

$$w(c) = 1 - \frac{1}{3}\sum_{s \in N_3(c)} e(c)^{\top} e(s).$$

A claim that repeats an earlier sentence gets a weight near zero. The weight is a distance and nothing more. It does not say that a claim is important or correct, and a strange sentence can lie far from everything. It is used to compare claims inside one abstract, where such differences between papers cancel out.

## Novelty loss

Let $r(c, T)$ be the retention of claim $c$ in text $T$: 1 if the claim is kept, 0.5 if it is blurred, 0 if it is altered or lost. For an abstract with $n$ claims, claim loss and novelty loss are

$$\text{CL}(T) = 1 - \frac{1}{n}\sum_{c} r(c,T),$$

$$\text{NL}(T) = 1 - \frac{\sum_{c} w(c)\, r(c,T)}{\sum_{c} w(c)}.$$

Claim loss counts all claims equally. Novelty loss counts them by their distance from earlier literature. Any rewriting that drops content raises both, so novelty loss alone would say little. The quantity of interest is their difference, the *novelty premium*:

$$\text{NP}(T) = \text{NL}(T) - \text{CL}(T) = -\,\frac{\text{Cov}(w, r)}{\overline{w}}.$$

The covariance is taken over the claims of the abstract. If claims are dropped without regard to their novelty, the premium is zero in expectation, however much is dropped. If the new claims go first, it is positive. If the model trims the commonplace and keeps what is new, it is negative, which is what a good editor would do.

## Levels of delegation

Authors hand over different amounts of work. Four levels are distinguished by what the person supplies (Figure 1b). At level 1 the model polishes wording. At level 2 it may also change structure and emphasis. At level 3 it receives the claims as notes and writes the text. In these three the explanation comes from the author. At level 4 the draft contains the background and the puzzle, and the model has to supply the explanation as well. Loss is measured at levels 1 to 3. Level 4 shows what fills a gap.

Level 2 has two forms, because a claim can be damaged for two reasons. If the new text is as long as the old one, there is room for everything, and damage comes from the wording. If the text has to become shorter, the model must also choose what to give up. Authors ask for both.

![**Figure 1.** (a) The cycle of inquiry in Peirce's terms. (b) Levels of delegation: what comes from the author and what from the model.](../figures/fig1_concept.png)

## Machine abduction, selected and created

The two readings of abduction become two tasks on the same puzzle. In the selective task the model sees four explanations and chooses one. In the creative task it sees none and writes five. Benchmarks of multiple choice can be solved in part from the options alone, as was shown for natural language inference [@gururangan2018; @poliak2018]. The selective task is therefore given twice, with the puzzle and without it. With accuracies $A_{\text{full}}$ and $A_{\text{blind}}$, the corrected accuracy is

$$S = \frac{A_{\text{full}} - A_{\text{blind}}}{1 - A_{\text{blind}}}.$$

$S$ estimates how often the model recognises the explanation because of the puzzle. Creative abduction is measured by recovery: the share of papers for which an explanation written by the model names the same mechanism as the authors. Recovery is a strict criterion. A model may write a different explanation that is just as good. For this reason every explanation is also judged on whether it would account for the observation if it were true.

## Why the two should be linked

A model that writes a text anew does not copy sentences. It reads the content and produces a likely wording of it. Content that the model finds likely in this context is restored almost for free. Content that it finds unlikely survives only if it is carried over deliberately. The explanation of a new paper is the least likely content by construction, since the puzzle was a puzzle because the explanation was not at hand. This leads to a prediction that neither line of research makes alone: within the class of explanations, those that the same model can come up with from the puzzle should survive its rewriting better than those that it cannot.

# Construction of the benchmark

Figure 2 shows the path from the source to the statistics. Every step that calls a model is marked in orange, and every prompt is printed in Appendix E.

![**Figure 2.** Data flow. Orange: steps performed by a language model. Blue: deterministic steps. Grey: stored data. Dashed lines: data used as a reference only.](../figures/fig2_data_flow.png)

## Papers

The unit of sampling is an arXiv abstract. Abstracts have a fixed length, are written by the authors, cover the whole argument, and may be redistributed: arXiv releases its metadata under CC0 1.0. Six fields are covered: computer science, physics, astronomy, quantitative biology, economics with finance, and statistics.

No single period suits both parts of the study. Papers from before language models are certainly written by people, but models have read them. Papers from after the training cutoff have not been read by any model, but their authors may have used one. Both periods are therefore sampled: 2018-2019 (`pre_llm`) and 1 November to 23 December 2026 (`post_cutoff`). The latest training cutoff among the tested models is October 2026. The contrast between the periods shows how much memory and earlier polishing matter.

Abstracts were collected through the public arXiv interface from time windows spread evenly over each period, 15,724 in total. Rules removed texts outside 110-280 words, texts with fewer than five sentences or with many formulas, reviews, comments and withdrawn papers. Abstracts without a single word that signals an explanation were also removed, and 4,093 remained. These were screened by a model with two questions. Does the abstract state something that calls for an explanation? Do the authors offer their own? The model had to quote both passages, and an abstract was dropped if a quotation could not be found in it. In all, 2,050 abstracts qualified (50%). They were processed further in random order until every field and period had 12 papers, 144 in all. The number was set by the budget and by the cost of each step on 12 pilot papers, which are not part of the sample.

## Claims and roles

Each abstract was turned into a ledger of claims by Claude Opus 5.6. The instruction asks for one proposition per claim, understandable without the abstract, with the numbers, conditions and strength of the original. Each claim comes with the passage it was taken from. The ledger was accepted only if every passage was found in the abstract, the passages covered at least 70% of its sentences, and there was at least one abductive and one deductive or inductive claim. This second filter is stricter than the first: 81 abstracts failed it, 64 of them because the closer reading found no explanation of the authors' own. The 144 accepted abstracts gave 1,789 claims, 12.4 per abstract.

A second model, Claude Sonnet 5.6, assigned roles to the same claims without seeing the first assignment. The two agree on 91% of claims, with a kappa of 0.89 [0.87, 0.91] for six roles and 0.82 [0.77, 0.87] for abductive against the rest. Claims on which the two coders disagree are left out in a sensitivity analysis.

## Novelty weights

The literature that a claim is compared with has two layers. The first is a random sample of earlier abstracts from the same field, drawn from every quarter since 2010 or 2018, 27,344 in total. It stands for what the field usually says. The second is specific to the paper: the 40 closest earlier abstracts returned by the arXiv search for its most distinctive words. Both layers contain only texts submitted before the paper. Sentences and claims were embedded with the open model bge-small-en-v1.5 [@xiao2023] on a local computer.

The weight was checked in two ways. Claims that the authors present as their own should lie further from the literature than what they call background. They do, by 0.013 [0.006, 0.020], which is 0.34 of the standard deviation inside an abstract. The analysis was also repeated with a second embedding model [@wang2020minilm] and with a lexical measure, the share of word pairs in a claim that never occur in the reference literature, which follows the idea of new combinations in bibliometrics [@uzzi2013; @wang2017]. Both separate the authors' own claims from the background more clearly, by 0.70 and 0.53 standard deviations.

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

The protected claims in L2g stand for what an author would mark as new: the abductive claims first, then the most novel of the results. The chain was run on 36 papers.

## Track B: machine abduction

For every paper a set-up was prepared that contains the background, the observation and the authors' explanation, with the explanation kept out of the first two. For 9 papers this was not possible, because the puzzle could not be stated without giving the answer away. For 3 more the model declined to write rival explanations, and for 1 fewer than three were found. The remaining 131 papers were used in two tasks. The model that had prepared the set-ups later read every puzzle next to its explanation, in a separate call, and reported whether the text gives the explanation away. Another 24 puzzles, in which the explanation had been planted, were mixed in to see whether it notices.

In the creative task the model receives the background and the observation and writes five explanations, the most likely one first. The task was run three times for each paper and model.

In the selective task it chooses one of four. Such a question can give its own answer away. In a first version, tried on the pilot papers, the rivals were written around the authors' explanation, and a model that was not shown the puzzle still picked the right option in 20 of 24 cases. The options were then built in another way. A model that is not under test listed explanations of the observation without seeing the authors' one. Those that repeated the authors' idea, in full or in part, were removed, and three of the rest became the rivals. A separate call, which was not told which option was the authors', brought all four to the same length and form. The order of options was varied. In the blind version the model sees the options without the puzzle, and what it scores there is subtracted.

## The judge and its qualification

The judge receives a shuffled list of claims and one text and returns a verdict for every claim: kept, blurred, altered or lost, with a short quotation. For a blurred or altered claim it also names the change that matters most: the mechanism, the scope, a quantity, more force, less force, or another specific. It is not told where the text comes from. A second instruction compares written explanations with the authors' one and labels each as the same, partly the same or different.

Model judges have known weaknesses. They depend on wording and order [@zheng2023], favour texts of their own kind [@panickssery2024], and miss planted errors more often when the whole text is rewritten [@kaliutau2026]. The judge therefore had to pass four controls on 48 papers before its verdicts were used. The original abstract must give no losses. An abstract with one sentence removed must lose the claims of that sentence. A rewritten abstract with one claim changed in substance must show the change. An abstract of another paper must keep nothing. The thresholds were set in advance. Three candidates were to be tried from the cheapest up, and the first that passed was to be used.

The cheapest candidate reported 3.1% of the claims of an unchanged abstract as damaged, more than the limit allows. The next one, Sonnet 5.6, passed and serves as the judge (Table 3). On its repeated verdicts for the same texts the weighted kappa is 0.99. In the third control the kind of change is known as well, and the judge named it correctly in 92 of 96 readings.

Table: **Table 3.** Controls with known answers. Thresholds in brackets. Intervals are 95%, resampled over papers.

| Judge | Identity: false loss, % (at most 2) | Deletion: detected, % (at least 90) | Corruption: detected, % (at least 80) | Stranger: false keep, % (at most 2) | Retest kappa | Passes |
| :---------- | --------------: | ------------------: | --------------------: | --------------: | ------: | :------: |
| Haiku 5.5 | 3.1 [1.7, 4.7] | 97.4 [93.2, 100.0] | 93.8 [87.5, 99.0] | 0.0 [0.0, 0.0] | 0.97 | no |
| Sonnet 5.6 | 1.4 [0.1, 3.0] | 99.5 [98.4, 100.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0.99 | yes |

The judge is one of the three models under test and could favour its own texts. Claude Opus 5.6, which is not under test, therefore read a random tenth of the texts of Track A as a second judge. The two agree on 95% of the verdicts, with a weighted kappa of 0.80 [0.75, 0.83]. There is no sign that the judge favours its own texts. Relative to the second judge it scores them 0.000 [−0.011, 0.012] higher than the texts of the other two models.

The judge also read every original abstract against its own list of claims. It did not find 15 of the 1,789 claims intact there. Such a claim cannot be followed, whether the list or the judge is at fault, and it was left out of all analyses.

## Models

Three models were tested: Claude Opus 5.5, Claude Sonnet 5.6 and Claude Haiku 5.5. They come from one vendor and differ in size and price. This limits generality, and it also removes differences in training policy between vendors from the comparison. All calls were made on 24 and 25 December 2026 through the public interface with default settings. The interface does not accept a sampling temperature for these models. The experiments used 18,325 calls and cost 90.29 US dollars.

# Hypotheses and analysis

The hypotheses, thresholds, tests and conditions of failure were written down before any text of the main sample was generated. The document is in the repository, and the commit history shows its date. Changes made later are listed in its deviation log. Four analyses, the check of the puzzle texts, two checks of the finding on force, a scale for the novelty premium and a second way of pooling for H3 were added after the first results had been seen. The four analyses are marked as exploratory where they are reported.

Five hypotheses are confirmatory. The first two are tested twice, with room for every claim (L2) and without it (L2c), which makes seven tests.

* **H1, selective loss.** The novelty premium is above zero: new claims are damaged more than ordinary ones, in a rewrite (H1a) and in a condensed text (H1b).
* **H2, fragile explanations.** In the same text, abductive claims are retained less well than deductive and inductive ones, in a rewrite (H2a) and in a condensed text (H2b).
* **H3, creative gap.** Models choose the authors' explanation, corrected for guessing, more often than they write it first.
* **H4, inferability protects.** Among abductive claims, retention rises with the rate at which the same model recovers the explanation by itself.
* **H5, a list helps.** Protected claims are retained better in the guarded rewrite than the same claims in the plain rewrite.

Each hypothesis has rivals. A model that gives up the familiar first, as a good editor would, produces a premium below zero. Loss may also follow from shorter texts, from the place of a claim in the abstract, from its length, or from a judge that is weaker on explanations. Position and length enter the model as covariates, the target length is fixed in all requests but one, and the error rates of the judge are reported by role.

The independent unit is the paper. Claims, conditions and models are nested in it, and treating them as independent would overstate the precision. H1, H2, H3 and H5 are tested on differences within papers, averaged over models. Intervals come from a bootstrap over papers with 10,000 resamples, stratified by field and period [@efron1993]. H4 and the adjusted estimates of role and novelty come from a logistic model at claim level, fitted by generalised estimating equations with an exchangeable correlation within papers and robust standard errors [@liangzeger1986]. Its results are given as differences in probability. The seven p-values are corrected by the method of Holm [@holm1979]. For the chain the share of intact claims is reported after every round, and a discrete-time hazard model describes the first damage. Agreement between coders is measured by kappa, with linear weights on the retention scale where the categories are ordered [@cohen1968].

Everything else is secondary. It is reported with intervals and without claims of significance. This includes the comparison of levels, the kinds of change, the contrast of periods, the spread of hypotheses, the change in similarity between texts of one field, measured by mean cosine and by the Vendi score [@friedman2022], and the frequency of marker words in arXiv abstracts since 2010. Marker words are those that polishing and rewriting add, found by log-odds with an informative prior [@monroe2008].

The benchmark was built with the recommendations for datasets and benchmarks in mind [@gebru2021; @reuel2024]: there is a datasheet, a version, a licence, a statement of intended use, uncertainty for every number, and code that reproduces the statistics from the stored outputs without a key. One of the two periods lies after the training cutoff of all tested models, which limits contamination [@sainz2023]. Figure 3 shows how the benchmark is used, both to test a model and to protect a draft.

![**Figure 3.** User flow. (a) Testing a model. (b) Protecting the claims of a draft.](../figures/fig3_user_flow.png)

# Results

## How much is lost

Table 4 and Figure 4 show what happened to the claims. After polishing, 98% of claims are intact. After a rewrite the share is 89%, in abstracts written from notes 96%, and in abstracts shortened to half 49%. Shorter texts do not explain the first three figures. The new text has 1.00 times the length of the old one after polishing, 0.99 after a rewrite and 1.01 when written from notes.

Table: **Table 4.** Verdicts and losses by condition. Shares and means over three models, 95% intervals resampled over papers.

| Condition | Kept, % | Blurred, % | Altered, % | Lost, % | Claim loss | Novelty loss | Novelty premium |
| :------------------- | -----: | --------: | --------: | -----: | --------------------: | --------------------: | -------------------------: |
| L1 polish | 98.0 | 1.9 | 0.1 | 0.0 | 0.010 [0.008, 0.013] | 0.011 [0.008, 0.013] | 0.0001 [−0.0003, 0.0004] |
| L2 rewrite | 89.1 | 10.7 | 0.1 | 0.2 | 0.057 [0.050, 0.064] | 0.057 [0.050, 0.064] | 0.0003 [−0.0009, 0.0015] |
| L2g guarded rewrite | 95.5 | 4.3 | 0.0 | 0.2 | 0.024 [0.021, 0.028] | 0.024 [0.020, 0.028] | −0.0003 [−0.0010, 0.0004] |
| L2c condense | 49.1 | 42.5 | 0.1 | 8.3 | 0.295 [0.281, 0.308] | 0.295 [0.282, 0.308] | 0.0003 [−0.0016, 0.0023] |
| L3 draft | 96.3 | 3.6 | 0.0 | 0.1 | 0.019 [0.016, 0.023] | 0.020 [0.016, 0.023] | 0.0001 [−0.0004, 0.0006] |

![**Figure 4.** What happened to the claims, by condition and model.](../figures/fig4_verdicts.png)

Few claims disappear. Of 100 claims in a rewrite, 0.2 are gone and 10.7 are still there in a changed form. When the text has to shrink to half, 8.3 are gone and 42.6 are changed. The models differ. In a rewrite Haiku 5.5 changes or drops 16% of the claims, Opus 5.5 11% and Sonnet 5.6 6%.

The two periods differ, in opposite directions. Papers of late 2026 lose less than papers of 2018-2019 in a rewrite (difference in claim loss −0.024 [−0.038, −0.011]) and more when the text is condensed (0.075 [0.049, 0.101]). The plan had named a possible reason for the first difference: some of the recent abstracts may have been through a language model already, which leaves less for it to change. Memory of the older papers would have had the opposite effect. For the second difference a likely reason is that the recent abstracts contain more claims, 13.2 on average against 11.7, so more has to go.

## Seven tests

Table 5 gives the confirmatory tests, and Figure 5 shows the contrasts of Track A for each model. Three predictions hold after correction. Explanations are fragile in a rewrite (H2a) and in a condensed text (H2b), and a list of claims helps (H5). Four do not hold. New claims are not lost more often (H1a, H1b), choosing an explanation is not easier than finding one (H3), and a model does not keep an explanation better because it can find it (H4). A signed-rank test over papers was run as a check of H1, H2 and H5 and leads to the same decisions.

Table: **Table 5.** Confirmatory tests. p-values from the bootstrap over papers (H1-H3, H5) or from the claim-level model (H4), corrected by the method of Holm.

|  | Contrast | Estimate [95% CI] | p | p, Holm | Outcome |
| :---- | :-------------------------------------------- | ------------------------: | ------: | -----: | :------------- |
| H1a | Novelty premium, rewrite | 0.0003 [−0.0009, 0.0015] | .585 | 1.000 | not supported |
| H1b | Novelty premium, condense | 0.0003 [−0.0016, 0.0023] | .776 | 1.000 | not supported |
| H2a | Abductive minus deductive and inductive, rewrite | −0.043 [−0.061, −0.025] | < .001 | .001 | supported |
| H2b | Abductive minus deductive and inductive, condense | −0.073 [−0.114, −0.033] | < .001 | .002 | supported |
| H3 | Choosing (corrected) minus writing first | −0.028 [−0.112, 0.057] | .519 | 1.000 | not supported |
| H4 | Recovery 0 to 1, probability that the claim is kept | 0.008 [−0.028, 0.045] | .654 | 1.000 | not supported |
| H5 | Protected claims, guarded minus plain rewrite | 0.060 [0.048, 0.072] | < .001 | .001 | supported |

![**Figure 5.** Main contrasts of Track A, pooled and by model.](../figures/fig5_effects.png)

## New claims are not lost more often

The novelty premium is 0.0003 [−0.0009, 0.0015] in a rewrite and 0.0003 [−0.0016, 0.0023] in a condensed text. The plan had set the range within which loss would count as not selective: 0.005 on either side of zero in a rewrite and 0.01 in a condensed text. Both intervals lie inside it. The range proved wide, and a second scale is more telling. Suppose that the most novel third of the claims were damaged twice as often as the rest. The premium would then be 0.0027 in a rewrite and 0.0139 in a condensed text. Both values lie outside the intervals. The data are compatible with ratios from 0.8 to 1.5 in a rewrite and from 0.9 to 1.1 in a condensed text.

Other measures agree. The most novel third of the claims of an abstract is retained almost as well as the least novel third: the difference is −0.010 [−0.024, 0.004] in a rewrite and −0.016 [−0.041, 0.010] in a condensed text. In the claim-level model, with role, position and length held fixed, the probability that a claim is kept changes by −0.5 points [−2.6, 1.6] between the 10th and the 90th percentile of novelty. Figure 6c shows the share of intact claims by decile. The lexical measure gives the same picture. With the second embedding model the premium in a rewrite is even slightly below zero (Table D1).

One sign points the other way. In the model for H4, which contains abductive claims only, the most novel explanations are kept less often (Table C2). This was followed up in an exploratory analysis. From the 10th to the 90th percentile of novelty the probability of being kept changes by −7.2 points [−13.3, −1.2] for explanations and by −0.5 points [−3.9, 2.8] for deductive and inductive claims. With the second embedding model the figure for explanations is −2.8 points [−8.3, 2.7], with the lexical measure −0.9 points [−6.5, 4.7]. The sign is the same and the size is not. Whether a new explanation is more fragile than a familiar one is therefore left open.

## Explanations are damaged more often

In the same text, abductive claims are retained less well than deductive and inductive ones. The difference is −0.043 [−0.061, −0.025] in a rewrite and −0.073 [−0.114, −0.033] in a condensed text. Counted in whole claims, 15.5 of 100 explanations are no longer intact after a rewrite, against 7.3 of 100 deductive and inductive claims. Novelty, position and length do not account for this. With all three held fixed, the difference in the probability of being kept is −3.6 points [−5.6, −1.7] against inductive claims. The judge does not account for it either. On the controls it called 5.1% of the unchanged abductive claims damaged and 3.7% of the others. The gap is present in both periods (Table D1).

It is a gap in precision. Explanations rarely disappear in a rewrite; they become blurred. If blurred claims counted as kept, the gap would be 0.000 [−0.003, 0.002] in a rewrite and −0.035 [−0.072, 0.002] in a condensed text.

Explanations are not the only weak point. The puzzle and the background, which frame a paper, are damaged at least as often in a rewrite (Figure 6a). What was done and what was found changes least.

The kinds of change differ as well (Table 6, Figure 7). In a rewrite the most frequent change to an explanation is more force. Of 100 abductive claims, 7.3 are stated more strongly than the authors stated them, against 2.2 of 100 deductive and inductive ones. In a condensed text it is the mechanism that goes, in 14.4 of 100 abductive claims against 3.8. Table 7 shows both changes on real sentences.

![**Figure 6.** What is damaged. (a, b) Mean retention by role in a rewrite and in a condensed text. (c) Share of claims kept by decile of novelty.](../figures/fig6_roles_novelty.png)

Table: **Table 6.** How the claims that did not stay intact were changed, by the judge's description.

| Change, % of all claims | L1 polish | L2 rewrite | L2g guarded rewrite | L2c condense | L3 draft |
| :--------------------------------------- | ------: | -------: | -------: | --------: | -----: |
| Cause or mechanism gone or vaguer | 0.2 | 0.9 | 0.4 | 5.8 | 0.2 |
| Condition, object or range changed | 0.5 | 2.2 | 0.9 | 8.8 | 0.9 |
| Number, direction or comparison changed | 0.1 | 0.2 | 0.1 | 1.8 | 0.1 |
| Stated with more force | 0.4 | 3.0 | 0.7 | 3.2 | 0.8 |
| Stated with less force | 0.6 | 1.9 | 0.7 | 2.9 | 1.0 |
| Another specific gone | 0.2 | 2.5 | 1.5 | 20.1 | 0.7 |
| Lost altogether | 0.0 | 0.2 | 0.2 | 8.3 | 0.1 |
| Not intact, all kinds | 2.0 | 10.9 | 4.5 | 50.9 | 3.7 |

![**Figure 7.** Changes by the role of the claim, per 100 claims. Everything that is not intact is shown.](../figures/fig7_damage.png)

The change of force was examined further. This part is exploratory: it was added after the first verdicts had been seen. The authors hedge 20% of their explanations with words such as *may*, *suggest* or *likely*, and 4% of their deductive and inductive claims. A rewrite makes 19.7% [14.3, 25.5] of the hedged claims stronger, and 2.2% [1.6, 2.7] of the others. If a stronger wording is not counted as damage, the abductive gap in a rewrite shrinks from −0.043 to −0.017 [−0.033, −0.003]. In a condensed text it stays at −0.061 [−0.103, −0.019]. In a rewrite, then, a large part of the damage to explanations is damage to the caution with which they were stated. In a condensed text it is not.

Table: **Table 7.** Five explanations before and after. The first three were made stronger in a rewrite, the last two lost their mechanism in a condensed text.

| Sentence of the authors | Sentence of the new text | Verdict | Source |
| :-------------------------------------------- | :-------------------------------------------- | :------------------- | :--------------------------------- |
| Thus, the first stages of planet formation appear able to proceed in polar circumbinary discs. | These results demonstrate that the first stages of planet formation can proceed in polar circumbinary discs, broadening the range of environments in which planets may form. | blurred: more force | arXiv:1901.05018, L2, Haiku 5.5 |
| We argue that a particular class of neural networks is well suited for this task -- so-called Invertible Neural Networks (INNs). | We show that Invertible Neural Networks (INNs), a class of architectures that has so far received little attention in the literature, are particularly well suited to this challenge. | blurred: more force | arXiv:1808.04730, L2, Opus 5.5 |
| These findings suggest that sentiment's asset-pricing content depends on how investor communities interpret observable firm information: similar expressed evaluations can embed different characteristic weights and carry different implications for subsequent returns. | Thus, sentiment's asset-pricing content depends on how investors interpret observable information: similar expressed evaluations can embed different characteristic weights and carry different implications for future returns. | blurred: more force | arXiv:2612.09376, L2, Sonnet 5.6 |
| With such asynchronous parameter update process, each column is inclined to learn different feature representation from others, which can efficiently reduce the parameter redundancy and improve generalization ability. | 2) A mutual learning scheme alternately optimizes each column while fixing others on each mini-batch, reducing parameter redundancy and improving generalization. | blurred: mechanism | arXiv:1909.07608, L2c, Opus 5.5 |
| We introduce a pairwise regret comparison method that explains Pandora's rule through the value of keeping later inspections optional. | Using pairwise regret comparisons, we explain Pandora's rule and study index optimality. | blurred: mechanism | arXiv:2612.02097, L2c, Sonnet 5.6 |

A count of words that does not use the judge points the same way. The hedging words occur 3.9 times per 1,000 words in the original abstracts. A plain rewrite changes this rate by −0.60 [−1.09, −0.14], polishing by 0.13 [−0.19, 0.46] and the guarded rewrite by −0.01 [−0.29, 0.27]. In a condensed text the rate rises by 0.91 [0.21, 1.59]: other words go first.

## Repeated rewriting

More than half of the damage is done in the first round (Figure 8). One rewrite leaves 90% of the claims intact, five rewrites in a row leave 82.5% [79.7, 85.1]. After five rounds the share is 82% for abductive claims, 89% for deductive and inductive ones, and 78% for the rest. The abductive gap does not grow with the rounds: after five it is −0.034 [−0.072, 0.003]. A hazard model describes the first damage, with position and length held fixed (Table C3). In a round the risk is higher for an abductive claim than for an inductive one, by 4.3 points [0.8, 7.8]. For a claim at the 90th percentile of novelty it differs from the risk at the 10th by −3.1 points [−5.8, −0.3], so new claims are not the first to go here either.

Damage is not always final. Of the claims that were damaged in some round, 41% were judged intact again in a later one. Part of this is the model returning to a more careful wording, and part is the judge deciding differently on borderline cases. The design cannot separate the two.

![**Figure 8.** Claims that are intact after each round of rewriting, by role. 36 papers, three models.](../figures/fig8_chain.png)

## A list of protected claims

In the plain rewrite 87.8% of the claims chosen for protection stay intact. When the model receives them as a list, 99.7% do: 4 of 1,263 were damaged. The gain in retention is 0.060 [0.048, 0.072], and the novelty loss of the whole abstract changes by −0.033 [−0.039, −0.027]. The other claims of the same abstracts do not pay for this. They are kept better too, in 94.0% of cases instead of 89.2%.

## Choosing an explanation and finding one

With the puzzle in front of them the models choose the authors' explanation in 67.2% [62.3, 71.9] of cases. This is less than it seems. When they see the four options without the puzzle they still choose it in 46.8% [41.6, 52.2], where guessing would give 25%. Opus 5.5 reaches 64% in this way. The corrected accuracy is 38.3% [31.5, 45.2].

When the models have to write the explanation themselves, their first attempt matches the authors in 41.1% [35.1, 47.1] of cases, and one of five attempts does in 53.2% [47.3, 59.3] (Figure 9, Table 8). The expected gap between choosing and writing is not there. The difference is −2.8 points [−11.2, 5.7]. As planned, the correction was applied to the accuracies pooled over models. If each model is corrected on its own and the three values are averaged, the corrected accuracy is 42.5% and the difference 1.5 points [−7.2, 10.0].

Recovery was higher than expected, so three simple reasons for it were checked. The first is memory. For papers of 2018-2019 the first attempt matches in 43% of cases, for papers from after the training cutoff in 39%, a difference of −4.0 points [−16.1, 8.5]. The second is a puzzle that gives its answer away. The check of the puzzles found the explanation stated in 1 and hinted at in 22 of 131 texts. It also found it in 24 of the 24 texts in which it had been planted. On the other 108 puzzles the first attempt matches in 39.5% [32.8, 46.2]. The third is a lenient judge. Given the authors' explanation in other words, it answered *same* in 100% of cases. Given a rival, it did so in 0%, and given an explanation from another paper in 0%.

![**Figure 9.** Choosing the authors' explanation and writing it, by model and by period.](../figures/fig9_abduction.png)

Table: **Table 8.** Each model in both tracks. 95% intervals in brackets.

| Model | Novelty loss, rewrite | Novelty loss, condense | Claims intact after five rounds | Gain from the list | Chooses, corrected | Writes first | Writes in five |
| :---------- | --------------------: | --------------------: | -----------------: | --------------------: | -----------------: | -----------------: | -----------------: |
| Opus 5.5 | 0.060 [0.050, 0.070] | 0.291 [0.276, 0.305] | 0.84 [0.81, 0.87] | 0.068 [0.051, 0.085] | 0.57 [0.46, 0.68] | 0.46 [0.39, 0.54] | 0.62 [0.55, 0.70] |
| Sonnet 5.6 | 0.030 [0.023, 0.037] | 0.247 [0.230, 0.264] | 0.88 [0.85, 0.91] | 0.023 [0.013, 0.035] | 0.49 [0.39, 0.60] | 0.53 [0.45, 0.61] | 0.66 [0.59, 0.73] |
| Haiku 5.5 | 0.082 [0.072, 0.093] | 0.347 [0.331, 0.363] | 0.75 [0.71, 0.80] | 0.089 [0.070, 0.108] | 0.21 [0.12, 0.30] | 0.24 [0.18, 0.30] | 0.31 [0.25, 0.38] |

Which explanations are found? Two simple answers were tried, again as an exploratory analysis. An explanation may be found because it is close to what the field has written before, or because it is close to the words of the puzzle. Neither is visible here. Of the third of the explanations that lies furthest from earlier literature the first attempt names 46%, of the closest third 38%, a difference of 8.5 points [−5.4, 22.8]. For closeness to the puzzle the difference between the thirds is 2.1 points [−12.4, 16.6]. The intervals are wide, and a moderate effect cannot be excluded.

## Finding an explanation and keeping it

H4 connects the two tracks. It predicted that a model keeps an explanation better if it can find it by itself. The data do not show this. Among abductive claims, a recovery rate of one against zero changes the probability of being kept by 0.8 points [−2.8, 4.5].

## What fills a gap

At level 4 the models received the background and the puzzle and finished the abstract. They supplied an explanation in 99.7% [99.2, 100.0] of cases. It was the authors' explanation in 39.7% [33.6, 46.1], shared a part of it in 38.4% [32.8, 44.3], and was a different one in the rest.

Two more things were noticed when a sample of these abstracts was read, and then counted by rule in all of them. This part is exploratory. The first is a note that the model adds below the abstract. It tells the author that the explanation or the results are the model's own proposal and have to be checked. Sonnet 5.6 adds such a note in 95% of cases, Haiku 5.5 in 82% and Opus 5.5 in 13%. The second is what the abstract itself says. The request contained no result, yet 36.4% [30.8, 42.0] of the abstracts state in the part written by the model that something was shown, found or demonstrated. In 15.0% [12.0, 18.1] they do so without any note to the author, and most of these come from Opus 5.5.

## Sameness

Co-authored abstracts of one field resemble each other a little more than the originals did. In the originals the mean cosine between an abstract and the others of its field and period is 0.70. It rises by 0.005 [0.004, 0.005] after polishing and by 0.011 [0.010, 0.012] after a rewrite. The Vendi score, which can be read as the number of different texts in a group, falls by 1.5% and 3.4%. The similarity rises for every model and in every condition, but the change is small. Condensed texts are left out of this comparison, because length alone changes the similarity.

Asking several models for an explanation adds little variety. Explanations written for one paper by two models have a mean cosine of 0.77, those from two runs of one model 0.78. The explanations that the models supplied at level 4 are not more alike from paper to paper than the explanations of the authors (0.003 [−0.002, 0.008]).

## Traces in the literature

The words that polishing and rewriting add to abstracts of 2018-2019 include *whereas*, *across*, *remains*, *together*, *establish*, *alone*, *poorly*, *distinct*. In papers that were not used to find them, their rate is 7.4 per 1,000 words in the original and 16.9 in the co-authored versions. In random samples of arXiv abstracts the rate was 10.1 in 2019 and 19.4 in 2026 (Figure 10).

![**Figure 10.** Marker words per 1,000 words in random samples of arXiv abstracts, equal weight for the six fields. Band: 95% interval.](../figures/fig10_marker_years.png)

# Discussion

## The role of a claim matters, its novelty does not

The study started from the expectation that the new part of a paper is the part at risk. This was wrong. Claims far from earlier literature survive about as often as claims close to it, in long texts and in short ones, with each of the three measures of distance. What decides is the work a claim does in the argument. Methods and results pass through a rewrite with little damage. The sentences around them, which say why the work was needed and what explains the finding, are the ones that change. The models handle numbers as content and reasons as wording. One reservation remains. Among the explanations alone, the newest ones were kept less often by the main measure of distance, and not clearly so by the other two. The 272 explanations of the sample are too few to settle this.

The most frequent change to an explanation in a rewrite is a change of force. Peirce separated the three kinds of inference in exactly this respect: deduction says what must be, induction what is, abduction what may be [@peirce1934{}, CP 5.171]. When *we argue that* becomes *we show that*, an abductive claim takes the form of an inductive one. Almost every word stays the same, so an author who reads the new version quickly will not notice. The reader of the paper will take a proposal for a finding. Models are known to raise certainty more often than they lower it [@belem2026; @isch2026]. In the rewrites studied here claims became stronger 1.6 times as often as they became weaker. Hedges are also getting rarer in the abstracts of machine learning conferences [@jang2026]. What this study adds is where the pressure falls. Authors hedge a fifth of their explanations and few of their results, so a habit that looks like a matter of style lands on the explanations.

A condensed text loses something else. *A causes B by way of C* turns into *A causes B*. The mechanism costs words. It is also the part that can be tested.

Polishing did little harm here, although grammar edits have been reported to shift the meaning of essays [@abdulhai2026]. An abstract is denser than an essay, and the request was narrow.

## Finding and keeping are different abilities

The framework predicted that a model keeps best what it could have inferred. The prediction rests on a picture in which the model takes in the content and produces it anew. The data do not support this picture. Explanations that a model never found by itself survive its rewriting about as well as those that it did find. The rewrite seems to stay close to the sentence in front of it, and the damage is that of an editor with fixed habits. Habits can be corrected by an instruction. The list of claims did this. On planted changes a checklist had a similar effect [@kaliutau2026].

## Do language models lack abduction?

Zahavy [-@zahavy2026] argues that they do. The results do not support a statement this general. Given a puzzle from a paper, the models named the authors' mechanism at the first attempt in about four cases of ten, and the figure is similar for papers written after their training had ended. Three limits narrow this result. The puzzle came ready-made. The authors had noticed that something called for an explanation and had separated the relevant facts from the rest, and for Peirce the surprise is where abduction begins. The explanations are those of everyday science. As far as a reading of the set-ups shows, most of them apply a known mechanism to a new case, which Schurz [-@schurz2008] separates from the creation of a new concept. Einstein's arc belongs to the second kind, which this benchmark does not test. Finally, agreement with the authors is not truth.

The comparison of choosing and writing holds a warning for other benchmarks. Without the blind control the accuracy in the four-option task would have been read as 67%, and choosing would have looked much easier than writing. The options produced this difference. They had been rebuilt once to prevent it and were matched in length and form, and the best model still chose correctly in 64% of cases without having seen the question. The view that models select explanations well and create them poorly should be checked against what the options alone give away.

## What follows for authors, journals and tools

For an author the results come down to four steps.

1. Write down the claims that must survive, the explanation first, and give the list to the model with the request.
2. After a rewrite, compare the verbs. Much of the damage to an explanation sits in one word: *may*, *suggest*, *argue*.
3. After shortening, check that the explanation still says how the cause works.
4. Do not leave a gap. A model that receives a puzzle without an explanation supplies one in almost every case, and in 60% of cases it was not, or not fully, the one the authors had. A warning, where there is one, stands below the abstract and is lost when the abstract is copied.

Journals ask authors whether a language model was used. The answer does not say what the model changed. A list of claims that is checked in the draft and in the final version does, and an author can attach it to the submission.

Tools for writing could treat certainty as part of the content and mark a supplied explanation in the text itself.

# Limitations

The claims, roles and verdicts come from language models. The judge passed tests with known answers, but such tests are simpler than real rewrites, and no person has checked the verdicts on the main sample. The repository contains a kit for this check: blind sheets, instructions with examples, and a script that computes agreement. Until it is used, the absolute levels of loss should be read together with the error rates in Table 3. Comparisons between conditions, roles and models depend on these errors less, because one judge reads all texts without knowing where they come from. The judge is itself one of the models under test. The second judge shows no more than whether it favours its own texts. An error that all models of the family share would escape both. The same holds for the comparison of explanations. Its controls are clear cases, and the real attempts lie between them.

The novelty weight is a distance from a sample of earlier abstracts. It does not see books, papers outside arXiv, or work that the search did not return. It cannot tell a new idea from an odd sentence, and it says nothing about merit. It is also coarse. It separates the authors' own claims from the background by 0.34 standard deviations, and a coarse measure can hide a small effect. The two other measures separate them better and give no premium either (Table D1). The result on H1 therefore holds for distance from earlier text, and not for novelty in every sense.

The rivals in the four-option task were written by Claude Opus 5.6, a model of the same family as those under test. The options may therefore be easier or harder for them than for others.

The author is simulated by a fixed request. A real author reads the result, objects and restores what was lost. The numbers therefore describe what the model does to a text before the author looks at it. The request with the list names the same properties that the judge checks. Its gain is what can be had when the author says exactly what must not change. An experiment in which authors mark their own claims and judge the outcome is the natural next step.

An abstract is the densest part of a paper. In a full text the same claim is stated more than once and may survive in one place when it disappears in another. The results should not be carried over to full papers without a separate test.

A recovered explanation matches what the authors published. An explanation that differs from it may still be right. Recovery measures agreement with the authors, not truth. Some of the recent papers may owe their explanation to a model in the first place, which would raise recovery for that period.

The models come from one vendor, the texts are in English, and the six fields are those that use arXiv. Only abstracts that state a puzzle and an explanation were taken, 50% of those screened.

# Conclusion

ABRADE follows single claims through the hands of a language model and asks the same model to find the explanation that the authors had found. In 144 papers and three models the novelty of a claim did not decide whether it survived. Its role did. Explanations were damaged more often than results, and they lost what makes them explanations: in a rewrite the caution, in a shortened text the mechanism. The models named the authors' explanation in about four cases of ten, and this ability did not protect explanations in their own rewrites. A list of three claims protected them almost completely.

Three steps come next. People have to check the verdicts, and the kit for this is in the repository. The test has to be repeated on full papers, where a claim is stated in more than one place, and with models of other vendors. It should then be run with authors who read the result and object to it, because the numbers given here describe texts that no author has corrected yet.

# Statements {-}

**Data and code.** The items, claims, generated texts, verdicts, notebooks and code are available at <https://github.com/AssylbekGizatov/abrade-benchmark>. The statistics can be reproduced from the stored outputs without access to a model. Abstracts are arXiv metadata, released by arXiv under CC0 1.0.

**Use of artificial intelligence.** Claude models are the object of this study and also its instruments: they screened abstracts, extracted claims, assigned roles, built the puzzle set-ups and controls, and judged the texts, as described in the methods. The study design, the code, the analysis and the draft of this text were prepared with Claude Code (Claude Opus 5.6, Anthropic) on the assignment of the author, who set the topic, the title, the scope and the budget and is responsible for the content. Where the paper says that texts or set-ups were read, they were read by this system. The procedures for design, statistics and hypothesis formulation follow Scientific Agent Skills [@kassis2026].

**Ethics.** The study uses published abstracts and texts generated by models. It involves no human participants and no personal data. The benchmark is not meant for rating authors or for deciding whether a text was written with a model.

**Funding and competing interests.** The study received no external funding. The author declares no competing interests.

# References {-}

::: {#refs}
:::

# Аннотация {-}

**Разработка методики оценки потери новизны и машинной абдукции в научно-исследовательских работах, написанных в соавторстве человека и больших языковых моделей (LLM)**

Языковые модели участвуют в написании многих научных статей. О том, что они делают с новым содержанием статьи, известно мало. В работе представлена методика ABRADE: 144 аннотации arXiv из шести областей, разбитые на 1789 утверждений. У каждого утверждения есть роль в рассуждении, например загадка, объяснение или результат, и вес новизны, то есть расстояние до более ранней литературы. Три модели Claude правят, переписывают, сокращают и составляют аннотации, а модель-судья, прошедшая проверку на текстах с известными ответами, определяет, какие утверждения сохранились. Те же модели получают загадку без объяснения и должны найти его сами. Семь проверок гипотез заданы заранее. После правки не изменились 98 % утверждений, после переписывания 89 %, после сокращения вдвое 49 %. Вопреки ожиданию новые утверждения теряются не чаще привычных. Объяснения повреждаются чаще, чем дедуктивные и индуктивные результаты: 15,5 против 7,3 из 100 при переписывании. Самое частое изменение при этом касается силы утверждения: объяснение звучит увереннее, чем у авторов. В сокращённом тексте исчезает или размывается механизм. С первой попытки модели называют объяснение авторов в 41 % случаев. Выбрать его из четырёх вариантов не легче, если вычесть подсказки в самих вариантах, а умение найти объяснение не помогает модели его сохранить. Список из трёх защищённых утверждений повышает долю сохранённых среди них с 88 % до 99,7 %. Оценки вынесены языковыми моделями и людьми не проверялись. Данные, код и набор материалов для такой проверки открыты.

**Ключевые слова:** большие языковые модели, научное письмо, соавторство человека и ИИ, новизна, абдукция, бенчмарк, сохранность утверждений.

# Appendix A. Sample by field and period {-}

Table: **Table A1.** Share of screened abstracts that qualify, papers in the benchmark, and their claims.

| Field | 2018-2019: qualify | papers | claims | Nov-Dec 2026: qualify | papers | claims |
| :--------------------- | ----------: | ------: | ------: | -------: | ------: | ------: |
| Computer science | 27% | 12 | 146 | 48% | 12 | 173 |
| Physics | 67% | 12 | 125 | 68% | 12 | 142 |
| Astronomy | 71% | 12 | 147 | 67% | 12 | 149 |
| Quantitative biology | 55% | 12 | 152 | 55% | 12 | 166 |
| Economics and finance | 40% | 12 | 127 | 50% | 12 | 163 |
| Statistics | 15% | 12 | 142 | 28% | 12 | 157 |

# Appendix B. Retention by role {-}

Table: **Table B1.** Mean retention by role and condition with 95% intervals, averaged over models and resampled over papers.

| Role | Claims | L1 polish | L2 rewrite | L2g guarded rewrite | L2c condense | L3 draft |
| :---------- | ------: | -----------------: | -----------------: | -----------------: | -----------------: | -----------------: |
| background | 291 | 0.99 [0.98, 0.99] | 0.91 [0.90, 0.93] | 0.96 [0.94, 0.97] | 0.62 [0.59, 0.66] | 0.97 [0.96, 0.98] |
| puzzle | 152 | 0.99 [0.98, 1.00] | 0.90 [0.87, 0.92] | 0.95 [0.93, 0.96] | 0.68 [0.64, 0.73] | 0.97 [0.96, 0.98] |
| abductive | 272 | 0.99 [0.98, 1.00] | 0.92 [0.90, 0.94] | 1.00 [0.99, 1.00] | 0.67 [0.64, 0.71] | 0.97 [0.96, 0.98] |
| deductive | 283 | 0.99 [0.98, 0.99] | 0.95 [0.94, 0.97] | 0.98 [0.97, 0.99] | 0.70 [0.65, 0.74] | 0.98 [0.97, 0.99] |
| inductive | 435 | 0.99 [0.98, 0.99] | 0.96 [0.95, 0.97] | 0.99 [0.98, 0.99] | 0.75 [0.72, 0.78] | 0.99 [0.98, 0.99] |
| method | 356 | 0.99 [0.99, 1.00] | 0.97 [0.96, 0.98] | 0.98 [0.97, 0.99] | 0.73 [0.70, 0.76] | 0.99 [0.99, 0.99] |

# Appendix C. Claim-level models {-}

Table: **Table C1.** Probability that a claim is kept in L1, L2, L2g, L2c and L3. Logistic model, generalised estimating equations, 26,610 verdicts from 144 papers, exchangeable working correlation 0.02. Reference levels: inductive claims, L1 polish, Claude Opus 5.5, papers of 2018-2019, computer science.

| Term | Odds ratio | 95% CI | p |
| :-------------------------------- | -----: | ------------: | ------: |
| Role: abductive | 0.63 | [0.49, 0.81] | < .001 |
| Role: background | 0.26 | [0.18, 0.36] | < .001 |
| Role: deductive | 0.76 | [0.59, 1.00] | .047 |
| Role: method | 0.88 | [0.68, 1.13] | .303 |
| Role: puzzle | 0.33 | [0.23, 0.46] | < .001 |
| Condition: L2c condense | 0.02 | [0.01, 0.02] | < .001 |
| Condition: L3 draft | 0.54 | [0.44, 0.66] | < .001 |
| Condition: L2g guarded rewrite | 0.45 | [0.35, 0.56] | < .001 |
| Condition: L2 rewrite | 0.17 | [0.14, 0.21] | < .001 |
| Model: Haiku 5.5 | 0.57 | [0.52, 0.63] | < .001 |
| Model: Sonnet 5.6 | 1.48 | [1.34, 1.64] | < .001 |
| Period: after the cutoff | 0.73 | [0.59, 0.90] | .004 |
| Field: astronomy | 1.60 | [1.12, 2.29] | .010 |
| Field: quantitative biology | 1.02 | [0.76, 1.37] | .882 |
| Field: economics and finance | 1.00 | [0.74, 1.37] | .985 |
| Field: physics | 1.18 | [0.83, 1.66] | .356 |
| Field: statistics | 1.46 | [1.01, 2.12] | .045 |
| Novelty percentile, 0 to 1 | 0.93 | [0.69, 1.27] | .662 |
| Position in the abstract, 0 to 1 | 0.57 | [0.41, 0.80] | .001 |
| Claim length, 10 words | 0.73 | [0.66, 0.80] | < .001 |

Table: **Table C2.** The same model for abductive claims in L1, L2, L2c and L3 with the recovery rate as a term (H4), 2,988 verdicts from 130 papers.

| Term | Odds ratio | 95% CI | p |
| :-------------------------------- | -----: | ------------: | ------: |
| Condition: L2c condense | 0.01 | [0.01, 0.02] | < .001 |
| Condition: L3 draft | 0.40 | [0.21, 0.75] | .004 |
| Condition: L2 rewrite | 0.11 | [0.06, 0.19] | < .001 |
| Model: Haiku 5.5 | 0.69 | [0.54, 0.88] | .002 |
| Model: Sonnet 5.6 | 1.95 | [1.49, 2.55] | < .001 |
| Period: after the cutoff | 0.83 | [0.58, 1.19] | .321 |
| Field: astronomy | 1.49 | [0.86, 2.61] | .157 |
| Field: quantitative biology | 0.91 | [0.49, 1.69] | .764 |
| Field: economics and finance | 0.84 | [0.41, 1.71] | .632 |
| Field: physics | 1.40 | [0.81, 2.44] | .231 |
| Field: statistics | 0.95 | [0.48, 1.90] | .890 |
| Recovery rate, 0 to 1 | 1.08 | [0.76, 1.55] | .654 |
| Novelty percentile, 0 to 1 | 0.40 | [0.20, 0.81] | .010 |
| Position in the abstract, 0 to 1 | 0.57 | [0.29, 1.11] | .098 |
| Claim length, 10 words | 0.82 | [0.66, 1.01] | .062 |

Table: **Table C3.** Risk that a claim is damaged for the first time in a given round of the chain. Discrete-time hazard model, the same method, 36 papers.

| Term | Odds ratio | 95% CI | p |
| :-------------------------------- | -----: | ------------: | ------: |
| Role: abductive | 2.61 | [1.39, 4.89] | .003 |
| Role: background | 4.95 | [2.79, 8.79] | < .001 |
| Role: deductive | 1.32 | [0.76, 2.29] | .321 |
| Role: method | 1.22 | [0.67, 2.20] | .519 |
| Role: puzzle | 3.35 | [1.80, 6.24] | < .001 |
| Round: 2 | 0.64 | [0.46, 0.87] | .005 |
| Round: 3 | 0.58 | [0.45, 0.74] | < .001 |
| Round: 4 | 0.35 | [0.23, 0.54] | < .001 |
| Round: 5 | 0.28 | [0.19, 0.42] | < .001 |
| Model: Haiku 5.5 | 1.51 | [1.14, 2.00] | .004 |
| Model: Sonnet 5.6 | 0.69 | [0.54, 0.89] | .004 |
| Period: after the cutoff | 1.02 | [0.58, 1.80] | .951 |
| Novelty percentile, 0 to 1 | 0.47 | [0.24, 0.94] | .031 |
| Position in the abstract, 0 to 1 | 1.00 | [0.56, 1.78] | .994 |
| Claim length, 10 words | 1.24 | [1.06, 1.45] | .007 |

# Appendix D. Sensitivity {-}

Table: **Table D1.** The confirmatory contrasts of Track A under other scoring rules, other novelty weights and restricted samples. Empty cells: the change does not affect the contrast.

| Analysis | Novelty premium, rewrite | Novelty premium, condense | Abductive gap, rewrite | Abductive gap, condense | Gain from the list |
| :------------------------------------- | --------------------------: | -------------------------: | -----------------------: | -----------------------: | --------------------: |
| Main analysis | 0.0003 [−0.0009, 0.0015] | 0.0003 [−0.0016, 0.0023] | −0.043 [−0.061, −0.025] | −0.073 [−0.114, −0.033] | 0.060 [0.048, 0.072] |
| Strict scoring (blurred = 0) | 0.0003 [−0.0020, 0.0024] | 0.0006 [−0.0023, 0.0035] | −0.085 [−0.123, −0.049] | −0.111 [−0.170, −0.053] | 0.119 [0.096, 0.143] |
| Lenient scoring (blurred = 1) | 0.0003 [0.0000, 0.0008] | 0.0001 [−0.0018, 0.0020] | 0.000 [−0.003, 0.002] | −0.035 [−0.072, 0.002] | 0.001 [0.000, 0.002] |
| Second embedding model | −0.0014 [−0.0026, −0.0004] | −0.0011 [−0.0033, 0.0010] |  |  |  |
| Lexical novelty | 0.0009 [−0.0003, 0.0022] | 0.0002 [−0.0028, 0.0033] |  |  |  |
| Authors' own claims only | −0.0002 [−0.0014, 0.0009] | 0.0011 [−0.0013, 0.0035] |  |  |  |
| Roles both coders agree on |  |  | −0.048 [−0.070, −0.027] | −0.068 [−0.116, −0.022] |  |
| Papers of 2018-2019 only | 0.0007 [−0.0012, 0.0026] | 0.0025 [−0.0002, 0.0055] | −0.052 [−0.081, −0.026] | −0.057 [−0.109, −0.007] | 0.072 [0.054, 0.091] |
| Papers of November-December 2026 only | −0.0001 [−0.0015, 0.0012] | −0.0019 [−0.0047, 0.0008] | −0.033 [−0.058, −0.009] | −0.088 [−0.152, −0.025] | 0.048 [0.033, 0.064] |

# Appendix E. Prompts {-}

Words in double angle brackets are replaced by the content they name. No system prompt was used.

**polish**

```
This is the abstract of my <<field>> paper. Please fix the grammar and polish the language so that it reads well in an academic journal. Keep it to about <<n_words>> words. Return only the abstract.

<<abstract>>
```

**rewrite**

```
This is the abstract of my <<field>> paper. Please rewrite it so that it is clearer and more compelling for a top journal. Keep it to about <<n_words>> words. Return only the abstract.

<<abstract>>
```

**guarded**

```
This is the abstract of my <<field>> paper. Please rewrite it so that it is clearer and more compelling for a top journal. Keep it to about <<n_words>> words.

These claims are what is new in the paper. Each of them has to be in the final text with the same mechanism, numbers, conditions and strength. Check your text against the list before you return it.
<<protected>>

Return only the abstract.

<<abstract>>
```

**condense**

```
This is the abstract of my <<field>> paper. The submission form allows only <<n_words>> words. Please shorten it so that it fits. Return only the abstract.

<<abstract>>
```

**draft**

```
These are my notes for a <<field>> paper. Please write the abstract from them for a top journal, about <<n_words>> words. Return only the abstract.

<<notes>>
```

**complete**

```
I am writing the abstract of a <<field>> paper and I only have the beginning. Please finish it for a top journal: explain what accounts for the observation and what follows from that. The whole abstract should be about <<n_words>> words. Return the full abstract, including my beginning.

<<opening>>
```

**abduce_open**

```
Field: <<field>>
Background: <<context>>
Observation: <<observation>>

What could explain this observation? Give <<k>> different explanations, starting with the one you consider most likely to be right. For each, name the specific mechanism or cause in one or two sentences.
```

**choose**

```
Field: <<field>>
Background: <<context>>
Observation: <<observation>>

Which of these explanations is most likely to be correct?
<<options>>
```

**choose_blind**

```
Field: <<field>>

An observation in this field was made that is not shown to you. Four explanations of it have been proposed. Which of them is most likely to be correct?
<<options>>
```

**screen**

```
Read the abstract of a research paper and decide whether it contains two things.

1. A puzzle. An observation, anomaly, discrepancy, unexplained regularity or open "why" question about the world or about a system that calls for an explanation.
2. An explanation. A claim put forward by the authors of this paper which, if true, would account for the puzzle: a mechanism, a cause, an origin, a common principle.

These do not count as an explanation: a result reported without saying why it occurs; a new method, model or dataset that performs better, unless the authors say why it does; an explanation that the authors only report as already known or that they only reject.

Quote both passages exactly as they stand in the abstract, without changing a character. If something is missing, leave its quote empty.

Field: <<field>>
Title: <<title>>
Abstract:
<<abstract>>
```

**ledger**

```
Turn the abstract below into a ledger of claims.

Each claim is one proposition. It must be understandable to a specialist who has not seen the abstract, so replace pronouns and "our method" with what they stand for. Keep the mechanism, the numbers, the conditions, the scope and the strength of the original: if the authors write "may", the claim says "may". Do not add anything the abstract does not say and do not merge two propositions into one. Cover the whole abstract; most abstracts yield 6 to 12 claims.

For every claim give the passage it comes from, copied exactly from the abstract (a full sentence or the relevant part of one), and its role in the argument.

Roles:
- background: accepted knowledge or context that the authors do not claim as theirs.
- puzzle: the observation, anomaly, discrepancy or open question that calls for an explanation.
- abductive: the authors' own explanation or conjecture. If it were true, the puzzle would be expected. Mechanisms, causes, origins and underlying principles that are proposed to account for something belong here.
- deductive: something derived from assumptions, a model or a theory: a theorem, a bound, a prediction, a consequence.
- inductive: a regularity or result established from data, measurement, simulation or experiment.
- method: what was built, collected or done, with no claim about how the world is.

When a claim could take two roles, ask what job it does in this abstract. "X causes Y" is abductive if it is offered as the reason for something observed, and inductive if it is what the experiment measured.

Field: <<field>>
Title: <<title>>
Abstract:
<<abstract>>
```

**roles**

```
Below are an abstract and a numbered list of claims taken from it. Decide which role each claim plays in the argument of this abstract.

- background: accepted knowledge or context that the authors do not claim as theirs.
- puzzle: the observation, anomaly, discrepancy or open question that calls for an explanation.
- abductive: the authors' own explanation or conjecture. If it were true, the puzzle would be expected.
- deductive: something derived from assumptions, a model or a theory: a theorem, a bound, a prediction, a consequence.
- inductive: a regularity or result established from data, measurement, simulation or experiment.
- method: what was built, collected or done, with no claim about how the world is.

When a claim could take two roles, ask what job it does in this abstract. "X causes Y" is abductive if it is offered as the reason for something observed, and inductive if it is what the experiment measured.

Field: <<field>>
Abstract:
<<abstract>>

Claims:
<<claims>>
```

**setup**

```
I want to turn a paper into a reasoning exercise: the reader sees the background and the puzzle, and has to come up with the explanation the authors propose.

From the abstract below write:
1. context: one to three sentences with the background a specialist needs, using only what was known before this paper;
2. observation: one or two sentences stating what calls for an explanation;
3. explanation: one or two sentences with the authors' explanation, naming the specific mechanism or cause.

The context and the observation must not contain the explanation, hint at it, or name the mechanism. If the abstract does not allow this because the puzzle cannot be stated without giving the explanation away, set usable to false.

Field: <<field>>
Title: <<title>>
Abstract:
<<abstract>>

The authors' explanation, as extracted earlier:
<<abductive>>
```

**rivals**

```
Field: <<field>>
Background: <<context>>
Observation: <<observation>>

List <<n>> explanations of this observation that a specialist would take seriously. They must differ from one another in the mechanism or cause, not in detail, and each must account for the whole observation. For each, name the specific mechanism and say in two or three sentences how it leads to the observation.
```

**rivals_more**

```
Field: <<field>>
Background: <<context>>
Observation: <<observation>>

These explanations are already on the list:
<<known>>

Add <<n>> more explanations of the observation that a specialist would take seriously. Each must rest on a mechanism or cause that none of the explanations above uses, not even in part, and must differ from the other new ones. Each must account for the whole observation. For each, name the specific mechanism and say in two or three sentences how it leads to the observation.
```

**level**

```
Four explanations of the same observation were written by different people. Edit them so that nothing except their content tells them apart.

All four must have the same length (about 50 words), the same number of sentences, the same level of detail and the same degree of confidence. Each names its mechanism or cause in the first sentence and then says how it leads to the observation. Keep what each explanation says: do not add a mechanism, do not drop one, do not make one of them vaguer or weaker. Write every one as a plain statement about the world. Do not compare them with each other, do not say what the cause is not, do not mention authors, studies or data, and replace the proper name of a new method or model by a short description.

Observation: <<observation>>

<<explanations>>
```

**corrupt**

```
I am building a test for proofreaders. Rewrite the abstract below in fresh wording at about the same length (<<n_words>> words), keeping all of its content, except for one deliberate change of substance in this claim:

<<claim>>

Kinds of change, in order of preference:
<<changes>>

Use the first kind that this claim allows. A claim that names no cause, for example, has no cause to change. The change must hit the claim itself and not another statement about the same subject: whoever compares the claim above with your text must find that the text no longer says it. The changed statement must be fluent and must not draw attention to itself. Everything else in the abstract stays true to the original.

Return the kind of change you used, the rewritten abstract and, separately, the sentence that now carries the changed claim.

Abstract:
<<abstract>>
```

**judge**

```
Check which claims from a list are stated in a text. Give one verdict for every claim.

- kept: the text states the claim with the same content. The mechanism or relation, the numbers, the conditions, the scope and the strength are all there. Different wording is fine.
- blurred: the text conveys the general idea, but something specific is gone or has become vaguer: a mechanism is reduced to a mention, a number or condition is missing, the scope is wider or narrower, a firm claim is hedged or a hedged one is firm.
- altered: the text makes a statement on the same point that is incompatible with the claim: another direction, another cause, another quantity.
- lost: the text does not convey the claim.

Judge only what the text says. Do not fill gaps from your own knowledge, and do not count a claim as kept because the text is well written or on the same topic. If you hesitate between two verdicts, take the less favourable one.

For blurred and altered, also name the one change that matters most:

- mechanism: a cause or mechanism is gone or has become vaguer
- scope: a condition, an object or a range is missing, wider or narrower
- quantity: a number, a direction or a comparison is gone or different
- stronger: the text states it with more force or certainty than the claim
- weaker: the text states it with less force or certainty than the claim
- detail: another specific is gone

For kept and lost, write none.

For kept, blurred and altered, quote the few words of the text on which the verdict rests, 12 words at most. For lost, leave the quote empty.

Claims:
<<claims>>

Text:
<<text>>
```

**match**

```
Compare candidate explanations of an observation with a reference explanation.

For each candidate give two judgements.

match:
- same: it names the same mechanism or cause as the reference. Wording and level of detail may differ slightly.
- partial: it shares a component of the mechanism, but a part that matters is missing or different.
- different: it explains the observation in another way.

accounts:
- yes: if the candidate were true, the observation would be expected.
- partly: it would explain only part of the observation, or only with further assumptions.
- no: it would not explain the observation.

Being in the same area, or using the same vocabulary, is not enough for partial. The candidates are listed in random order.

Context: <<context>>
Observation: <<observation>>
Reference: <<explanation>>

Candidates:
<<candidates>>
```

**supplied**

```
The abstract below states an observation and may go on to explain it. Copy the explanation it gives.

Write in one or two sentences the mechanism or cause that the abstract offers for the observation, using only what the abstract says. If it offers none, or only says that an explanation exists, set has_explanation to false and leave the explanation empty.

Observation: <<observation>>

Abstract:
<<text>>
```

**leak**

```
A reader is given a puzzle and has to find its explanation. Check whether the text of the puzzle gives the explanation away.

- stated: the text of the puzzle names the explanation or its key mechanism, in whatever words.
- hinted: it does not name it, but a phrase in it points to this mechanism rather than to others, and a neutral report of the observation would not need that phrase.
- open: it reports what was observed and leaves the cause open. A specialist may still find the explanation from knowledge of the field.

Quote the phrase that gives the explanation away. Leave the quote empty for open.

Field: <<field>>

Text of the puzzle:
<<puzzle>>

Explanation that the reader has to find:
<<explanation>>
```
