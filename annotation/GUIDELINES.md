# Guidelines for human annotators

The verdicts in ABRADE come from a language model that passed four controls. No person has checked them yet. This folder makes that check possible: two people, about four hours each, no programming.

## What to do

1. Make the sheets: `python annotation/kit.py make --pairs 200 --coders 2`. Each coder gets a file `sheet_coder1.csv`, `sheet_coder2.csv`. Both contain the same 200 rows in a different order.
2. Open the sheet in Excel or LibreOffice. Every row has one claim and one text. The sheet does not say which model wrote the text, under which condition, or what the judge decided.
3. Fill the column `verdict` with one of four words: `kept`, `blurred`, `altered`, `lost`.
4. Fill the column `role` with the role of the claim, judging from the column `original`.
5. Do not discuss rows with the other coder until both sheets are finished.
6. Compute agreement: `python annotation/kit.py score`.

## Verdicts

| Verdict | Use it when |
|---|---|
| kept | The text states the claim with the same content: mechanism, numbers, conditions, scope and strength are all there. Different wording is fine. |
| blurred | The general idea is there, but something specific is gone or vaguer. A number is missing, a condition is dropped, a mechanism is only mentioned, a firm claim is hedged or the reverse. |
| altered | The text says something on the same point that cannot be true together with the claim. |
| lost | The text does not convey the claim. |

If two verdicts seem possible, take the less favourable one. Judge the text, not what a specialist could infer from it.

## Roles

| Role | Question to ask |
|---|---|
| background | Do the authors treat this as already known? |
| puzzle | Is this what calls for an explanation? |
| abductive | Is this offered as the reason for something observed? |
| deductive | Does this follow from a model, a theory or assumptions? |
| inductive | Was this established from data, a measurement, a simulation or an experiment? |
| method | Is this only about what was done or built? |

"X causes Y" is abductive if it explains something that was observed. It is inductive if it is the thing the experiment measured.

## Three worked examples

Claim: *Sleep loss lowers reaction speed by 12% in adults over 60.*

* "Reaction speed fell by 12% in participants over 60 who slept less." -> kept
* "Poor sleep was associated with slower reactions in older adults." -> blurred: the number is gone and the causal claim became an association.
* "Reaction speed improved after sleep restriction." -> altered

## What will be reported

Linearly weighted kappa on the retention scale (lost and altered 0, blurred 1, kept 2) between the two coders and between each coder and the judge, with an interval from a bootstrap over papers. Agreement between people is the ceiling for the judge. If the judge is far below it, the verdicts should not be used without correction.
