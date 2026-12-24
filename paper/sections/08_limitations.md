# Limitations

The claims, roles and verdicts come from language models. The judge passed tests with known answers, but such tests are simpler than real rewrites, and no person has checked the verdicts on the main sample. The repository contains a kit for this check: blind sheets, instructions with examples, and a script that computes agreement. Until it is used, the absolute levels of loss should be read together with the error rates in Table 3. Comparisons between conditions, roles and models depend on these errors less, because one judge reads all texts without knowing where they come from. The judge is itself one of the models under test. The second judge shows no more than whether it favours its own texts. An error that all models of the family share would escape both. The same holds for the comparison of explanations. Its controls are clear cases, and the real attempts lie between them.

The novelty weight is a distance from a sample of earlier abstracts. It does not see books, papers outside arXiv, or work that the search did not return. It cannot tell a new idea from an odd sentence, and it says nothing about merit. It is also coarse. It separates the authors' own claims from the background by {{dec(f['weight_in_sd']['w'], 2)}} standard deviations, and a coarse measure can hide a small effect. The two other measures separate them better and give no premium either (Table D1). The result on H1 therefore holds for distance from earlier text, and not for novelty in every sense.

The rivals in the four-option task were written by {{model(f['cfg']['models']['rivals'])}}, a model of the same family as those under test. The options may therefore be easier or harder for them than for others.

The author is simulated by a fixed request. A real author reads the result, objects and restores what was lost. The numbers therefore describe what the model does to a text before the author looks at it. The request with the list names the same properties that the judge checks. Its gain is what can be had when the author says exactly what must not change. An experiment in which authors mark their own claims and judge the outcome is the natural next step.

An abstract is the densest part of a paper. In a full text the same claim is stated more than once and may survive in one place when it disappears in another. The results should not be carried over to full papers without a separate test.

A recovered explanation matches what the authors published. An explanation that differs from it may still be right. Recovery measures agreement with the authors, not truth. Some of the recent papers may owe their explanation to a model in the first place, which would raise recovery for that period.

The models come from one vendor, the texts are in English, and the six fields are those that use arXiv. Only abstracts that state a puzzle and an explanation were taken, {{pct(f['qualified'] / f['screened'])}} of those screened.
