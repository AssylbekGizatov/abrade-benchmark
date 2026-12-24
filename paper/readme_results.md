{{f['items']}} papers, {{num(f['claims'])}} claims, {{num(f['verdicts'])}} verdicts, three models. Verdicts come from {{model(f['judge_name'])}}, not from people.

* New claims are not lost more often than familiar ones.
* Explanations are damaged more often than deductive and inductive results, {{dec(100 * (1 - f['damage']['rewrite', 'abductive']['kept']), 1)}} against {{dec(100 * (1 - f['damage']['rewrite', 'deductive or inductive']['kept']), 1)}} of 100 in a rewrite. The most frequent change is that they are stated with more certainty than the authors used.
* The models name the authors' explanation at the first attempt in {{pct(f['ab']['all']['creative_top1']['estimate'])}} of cases. A model that can find an explanation does not keep it better.
* A list of three protected claims raises the share of them that stays intact from {{pct(f['sec']['listed']['protected']['rewrite']['estimate'])}} to {{pct(f['sec']['listed']['protected']['guarded']['estimate'], 1)}}.

What happened to the claims, by request (95% intervals in brackets):

{{table_loss()}}

The seven tests that were fixed in advance:

{{table_confirmatory()}}

![What happened to the claims](figures/fig4_verdicts.png)
