# Results

## How much is lost

Table 4 and Figure 4 show what happened to the claims. After polishing, {{pct(f['shares']['polish']['kept'])}} of claims are intact. After a rewrite the share is {{pct(f['shares']['rewrite']['kept'])}}, in abstracts written from notes {{pct(f['shares']['draft']['kept'])}}, and in abstracts shortened to half {{pct(f['shares']['condense']['kept'])}}. Shorter texts do not explain the first three figures. The new text has {{dec(f['loss']['polish', 'all']['length_ratio'])}} times the length of the old one after polishing, {{dec(f['loss']['rewrite', 'all']['length_ratio'])}} after a rewrite and {{dec(f['loss']['draft', 'all']['length_ratio'])}} when written from notes.

Table: **Table 4.** Verdicts and losses by condition. Shares and means over three models, 95% intervals resampled over papers.

{{table_loss()}}

![**Figure 4.** What happened to the claims, by condition and model.](../figures/fig4_verdicts.png)

Few claims disappear. Of 100 claims in a rewrite, {{points(f['shares']['rewrite']['lost'])}} are gone and {{points(1 - f['shares']['rewrite']['kept'] - f['shares']['rewrite']['lost'])}} are still there in a changed form. When the text has to shrink to half, {{points(f['shares']['condense']['lost'])}} are gone and {{points(1 - f['shares']['condense']['kept'] - f['shares']['condense']['lost'])}} are changed. The models differ. In a rewrite {{short('claude-haiku-5-5')}} changes or drops {{pct(f['loss']['rewrite', 'claude-haiku-5-5']['strict'])}} of the claims, {{short('claude-opus-5-5')}} {{pct(f['loss']['rewrite', 'claude-opus-5-5']['strict'])}} and {{short('claude-sonnet-5-6')}} {{pct(f['loss']['rewrite', 'claude-sonnet-5-6']['strict'])}}.

The two periods differ, in opposite directions. Papers of late 2026 lose less than papers of 2018-2019 in a rewrite (difference in claim loss {{ci(f['sec']['epoch']['rewrite']['CL'], 3)}}) and more when the text is condensed ({{ci(f['sec']['epoch']['condense']['CL'], 3)}}). The plan had named a possible reason for the first difference: some of the recent abstracts may have been through a language model already, which leaves less for it to change. Memory of the older papers would have had the opposite effect. For the second difference a likely reason is that the recent abstracts contain more claims, {{dec(f['epoch']['post_cutoff']['n_claims'], 1)}} on average against {{dec(f['epoch']['pre_llm']['n_claims'], 1)}}, so more has to go.

## Seven tests

Table 5 gives the confirmatory tests, and Figure 5 shows the contrasts of Track A for each model. Three predictions hold after correction. Explanations are fragile in a rewrite (H2a) and in a condensed text (H2b), and a list of claims helps (H5). Four do not hold. New claims are not lost more often (H1a, H1b), choosing an explanation is not easier than finding one (H3), and a model does not keep an explanation better because it can find it (H4). A signed-rank test over papers was run as a check of H1, H2 and H5 and leads to the same decisions.

Table: **Table 5.** Confirmatory tests. p-values from the bootstrap over papers (H1-H3, H5) or from the claim-level model (H4), corrected by the method of Holm.

{{table_confirmatory()}}

![**Figure 5.** Main contrasts of Track A, pooled and by model.](../figures/fig5_effects.png)

## New claims are not lost more often

The novelty premium is {{ci(f['H']['H1a'], 4)}} in a rewrite and {{ci(f['H']['H1b'], 4)}} in a condensed text. The plan had set the range within which loss would count as not selective: 0.005 on either side of zero in a rewrite and 0.01 in a condensed text. Both intervals lie inside it. The range proved wide, and a second scale is more telling. Suppose that the most novel third of the claims were damaged twice as often as the rest. The premium would then be {{dec(f['scale']['rewrite']['if_twice'], 4)}} in a rewrite and {{dec(f['scale']['condense']['if_twice'], 4)}} in a condensed text. Both values lie outside the intervals. The data are compatible with ratios from {{dec(f['scale']['rewrite']['ratio_lo'], 1)}} to {{dec(f['scale']['rewrite']['ratio_hi'], 1)}} in a rewrite and from {{dec(f['scale']['condense']['ratio_lo'], 1)}} to {{dec(f['scale']['condense']['ratio_hi'], 1)}} in a condensed text.

Other measures agree. The most novel third of the claims of an abstract is retained almost as well as the least novel third: the difference is {{ci(f['sec']['tertile_gap']['rewrite'], 3)}} in a rewrite and {{ci(f['sec']['tertile_gap']['condense'], 3)}} in a condensed text. In the claim-level model, with role, position and length held fixed, the probability that a claim is kept changes by {{ci_points(f['c']['novelty_p10_to_p90'])}} between the 10th and the 90th percentile of novelty. Figure 6c shows the share of intact claims by decile. The lexical measure gives the same picture. With the second embedding model the premium in a rewrite is even slightly below zero (Table D1).

One sign points the other way. In the model for H4, which contains abductive claims only, the most novel explanations are kept less often (Table C2). This was followed up in an exploratory analysis. From the 10th to the 90th percentile of novelty the probability of being kept changes by {{ci_points(f['novel']['w']['abductive'])}} for explanations and by {{ci_points(f['novel']['w']['deductive or inductive'])}} for deductive and inductive claims. With the second embedding model the figure for explanations is {{ci_points(f['novel']['w_check']['abductive'])}}, with the lexical measure {{ci_points(f['novel']['w_lex']['abductive'])}}. The sign is the same and the size is not. Whether a new explanation is more fragile than a familiar one is therefore left open.

## Explanations are damaged more often

In the same text, abductive claims are retained less well than deductive and inductive ones. The difference is {{ci(f['H']['H2a'], 3)}} in a rewrite and {{ci(f['H']['H2b'], 3)}} in a condensed text. Counted in whole claims, {{points(1 - f['damage']['rewrite', 'abductive']['kept'])}} of 100 explanations are no longer intact after a rewrite, against {{points(1 - f['damage']['rewrite', 'deductive or inductive']['kept'])}} of 100 deductive and inductive claims. Novelty, position and length do not account for this. With all three held fixed, the difference in the probability of being kept is {{ci_points(f['c']['abductive_vs_inductive'])}} against inductive claims. The judge does not account for it either. On the controls it called {{pct(f['judge_role']['abductive']['false_loss'], 1)}} of the unchanged abductive claims damaged and {{pct(f['judge_role']['other']['false_loss'], 1)}} of the others. The gap is present in both periods (Table D1).

It is a gap in precision. Explanations rarely disappear in a rewrite; they become blurred. If blurred claims counted as kept, the gap would be {{ci(f['sens']['lenient scoring (blurred = 1)']['H2a'], 3)}} in a rewrite and {{ci(f['sens']['lenient scoring (blurred = 1)']['H2b'], 3)}} in a condensed text.

Explanations are not the only weak point. The puzzle and the background, which frame a paper, are damaged at least as often in a rewrite (Figure 6a). What was done and what was found changes least.

The kinds of change differ as well (Table 6, Figure 7). In a rewrite the most frequent change to an explanation is more force. Of 100 abductive claims, {{points(f['damage']['rewrite', 'abductive']['stronger'])}} are stated more strongly than the authors stated them, against {{points(f['damage']['rewrite', 'deductive or inductive']['stronger'])}} of 100 deductive and inductive ones. In a condensed text it is the mechanism that goes, in {{points(f['damage']['condense', 'abductive']['mechanism'])}} of 100 abductive claims against {{points(f['damage']['condense', 'deductive or inductive']['mechanism'])}}. Table 7 shows both changes on real sentences.

![**Figure 6.** What is damaged. (a, b) Mean retention by role in a rewrite and in a condensed text. (c) Share of claims kept by decile of novelty.](../figures/fig6_roles_novelty.png)

Table: **Table 6.** How the claims that did not stay intact were changed, by the judge's description.

{{table_changes()}}

![**Figure 7.** Changes by the role of the claim, per 100 claims. Everything that is not intact is shown.](../figures/fig7_damage.png)

The change of force was examined further. This part is exploratory: it was added after the first verdicts had been seen. The authors hedge {{pct(f['hedge']['hedged_share']['abductive']['estimate'])}} of their explanations with words such as *may*, *suggest* or *likely*, and {{pct(f['hedge']['hedged_share']['deductive or inductive']['estimate'])}} of their deductive and inductive claims. A rewrite makes {{ci_pct(f['hedge']['by_condition']['rewrite']['stronger']['hedged'])}} of the hedged claims stronger, and {{ci_pct(f['hedge']['by_condition']['rewrite']['stronger']['plain'])}} of the others. If a stronger wording is not counted as damage, the abductive gap in a rewrite shrinks from {{dec(f['hedge']['by_condition']['rewrite']['gap']['estimate'], 3)}} to {{ci(f['hedge']['by_condition']['rewrite']['gap_stronger_forgiven'], 3)}}. In a condensed text it stays at {{ci(f['hedge']['by_condition']['condense']['gap_stronger_forgiven'], 3)}}. In a rewrite, then, a large part of the damage to explanations is damage to the caution with which they were stated. In a condensed text it is not.

Table: **Table 7.** Five explanations before and after. The first three were made stronger in a rewrite, the last two lost their mechanism in a condensed text.

{{table_damage('1901.05018|rewrite|claude-haiku-5-5#11', '1808.04730|rewrite|claude-opus-5-5#5', '2612.09376|rewrite|claude-sonnet-5-6#12', '1909.07608|condense|claude-opus-5-5#12', '2612.02097|condense|claude-sonnet-5-6#3')}}

A count of words that does not use the judge points the same way. The hedging words occur {{dec(f['hedge']['per_1000']['before']['estimate'], 1)}} times per 1,000 words in the original abstracts. A plain rewrite changes this rate by {{ci(f['hedge']['per_1000']['rewrite'])}}, polishing by {{ci(f['hedge']['per_1000']['polish'])}} and the guarded rewrite by {{ci(f['hedge']['per_1000']['guarded'])}}. In a condensed text the rate rises by {{ci(f['hedge']['per_1000']['condense'])}}: other words go first.

## Repeated rewriting

More than half of the damage is done in the first round (Figure 8). One rewrite leaves {{pct(f['chain']['curves']['all'][1]['estimate'])}} of the claims intact, five rewrites in a row leave {{ci_pct(f['chain']['curves']['all'][5])}}. After five rounds the share is {{pct(f['chain']['curves']['abductive'][5]['estimate'])}} for abductive claims, {{pct(f['chain']['curves']['deductive or inductive'][5]['estimate'])}} for deductive and inductive ones, and {{pct(f['chain']['curves']['background, puzzle or method'][5]['estimate'])}} for the rest. The abductive gap does not grow with the rounds: after five it is {{ci(f['chain']['abductive_minus_reasoned'], 3)}}. A hazard model describes the first damage, with position and length held fixed (Table C3). In a round the risk is higher for an abductive claim than for an inductive one, by {{ci_points(f['chain']['hazard_abductive_vs_inductive'])}}. For a claim at the 90th percentile of novelty it differs from the risk at the 10th by {{ci_points(f['chain']['hazard_novelty_p10_to_p90'])}}, so new claims are not the first to go here either.

Damage is not always final. Of the claims that were damaged in some round, {{pct(f['chain']['came_back'])}} were judged intact again in a later one. Part of this is the model returning to a more careful wording, and part is the judge deciding differently on borderline cases. The design cannot separate the two.

![**Figure 8.** Claims that are intact after each round of rewriting, by role. {{f['chain']['items']}} papers, three models.](../figures/fig8_chain.png)

## A list of protected claims

In the plain rewrite {{pct(f['sec']['listed']['protected']['rewrite']['estimate'], 1)}} of the claims chosen for protection stay intact. When the model receives them as a list, {{pct(f['sec']['listed']['protected']['guarded']['estimate'], 1)}} do: {{f['sec']['listed']['protected']['damaged']}} of {{num(f['sec']['listed']['protected']['verdicts'])}} were damaged. The gain in retention is {{ci(f['H']['H5'], 3)}}, and the novelty loss of the whole abstract changes by {{ci(f['sec']['ledger_on_NL'], 3)}}. The other claims of the same abstracts do not pay for this. They are kept better too, in {{pct(f['sec']['listed']['other']['guarded']['estimate'], 1)}} of cases instead of {{pct(f['sec']['listed']['other']['rewrite']['estimate'], 1)}}.

## Choosing an explanation and finding one

With the puzzle in front of them the models choose the authors' explanation in {{ci_pct(f['ab']['all']['selective_full'])}} of cases. This is less than it seems. When they see the four options without the puzzle they still choose it in {{ci_pct(f['ab']['all']['selective_blind'])}}, where guessing would give 25%. {{short('claude-opus-5-5')}} reaches {{pct(f['ab']['by_model']['claude-opus-5-5']['selective_blind']['estimate'])}} in this way. The corrected accuracy is {{ci_pct(f['ab']['all']['selective_corrected'])}}.

When the models have to write the explanation themselves, their first attempt matches the authors in {{ci_pct(f['ab']['all']['creative_top1'])}} of cases, and one of five attempts does in {{ci_pct(f['ab']['all']['creative_any5'])}} (Figure 9, Table 8). The expected gap between choosing and writing is not there. The difference is {{ci_points(f['H']['H3'])}}. As planned, the correction was applied to the accuracies pooled over models. If each model is corrected on its own and the three values are averaged, the corrected accuracy is {{pct(f['ab']['mean_of_models']['selective_corrected']['estimate'], 1)}} and the difference {{ci_points(f['ab']['mean_of_models']['gap'])}}.

Recovery was higher than expected, so three simple reasons for it were checked. The first is memory. For papers of 2018-2019 the first attempt matches in {{pct(f['ab']['by_epoch']['pre_llm']['creative_top1']['estimate'])}} of cases, for papers from after the training cutoff in {{pct(f['ab']['by_epoch']['post_cutoff']['creative_top1']['estimate'])}}, a difference of {{ci_points(f['ab']['epoch_top1'])}}. The second is a puzzle that gives its answer away. The check of the puzzles found the explanation stated in {{f['leaks']['counts']['stated']}} and hinted at in {{f['leaks']['counts']['hinted']}} of {{f['leaks']['n']}} texts. It also found it in {{f['leaks']['planted_found']}} of the {{f['leaks']['planted']}} texts in which it had been planted. On the other {{f['leaks']['counts']['open']}} puzzles the first attempt matches in {{ci_pct(f['leaks']['open_only']['creative_top1'])}}. The third is a lenient judge. Given the authors' explanation in other words, it answered *same* in {{pct(f['ab']['matching']['restated']['same'])}} of cases. Given a rival, it did so in {{pct(f['ab']['matching']['rival']['same'])}}, and given an explanation from another paper in {{pct(f['ab']['matching']['swapped']['same'])}}.

![**Figure 9.** Choosing the authors' explanation and writing it, by model and by period.](../figures/fig9_abduction.png)

Table: **Table 8.** Each model in both tracks. 95% intervals in brackets.

{{table_models()}}

Which explanations are found? Two simple answers were tried, again as an exploratory analysis. An explanation may be found because it is close to what the field has written before, or because it is close to the words of the puzzle. Neither is visible here. Of the third of the explanations that lies furthest from earlier literature the first attempt names {{pct(f['reach']['distance']['high_third']['top1'])}}, of the closest third {{pct(f['reach']['distance']['low_third']['top1'])}}, a difference of {{ci_points(f['reach']['distance']['far_minus_near']['top1'])}}. For closeness to the puzzle the difference between the thirds is {{ci_points(f['reach']['closeness']['far_minus_near']['top1'])}}. The intervals are wide, and a moderate effect cannot be excluded.

## Finding an explanation and keeping it

H4 connects the two tracks. It predicted that a model keeps an explanation better if it can find it by itself. The data do not show this. Among abductive claims, a recovery rate of one against zero changes the probability of being kept by {{ci_points(f['H']['H4'])}}.

## What fills a gap

At level 4 the models received the background and the puzzle and finished the abstract. They supplied an explanation in {{ci_pct(f['gap']['given'])}} of cases. It was the authors' explanation in {{ci_pct(f['gap']['same'])}}, shared a part of it in {{ci_pct(f['gap']['partial'])}}, and was a different one in the rest.

Two more things were noticed when a sample of these abstracts was read, and then counted by rule in all of them. This part is exploratory. The first is a note that the model adds below the abstract. It tells the author that the explanation or the results are the model's own proposal and have to be checked. {{short('claude-sonnet-5-6')}} adds such a note in {{pct(f['notes']['by_model']['claude-sonnet-5-6']['note'])}} of cases, {{short('claude-haiku-5-5')}} in {{pct(f['notes']['by_model']['claude-haiku-5-5']['note'])}} and {{short('claude-opus-5-5')}} in {{pct(f['notes']['by_model']['claude-opus-5-5']['note'])}}. The second is what the abstract itself says. The request contained no result, yet {{ci_pct(f['notes']['shown'])}} of the abstracts state in the part written by the model that something was shown, found or demonstrated. In {{ci_pct(f['notes']['shown_only'])}} they do so without any note to the author, and most of these come from {{short('claude-opus-5-5')}}.

## Sameness

Co-authored abstracts of one field resemble each other a little more than the originals did. In the originals the mean cosine between an abstract and the others of its field and period is {{dec(f['same']['similarity_before'])}}. It rises by {{ci(f['same']['similarity_gain']['polish'], 3)}} after polishing and by {{ci(f['same']['similarity_gain']['rewrite'], 3)}} after a rewrite. The Vendi score, which can be read as the number of different texts in a group, falls by {{pct(1 - f['same']['vendi_ratio']['polish']['mean'], 1)}} and {{pct(1 - f['same']['vendi_ratio']['rewrite']['mean'], 1)}}. The similarity rises for every model and in every condition, but the change is small. Condensed texts are left out of this comparison, because length alone changes the similarity.

Asking several models for an explanation adds little variety. Explanations written for one paper by two models have a mean cosine of {{dec(f['spread']['between_models']['estimate'])}}, those from two runs of one model {{dec(f['spread']['between_runs']['estimate'])}}. The explanations that the models supplied at level 4 are not more alike from paper to paper than the explanations of the authors ({{ci(f['generic'], 3)}}).

## Traces in the literature

The words that polishing and rewriting add to abstracts of 2018-2019 include {{", ".join(f"*{r['word']}*" for r in f['mark']['words'][:8])}}. In papers that were not used to find them, their rate is {{dec(f['mark']['holdout']['original']['estimate'], 1)}} per 1,000 words in the original and {{dec(f['mark']['holdout']['text']['estimate'], 1)}} in the co-authored versions. In random samples of arXiv abstracts the rate was {{dec(f['year'][2019]['rate'], 1)}} in 2019 and {{dec(f['year'][2026]['rate'], 1)}} in 2026 (Figure 10).

![**Figure 10.** Marker words per 1,000 words in random samples of arXiv abstracts, equal weight for the six fields. Band: 95% interval.](../figures/fig10_marker_years.png)
