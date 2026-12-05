# EFFACE, in plain language

*A non-technical introduction to the title and abstract of
[Efface: The Removal–Preservation Frontier of SynthID-Text](paper/). No computer-science or
research background required. The formal abstract is in [`README.md`](README.md) and
[`paper/`](paper/).*

---

## The short version

A watermark in AI-generated text is a faint statistical bias in *word choice*. Any rewrite strong
enough to erase it also damages meaning. This paper maps, under a fixed meaning budget, exactly how
much watermark you can erase — and by which recipe, up to three steps.

Everything below builds up to that sentence one idea at a time.

---

## 1. A language model writes by picking words with probabilities

An AI language model does not look up whole sentences. At every step it produces a probability
distribution over the possible next words (strictly, "tokens") and draws one at random, then repeats.
Two runs on the same prompt give different text because the draws differ.

Keep this fact in mind: **the model's randomness is the raw material** for everything that follows.

## 2. So "proving text came from an AI" can be done two ways

- **Metadata** — attach a label to the file. Trivially stripped by copy-paste.
- **Or hide the proof inside the word choices themselves.** That is the second idea.

## 3. A watermark is rigged randomness with a secret key

SynthID-Text — the scheme Google ships with Gemini — slightly nudges the probability distribution at
each step using a secret key: one secret subset of words becomes a little more likely. The output
reads normally, but its word choices carry a faint statistical bias.

To check a text you need the key: you recompute what the bias should have looked like and measure
whether the text actually shows it. Detection is therefore **a statistical test**, not a lookup — it
returns something like "this is very unlikely to be chance." Two consequences:

- The mark is spread thinly over every word: "a mark is a statistical property of the whole passage."
  A single sentence carries little evidence.
- Removal is **not yes/no, it is a matter of degree** — and any statistical test has a
  false-positive rate, i.e. a threshold where you decide "marked" vs "not." Removing a mark means
  pushing the text below that threshold.

## 4. The removal side: transformations that rewrite word choices

Paraphrasing, translating into another language and back ("back-translation"), swapping synonyms, or
regenerating the text with a different model. All of them replace the original word choices — which
is exactly what erases the signal — but they also change meaning, tone, and specificity. The damage
compounds when you stack several of them.

## 5. The preservation side: a "meaning survived" score with a floor

You cannot say "this attack is best" unless you cap the damage. So you measure preservation with
automated scorers (BERTScore, COMET — they compare original against attacked text and output a
similarity in 0–1), combine them into a single score, and fix a **floor** in advance. Any attack that
drops below the floor is disqualified, however well it erases the mark.

That floor is the "Preservation" in the title. It is also what makes the question well posed: without
it, the strongest attack is simply the most destructive one.

## 6. The actual research question: a constrained search

Given that floor, **which transformation — or which ordered sequence of up to three — erases the
most watermark?**

Order matters: paraphrase-then-translate is a different document from translate-then-paraphrase. So
the paper searches over ordered sequences, scoring each by the fraction of documents whose mark is no
longer detectable, subject to "meaning at or above the floor." The set of best achievable trade-offs
is the **frontier**.

That is the title decoded: *Efface* (erase) — where is the boundary between erasing the mark and
preserving the meaning, for this particular watermark scheme?

## 7. The research vocabulary in the abstract

Short glossary for the methodology sentences:

| Term in the abstract | What it means |
| --- | --- |
| **Held-out split** | Choices are tuned on one set of documents; results are reported on a separate, untouched set, so you are not grading your own homework. |
| **Same-config detector under the generating key** | The detector is run in exactly the configuration, and with the key, the text was actually generated with — the strongest, fairest test of the mark. |
| **Corpus-level true-positive rate at a 1% false-positive rate** | Rather than judging each document alone: if a detector were tuned to falsely accuse only 1% of innocent text, how much marked text would it catch across a whole corpus? |
| **Clusters every interval by prompt** | Uncertainty ranges are computed so that several texts from the same prompt are not miscounted as several independent pieces of evidence. |
| **Audits the chains the search skips** | Checks what the search discarded, to make sure the "winner" is not an artifact of how the search was run. |
| **Reproduce and extend** | Code and data are released so others can rerun the study and build on it. |

## 8. Lexicon

Field words used in this document and in the linked files. Entries run in alphabetical order. §7
defines the exact phrases of the abstract.

| Term | What it means |
| --- | --- |
| **Ablation** | A test that switches off one part of a setup, to show what that part caused. Here: swap the attacker model, then check that the ranking survives. |
| **Adaptive attacker** | An attack that tunes itself against the detector's score, so it needs a query loop on that detector. This study runs fixed tactics instead, because most users hold neither the key nor the detector. |
| **Alpha (α)** | The cutoff the detector uses to call a text marked. At α = 0.05, unmarked text sets off the detector 5% of the time by chance. So α fixes how often the test may wrongly flag clean text. |
| **Attack** | Any rewrite that tries to erase the mark. Attacks are not hacks here. They measure how strong the watermark is. |
| **Baseline** | The result you compare against. Here: the watermarked text with no attack, and the single-step attacks. |
| **Bootstrap** | A way to estimate uncertainty. Repeat the measurement on many resampled copies of the data. The spread of those results gives the confidence interval. |
| **Confidence interval** | The range where the true value probably sits. A range shows the uncertainty. A single number hides it. |
| **Decoding** | How the model picks each word from the probabilities: take the most likely one, or draw at random. Sampling is what makes a watermark possible. |
| **Detector** | The function that scores a text for the mark. It returns a number. A threshold converts that number to a decision. |
| **Document-level Wilson interval** | A textbook error bar that treats each document as independent evidence. It is narrower than the clustered interval, so it looks more precise than the data allows. The paper reports it beside the clustered one. |
| **False positive rate (FPR)** | The share of unmarked texts that the detector wrongly calls marked. The paper sets it at 1%, so every attack gets the same caution level. |
| **Generating key** | The secret key that produced a given text. Scoring that text under its own key is the strictest test of the mark. A weaker test accepts "no key finds it", and that overstates removal. |
| **Ground truth** | The answer you know is right. Here: which texts were really generated with the mark. |
| **Hyperparameter** | A setting you fix before a run, such as the number of chains to test. The search reports results. It does not choose these settings. |
| **Logits** | The raw scores the model gives each candidate word, before the scores become probabilities. |
| **Metric** | A number that measures one property, such as BERTScore for meaning. No single metric is the whole truth, so the paper reports several. |
| **Model snapshot** | A saved version of a model, named by its revision. The study records one version for every model, so a rerun starts from the same weights. |
| **Null level** | The score you expect when no mark exists. An attack succeeds when it brings the text back down to this level. |
| **p-value** | The chance of a score this high if no mark existed. A small p-value is strong evidence of a mark. |
| **Parametric null** | The "no mark" baseline computed from a formula. The formula uses a normal approximation, not a small set of clean texts. A formula gives a stable threshold. A handful of clean texts does not. |
| **Prompt** | The input text or instruction that the model completes. Here, the paper groups texts by prompt. |
| **Prompt-clustered bootstrap** | A bootstrap that resamples prompts, not documents. Texts from one prompt are correlated, so counting each as independent would make the error bar too narrow. The 95% interval spans the middle 95% of the resampled results. |
| **Removal rate** | The share of attacked, marked texts that the detector no longer flags. A high rate means the attack broke the mark. |
| **Seed** | A number that fixes the random draws of a run, so the run repeats. Local attacks repeat. Model attacks may not. |
| **Split** | A division of the data into parts. One part tunes the choices, and another part reports the results. |
| **Temperature** | A sampling setting that controls how adventurous the word choice is. Low temperature gives predictable text. High temperature gives variety. |
| **Token** | The unit the model reads and writes: often a word piece, not a whole word. The **tokenizer** splits text into tokens. |
| **True positive rate (TPR)** | The share of marked texts that the detector correctly calls marked. The paper reports it at a fixed false-positive rate. |
| **z-score** | How many standard deviations a value sits from the mean. Detectors often report the mark as a z-score. |

---

## Where to go next

- [`README.md`](README.md) — the formal abstract, status, and how to run the code.
- [`paper/`](paper/) — the paper source and compiled PDF.
- [`docs/attack-catalogue.md`](docs/attack-catalogue.md) — the thirteen removal tactics, one by one.
- [`PREREGISTRATION.md`](PREREGISTRATION.md) — the analysis protocol, frozen before the runs.
