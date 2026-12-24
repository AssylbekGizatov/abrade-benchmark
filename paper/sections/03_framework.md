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
