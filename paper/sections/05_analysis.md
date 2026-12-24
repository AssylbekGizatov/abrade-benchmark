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
