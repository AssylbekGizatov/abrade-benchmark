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
