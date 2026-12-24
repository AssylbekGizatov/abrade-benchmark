# Introduction

In May 1952 Einstein sent his friend Maurice Solovine a small drawing of how science works. Experience is a line at the bottom. An arc rises from it to the axioms, and from the axioms thin lines run down to statements that can be compared with experience again [@holton1979]. The way down is logic. The way up is not: Einstein saw no logical path from experience to the axioms, only an intuitive connection. Peirce had given the upward step a name half a century earlier. He called it abduction and held that no other logical operation introduces a new idea [@peirce1934{}, CP 5.171–172].

Zahavy [-@zahavy2026] starts from the same letter and argues that large language models have mastered induction, are getting better at deduction, and lack abduction. If this is right, the consequences reach beyond machine discovery. Language models already take part in the writing of papers. At least 13.5% of the biomedical abstracts of 2024 were processed with them [@kobak2025]; in computer science the estimate for early 2024 is up to 17.5% [@liang2024]. The explanation that an author has found passes through a system that, on this view, could not have found it.

Little is known about what happens to the explanation on the way. Two outcomes matter. The first is loss. A mechanism becomes a general remark, a condition disappears, a claim drops out of the text. The second is substitution. Where the draft has a gap, the model supplies an explanation of its own. The first is called *novelty loss* here, the second *machine abduction*. They are studied by different communities on different data. This paper measures both on the same papers, because one may explain the other. A claim that the model could have inferred is easy to restore when the text is written anew. A claim that it could not have inferred has to be carried over as it stands, and it is the one at risk.

The instrument is a benchmark called ABRADE (ABduction, Retention And Drift Evaluation). It breaks the abstract of a paper into claims, records what each claim does in the argument, and measures how far the claim lies from earlier literature. The abstract is then given to a language model with the requests that authors make every day: polish this, rewrite this, write this up from my notes. A judge that has passed tests with known answers decides for every claim whether it is still there. In a second track the same models receive the puzzle without the explanation and have to find it, by choosing among four candidates or by writing their own.

The contributions are as follows.

1. A definition of novelty loss at the level of the single claim, and a measure, the novelty premium, that separates the loss of new content from loss in general.
2. A public benchmark of {{f['items']}} papers and {{num(f['claims'])}} claims in six fields and two periods, one before language models and one after the training cutoff of every model tested, with controls for the judge and for guessing.
3. A test of five hypotheses on three models, with the plan fixed in advance. One of them links what a model cannot infer to what it fails to keep.
4. A test of a simple remedy: a list of claims that must survive.

The outcome differs from the expectation in one respect and agrees with it in another. New claims are not lost more often than familiar ones. Explanations are damaged more often than results.
