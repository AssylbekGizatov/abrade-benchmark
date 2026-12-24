# Discussion

## The role of a claim matters, its novelty does not

The study started from the expectation that the new part of a paper is the part at risk. This was wrong. Claims far from earlier literature survive about as often as claims close to it, in long texts and in short ones, with each of the three measures of distance. What decides is the work a claim does in the argument. Methods and results pass through a rewrite with little damage. The sentences around them, which say why the work was needed and what explains the finding, are the ones that change. The models handle numbers as content and reasons as wording. One reservation remains. Among the explanations alone, the newest ones were kept less often by the main measure of distance, and not clearly so by the other two. The {{f['roles']['abductive']}} explanations of the sample are too few to settle this.

The most frequent change to an explanation in a rewrite is a change of force. Peirce separated the three kinds of inference in exactly this respect: deduction says what must be, induction what is, abduction what may be [@peirce1934{}, CP 5.171]. When *we argue that* becomes *we show that*, an abductive claim takes the form of an inductive one. Almost every word stays the same, so an author who reads the new version quickly will not notice. The reader of the paper will take a proposal for a finding. Models are known to raise certainty more often than they lower it [@belem2026; @isch2026]. In the rewrites studied here claims became stronger {{dec(f['change']['rewrite']['stronger'] / f['change']['rewrite']['weaker'], 1)}} times as often as they became weaker. Hedges are also getting rarer in the abstracts of machine learning conferences [@jang2026]. What this study adds is where the pressure falls. Authors hedge a fifth of their explanations and few of their results, so a habit that looks like a matter of style lands on the explanations.

A condensed text loses something else. *A causes B by way of C* turns into *A causes B*. The mechanism costs words. It is also the part that can be tested.

Polishing did little harm here, although grammar edits have been reported to shift the meaning of essays [@abdulhai2026]. An abstract is denser than an essay, and the request was narrow.

## Finding and keeping are different abilities

The framework predicted that a model keeps best what it could have inferred. The prediction rests on a picture in which the model takes in the content and produces it anew. The data do not support this picture. Explanations that a model never found by itself survive its rewriting about as well as those that it did find. The rewrite seems to stay close to the sentence in front of it, and the damage is that of an editor with fixed habits. Habits can be corrected by an instruction. The list of claims did this. On planted changes a checklist had a similar effect [@kaliutau2026].

## Do language models lack abduction?

Zahavy [-@zahavy2026] argues that they do. The results do not support a statement this general. Given a puzzle from a paper, the models named the authors' mechanism at the first attempt in about four cases of ten, and the figure is similar for papers written after their training had ended. Three limits narrow this result. The puzzle came ready-made. The authors had noticed that something called for an explanation and had separated the relevant facts from the rest, and for Peirce the surprise is where abduction begins. The explanations are those of everyday science. As far as a reading of the set-ups shows, most of them apply a known mechanism to a new case, which Schurz [-@schurz2008] separates from the creation of a new concept. Einstein's arc belongs to the second kind, which this benchmark does not test. Finally, agreement with the authors is not truth.

The comparison of choosing and writing holds a warning for other benchmarks. Without the blind control the accuracy in the four-option task would have been read as {{pct(f['ab']['all']['selective_full']['estimate'])}}, and choosing would have looked much easier than writing. The options produced this difference. They had been rebuilt once to prevent it and were matched in length and form, and the best model still chose correctly in {{pct(f['ab']['by_model']['claude-opus-5-5']['selective_blind']['estimate'])}} of cases without having seen the question. The view that models select explanations well and create them poorly should be checked against what the options alone give away.

## What follows for authors, journals and tools

For an author the results come down to four steps.

1. Write down the claims that must survive, the explanation first, and give the list to the model with the request.
2. After a rewrite, compare the verbs. Much of the damage to an explanation sits in one word: *may*, *suggest*, *argue*.
3. After shortening, check that the explanation still says how the cause works.
4. Do not leave a gap. A model that receives a puzzle without an explanation supplies one in almost every case, and in {{pct(1 - f['gap']['same']['estimate'])}} of cases it was not, or not fully, the one the authors had. A warning, where there is one, stands below the abstract and is lost when the abstract is copied.

Journals ask authors whether a language model was used. The answer does not say what the model changed. A list of claims that is checked in the draft and in the final version does, and an author can attach it to the submission.

Tools for writing could treat certainty as part of the content and mark a supplied explanation in the text itself.
