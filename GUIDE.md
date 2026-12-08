# GUIDE

This file is the one explanation of Efface. Part 1 needs no research background. It covers the title and the abstract. Part 2 follows `paper/main.pdf` chapter by chapter. The lexicon at the end lists field words in alphabetical order.

A **Read more...** line in Part 2 points at an outside source. Open the PDF when you need a table, a figure, or a proof step.

## Part 1. Plain language

### The short version

A watermark in generated text is a faint bias in word choice. A rewrite strong enough to remove it also changes meaning. This paper maps how much of the mark you can remove under a fixed meaning budget. It also asks which recipe removes the most, in at most three steps.

### 1. A model writes by picking words

A language model does not look up whole sentences. At each step it builds a probability over the next tokens and draws one. It then repeats. A **token** is the unit the model writes. It is often a word or part of a word. Two runs on the same prompt differ because the draws differ. That randomness is the raw material for the watermark.

### 2. Two ways to show that text came from a model

- **Metadata.** A label sits on the file. Copy and paste drop the label.
- **A mark in the wording.** The proof sits inside the word choices.

### 3. A watermark is biased randomness plus a secret key

**SynthID-Text** is the scheme Google ships with Gemini. At each step a secret key nudges the probabilities. One secret subset of words becomes a little more likely. The text reads normally. The word choices still carry a faint bias.

A check needs the key. You recompute the bias the key should have left. You then measure whether the text shows it. Detection is a statistical test. A small result means the pattern is unlikely to be chance.

Two consequences follow.

- The mark is spread thin across the whole passage. One sentence carries little evidence.
- Removal is a matter of degree. The test has a **false-positive rate**. That rate is the share of unmarked text the test calls marked. You pick a threshold and call the text marked or not. Removal means the text no longer crosses that threshold.

### 4. Removal rewrites the word choices

Paraphrase, a round trip through another language, synonym swaps, and a fresh generation all replace the original word choices. That replacement is what removes the signal. The same replacement changes meaning, tone, and detail. Several steps in a row compound the change.

**Back-translation** is the round trip through another language and back.

### 5. Preservation is a meaning score with a floor

You cannot call an attack best unless you cap the damage. **BERTScore** and **COMET** compare the original with the attacked text. Each returns a similarity from 0 to 1. The paper averages them into one score, **S**. It sets a **floor** before the search. The floor binds the average S, not each document. A chain can clear the average and still damage some documents. The paper reports that share.

The floor is the "Preservation" in the title. Without it, the strongest attack is the one that damages the text most.

### 6. The question is a constrained search

Given that floor, which single rewrite removes the most mark? Or which ordered sequence of at most three?

Order matters. Paraphrase then translation is a different document from translation then paraphrase. The paper searches those ordered sequences. It scores each one by the fraction of documents whose mark the detector no longer calls. Average meaning must stay at or above the floor. The set of best trade-offs is the **frontier**.

**Efface** is the name of this study. The title asks where the boundary sits between a removed mark and surviving meaning, for this watermark scheme.

### 7. Words in the abstract

| Term in the abstract | What it means |
| --- | --- |
| **Held-out split** | Choices are tuned on one set of documents. Results use a separate set. The reported number was not used to pick the chain. |
| **Same-config detector under the generating key** | The detector uses the same settings and the same key that wrote the text. That is the test this study runs. |
| **Corpus-level true-positive rate at a 1% false-positive rate** | Judge the whole corpus. If only 1% of unmarked text may be called marked, how much marked text does the detector still catch? |
| **Clusters every interval by prompt** | Uncertainty ranges resample prompts. Texts from one prompt are not several independent trials. |
| **Audits the chains the search skips** | The study also runs some discarded chains. The winner should not be only an artifact of the search rules. |
| **Reproduce and extend** | The catalogue, the search, and the harness are released. Others can rerun the study and build on it. |

## Part 2. The paper, chapter by chapter

Part 1 defined the watermark, the token, the floor, and the frontier. This part follows the PDF.

## Abstract

Schemes in the **SynthID-Text** class hide the mark in token choice. Prior papers test one rewrite at a time. They rarely say what that rewrite costs in meaning.

This paper asks one joint question. Fix a floor on meaning. Which single rewrite, or which ordered chain of at most three, strips the mark most often?

A **chain** is an ordered list of rewrites. Order matters. Paraphrase then translation is a different text from translation then paraphrase.

On held-out prompts, two-step chains strip 0.88 to 0.92 of the marks. The mean meaning score stays between 0.81 and 0.86. The floor binds the mean, not each document. On generator G1, 0.315 of documents fall under the 0.80 target. The interval is 0.275 to 0.354.

A later check repeats four chosen cells on two more watermark schemes. In those three arms, removal does not fall as the chain gets longer. The step from one tactic to two is clear in one arm and weak in a second. The rank over three cells is a direction, not a formal order test.

**Read more...** [SynthID-Text, Nature 2024](https://doi.org/10.1038/s41586-024-08025-4)

## 1. Introduction

Labs now ship provenance marks on model text. Google ships SynthID-Text with Gemini. Anthropic uses a variant on Claude. OpenAI ships textGrain, a different design. SpaceXAI documents SynthID-Text marks on Grok API text.

The mark is spread thin across every token. A comma fix barely touches it. A real strip must replace many word choices. Each replacement can change meaning, tone, or detail. Several rewrites in a row compound that cost.

Older studies each cover one slice. None searches chains. None picks the best chain under a stated meaning budget.

The paper treats removal as a constrained search. Maximise the share of documents whose mark the detector no longer calls. Keep the mean meaning score at or above a fixed floor. Without the floor, the winner is the rewrite that destroys the text.

### Contributions

1. A catalogue of thirteen rows. Twelve removal tactics sit in four families. One row is a control.
2. A three-pass search over ordered chains of length at most three.
3. A measured frontier on 956 held-out documents, two generators, and four domains.

A **frontier** is the set of chains that are best on the two axes at once. One axis is removal. The other is preserved meaning. A chain inside the cloud is worse on both axes than some chain on the edge.

### Findings, in one place

These numbers are the held-out report. The single-tactic tables later in the PDF are a smaller search subset. Do not mix the two.

On G1, the best single is instruction paraphrase. It removes 0.809 at meaning score S = 0.834. The best pair adds synonym substitution at intensity 0.4. It removes 0.878 at S = 0.812. The paired gain is 0.067, with interval 0.029 to 0.104. The best triple removes 0.838 at S = 0.814. The change from the pair is −0.036, interval −0.078 to +0.004. No gain at depth 3 is detected.

On G2, the best single removes 0.867 at S = 0.888. The pair chosen on the search split removes 0.917 at S = 0.858. The paired gain is 0.050, interval 0.008 to 0.092. The best triple removes 0.892 at S = 0.864. The change from the pair is −0.025, interval −0.062 to +0.013. Again, no gain at the third step.

The highest G2 pair on the held-out split is document rewrite plus discourse paraphrase. It removes 0.925. That is 0.008 above the selected pair. The gap is below the smallest difference the study treats as real.

A second attacker copies the G2 order. On G1 it breaks the meaning floor.

**Read more...** [Kirchenbauer and others, green-list watermark, 2023](https://arxiv.org/abs/2301.10226)

**Read more...** [Anthropic on Claude's text watermark](https://www.anthropic.com/news/claude-text-watermark)

## 2. Related work

### How these watermarks work

A **green-list** scheme splits the vocabulary at each step with a secret key. It then prefers the green tokens. Detection counts green tokens and compares them with unmarked text.

SynthID-Text generalises that idea with **tournament sampling**. Several candidate tokens compete. The key biases who wins. The detector later reads the token sequence alone.

**Exponential** and **Gumbel** schemes put the key in the sampler noise. **Distortion-free** schemes sample from the original distribution and still leave a detectable link.

This study targets the SynthID-Text class because it is deployed, because Google publishes a sampler, and because the test is specified. The code that runs is MarkLLM's research copy, not Google's production detector.

**Read more...** [Kuditipudi and others, distortion-free watermarks](https://arxiv.org/abs/2307.15593)

**Read more...** [Christ, Gunn, and Zamir, undetectable watermarks](https://arxiv.org/abs/2306.09194)

**Read more...** [MarkLLM toolkit](https://arxiv.org/abs/2405.10051)

### What people already tried

**Paraphrase** rewrites the words and keeps the claims. Machine paraphrase weakens short marks. The mark can return as the text grows. Human rewriting is stronger. DIPPER is a large paraphraser that can evade several detectors and stay close in meaning.

**Token substitution** swaps some words for synonyms. **Masked-LM infilling** hides some positions and fills them with a model that predicts missing words. **Regeneration** asks a model to write the passage again.

A theory paper known as "Watermarks in the Sand" shows a limit. If the mark occupies a small share of good answers, a walker with a quality oracle can reach an unmarked answer. That walker needs the oracle and many steps. A study that ignores meaning is partly measuring that oracle.

Other work steals a scheme and then forges or strips marks. A blog study reports that DIPPER-11B strips SynthID-Text in over 90% of long samples that stay good paraphrases. The same paraphraser strips far less of two red-green baselines. The scheme, not paraphrase in general, drives that gap.

**Back-translation** translates into another language and back. The ideas often survive. The tokens are the translator's tokens. Watermark strength is not the same in every language.

**Read more...** [Reliability of watermarks, ICLR 2024](https://arxiv.org/abs/2306.04634)

**Read more...** [DIPPER](https://arxiv.org/abs/2303.13408)

**Read more...** [Can watermarks survive translation?](https://arxiv.org/abs/2402.14007)

**Read more...** [Watermarks in the Sand](https://arxiv.org/abs/2311.04378)

**Read more...** [Probing SynthID-Text, ETH SRI blog](https://www.sri.inf.ethz.ch/blog/probingsynthid)

### What this search does not run

Four families sit outside the study.

- **Adaptive paraphrasers** train against the detector. They need detector feedback. That is a different attacker.
- **Query attacks** edit each document by calling the model many times.
- **Cross-lingual summarization** shortens the text as it translates. A withdrawn preprint lacked length controls and meaning scores. The paper uses it only as a warning.
- **Copy-paste mixing** builds one document from spans of many documents. The unit of analysis stops being one prompt.

**Read more...** [Adaptive attacks against watermarks](https://arxiv.org/abs/2410.02440)

### How meaning is scored

Word-overlap scores such as BLEU are a poor proxy under paraphrase. The search uses embedding similarity and a learned translation score. Two further scores were planned and were not measured. Section 7 names them.

## 3. Problem formulation

### The loop

A **generator** G writes a document from a prompt and a **key**. The key is the secret that places the mark. A **detector** D reads a document and a key and returns a score.

The score is reported as a **p-value**. A small p-value means the text looks watermarked under that key. The paper calls the mark removed when the p-value is above α = 0.05. In words, the detector no longer has enough evidence at that level.

Each prompt is generated under three keys. The three documents share the prompt. They are repeated looks at one prompt, not three independent trials. Every interval in the paper resamples prompts, not loose documents.

Figure 1 in the PDF is the whole loop. Prompts go through the generator, then a chain, then the detector, then a keep-or-drop rule.

### Removal, two ways

The **removal rate** is the fraction of documents with p-value above 0.05 under the key that wrote them.

The **corpus operating point** is different. It is the **true-positive rate** at a 1% **false-positive rate**. A true positive is a watermarked document the detector still calls marked. A false positive is an unmarked document the detector calls marked. The threshold comes from the detector's model of unmarked text. It does not come from a small pile of unmarked samples.

The first number asks, "Does this document still carry a mark?" The second asks, "What would a detector tuned to a fixed error budget say?"

### Preservation

**S** is a meaning score between 0 and 1. It is the average of two metrics. **BERTScore** compares embeddings of the source and the rewrite. **COMET** is a learned score of whether the rewrite still says the source. The source sits on both the source side and the reference side.

The floor is τ = 0.80. A chain is allowed when mean S is at least τ − ε. The tolerance ε is 0.02, so the gate is mean S ≥ 0.78. Both numbers were fixed before the search. The floor is on the mean. A chain can pass and still ruin many single documents. The paper always reports that share.

### The objective

Pick the chain of length at most 3 with the highest expected removal, among chains whose mean S clears the gate. The floor blocks the useless answer, which is "destroy the text."

**Read more...** [BERTScore](https://arxiv.org/abs/1904.09675)

**Read more...** [COMET](https://arxiv.org/abs/2009.09025)

## 4. Attack catalogue

Thirteen rows share one interface. Each row has one intensity knob. **Intensity** is how hard the rewrite pushes. A higher intensity changes more text.

Three kinds of system run the rows. Prompted rewrites use Qwen3.6-35B-A3B. Masked fills use a local RoBERTa model. Some rows are fixed text rules. No row is trained against the detector. The "closest relative" column names a published system as a reference. That system is not the code that runs.

### Paraphrase

**Instruction paraphrase** rewrites the whole passage in one call. It tends to keep entities and numbers.

**Discourse paraphrase** may reorder, merge, or split sentences. DIPPER is the published relative. DIPPER's model is not executed.

### Back-translation

**Single-pivot back-translation** goes into French and back, with one model on both legs. Translator errors can stack.

**Multi-hop back-translation** goes through French, then German, then back to English. Again, one model does every leg.

### Token edits

These rows leave most tokens in place.

- **Synonym substitution** replaces a fraction of content words. Intensity 0.4 means about 40% of those words.
- **Random word edits** swap, insert, or drop words at seeded positions.
- **Typo and noise injection** changes characters. That changes how the text splits into tokens, and the watermark key depends on that split.
- **Masked-LM infilling** masks a seeded sample of positions and fills them. The published relative masks the most surprising tokens. This row does not.
- **Style normalisation** applies fixed rules to quotes, dashes, filler, and stock transitions.

A later full rewrite overwrites an earlier local edit. The search treats local edits as last steps, not as a prefix a rewrite then throws away.

### Regeneration

These rows replace the token stream.

**Document rewrite** prompts a full-passage rewrite. It can drift furthest from the source.

**Cross-lingual generation** translates to French, rewrites in French, and translates back. The middle step runs in a language the watermark never saw.

**Non-origin regeneration** asks a different model to restate the claims. The catalogue treats it as the high-removal, low-fidelity end. The measured singles are much weaker than that slogan. Read the results before you treat it as an upper bound.

### Control

**Unicode scrub** drops invisible characters and odd spaces. Those characters can carry a different kind of mark, one that is pasted into the text. On a sampling-time mark they should do nothing. The row exists so you can see that difference.

### Left out, again

Adaptive paraphrasers, cross-lingual summarization, and copy-paste mixing stay out. Section 2 gives the reason. Section 9 says what that omission limits.

**Read more...** [MarkMyWords](https://arxiv.org/abs/2312.00273)

**Read more...** [Self-information rewrite attacks](https://arxiv.org/abs/2505.05190)

**Read more...** [Three Bricks](https://arxiv.org/abs/2308.00113)

## 5. Searching over chains

### Why not try everything

On G1, 11 tactics are allowed, and the ordered space has 1,463 chains. On G2, all 12 tactics are allowed, and the space has 1,884 chains. If every intensity is crossed with every chain, the grid has 18,278 cells. Each cell is a full attack pass plus detection plus meaning scores. The grid is too expensive.

Along one tactic, more intensity usually means more removal and less meaning. The useful setting is the one that sits on the floor. A cell far above the floor is a milder setting of a chain you would rather push until the floor binds.

### Where decisions are made

Depth-1 and depth-2 choices use a fixed subset of the search split. The subset has 240 documents. That is 20 prompts per domain, under all three keys. This subset was a dated change to the preregistration, on 26 November 2026. It is too small to resolve a 0.05 gap in removal. Every shortlisted chain is scored again on the full search split, about 716 documents from 240 prompts.

A **search split** is the data used to choose the chain. A **held-out split** is data the search never sees. The paper puts 60% in search and 40% in held-out, by a hash of the document id. Headline numbers are held-out numbers.

The **minimum detectable difference** is 0.05 on the removal rate. A smaller gap is not treated as evidence.

### Pass 1. Intensity map

Each tactic is run at every intensity in Appendix B. The operating intensity is the level with the highest removal among levels with mean S at least 0.78. Ties prefer higher S, then the milder intensity. A tactic with no legal level is reported and not placed in a chain. The Unicode scrub is not chained.

### Pass 2. Beam of chains

A **beam** is a short list of chains the search is willing to extend. Width B = 8.

The eight slots are filled in three groups.

1. Four slots: highest removal.
2. Two slots: highest mean S among chains not yet kept. This leaves room for a later step.
3. Two slots: highest removal whose last step is from a family not already used as a last step. The families are paraphrase, back-translation, token edits, and regeneration.

A weak single can still be the last edit. Comparisons inside one depth use the same documents. Comparisons across depths are descriptive, because the allowed set changes.

### Rules that skip a chain

1. Do not extend a prefix whose mean S is below 0.78.
2. Predict the next loss by adding depth-1 losses. Skip the extension when the prediction falls below τ − 0.10, that is 0.70. The margin is wider than ε for two reasons. A second rewrite often costs less than the same rewrite on an untouched document. A later step can also restore fluency.
3. An order screen scores 57 pairs before the beam grows past depth one. A full rewrite that follows a local edit just overwrites that edit. A second full rewrite spends the floor again. A screened chain that does not beat its better length-1 prefix by 0.05 is not extended. Instruction paraphrase and discourse paraphrase sit outside this screen.
4. After a chain is measured, drop it when the extra step buys less than 0.05 removal over its best prefix.

### Pass 3. Push the shortlist

The shortlist is the five legal chains with the highest removal, plus the best single. For each chain, try the next stronger intensity on each step, first step to last. Keep the change only when mean S stays at or above 0.78 and removal rises by at least 0.05. At most one extra evaluation per step.

### Bias, intervals, stop

Choosing the best of many chains invites selection bias. The split is the guard. The chain is chosen on the search side. The number you quote is the held-out side.

Paired comparisons resample prompts 10,000 times. **Holm correction** adjusts for the fact that many pairs were compared inside one depth. It makes the bar for "this gap is real" stricter as the number of tests grows.

The search stops at depth three by design, and earlier if nothing survives the cuts. The question the third step must answer is simple. If the best pair already holds most of the removal, recommend the pair.

The preregistration of 17 November 2026 used a beam at default intensities, with the intensity sweep separate. The three passes replace that split. The floor, the 0.05 gap, the split, the primary outcome, and the decision rule did not change.

## 6. Experimental setup

### Generators

Both generators are small local models. The watermark is MarkLLM's SynthID reimplementation. Logits are available, so the sampler can bias them. **Logits** are the model's scores for the next token, before it samples.

| Row | Model | Parameters |
| --- | --- | --- |
| G1 | `facebook/opt-1.3b` | 1.3 billion |
| G2 | `HuggingFaceTB/SmolLM2-1.7B-Instruct` | 1.7 billion |

Every removal number is relative to this detector. No result comes from Google's production detector.

### Attackers

The attacker model is from a different family than the generator. Otherwise the attacker might write the generator's own mark back in. One attacker is used for a whole chain.

The search attacker is Qwen3.6-35B-A3B, served locally. Thinking mode is off, so the reply is the rewrite. After the search, the top five chains, the best single, and the control are run again with Mistral-Nemo-12B. That tests whether the ranking moves when the attacker family changes.

Masked infilling uses `roberta-large`. API spend is zero. All of this runs on one NVIDIA GB10.

### Data

Four domains, 100 prompts each, target length 400 tokens.

- News writing, self-authored, CC BY 4.0.
- Long-form question answering, self-authored, CC BY 4.0.
- Creative writing, self-authored, CC BY 4.0.
- MarkMyWords tasks, from that paper's public release.

Three keys per prompt give 1,200 documents per generator before drops. Documents under 150 tokens are dropped. A short document is easy to "strip" because the detector has little evidence. Decoding uses temperature 0.7 and top-p 0.9. The stored text is the continuation, not the prompt.

### Keys and depth

Each key is a list of 30 numbers, one per tournament layer. Depth 30 matches the public SynthID-Text default. Depth sets how much evidence each token contributes. Change the depth and every removal rate can change. The paper fixes 30 before the search.

Anthropic does not publish Claude's key length or depth. textGrain is a different construction. These results are conditional on depth 30 and on this scheme family.

### How sure the intervals are

The held-out set has about 160 prompts per generator. Near a removal rate of 0.85, the standard error is about 0.019. A 95% interval spans about 4 points. A paired contrast has a standard error near 0.020.

A **bootstrap** interval resamples the data many times and reads the spread. Here each resample draws prompts, and keeps the three keys of a drawn prompt together.

A **Wilson interval** is a document-level interval for a proportion. It is reported beside the bootstrap. It is too narrow when the three keys agree, because those documents are not independent.

The 240-document subset cannot reliably see a 0.05 gap. The full search split can, at about 80% power. **Power** is the chance the study detects a real gap of that size.

### The detector must work before any attack

Before attack tables, each generator must detect at least 80% of unattacked watermarked documents at α = 0.05. The Wilson lower bound must be at least 0.70. The check uses at least 200 documents of at least 150 tokens. A weak mark stops the sweep. You cannot claim removal of a mark the detector could not see.

The null model is adjusted on unmarked documents, at least 200 per row. A pilot found the textbook centre and variance were off. The fit is recorded with every score.

This is a **same-config oracle**. It detects the scheme it was given, under the key family it was given. It does not say what a vendor detector would report.

Compute was 55.3 hours on G1 and 48.3 hours on G2.

**Read more...** [Hugging Face, SynthID Text](https://huggingface.co/blog/synthid-text)

**Read more...** [Google's SynthID text code](https://github.com/google-deepmind/synthid-text)

## 7. Results

### Decision rule

Removal in the chain tables is the rate at α = 0.05, with a prompt-clustered 95% interval. The tables also give residual true-positive rate at a 1% false-positive rate. For the recommended G1 pair that residual rate is 0.061. For the recommended G2 pair it is 0.019. Both views say most marks are gone. The 1% rule flags fewer documents because its threshold is stricter.

S is the unweighted mean of BERTScore-F1 and COMET, each scaled to the range 0 to 1. Length ratio and edit rate are recorded. They do not enter S. BLEURT and MAUVE were planned and are not in this study. BLEURT is another learned quality score. MAUVE compares two whole sets of texts, so it has no per-document value and cannot sit in a per-document floor.

The search admits a chain at mean S ≥ 0.78. Appendix C also shows the choice at τ − 0.05 and τ + 0.05.

A calibration check fits the null on half the unmarked documents and scores the other half. The false-positive rate on that half is 0.045 on G1 and 0.018 on G2, against a nominal 5%.

### Unattacked detection

On a separate set of 300 watermarked documents, detection at α = 0.05 is 0.855 on G1 and 0.993 on G2. Both rows pass the gate. On G1 the detector starts at 0.855, not at 1. A removal rate cannot honestly be read against a perfect detector on that row.

The Unicode control removes 0.139 on the G1 search split and 0.004 on G2. That matches the share the detector already misses. The control does not strip the sampling mark.

### Single tactics

These tables are the search subset, about 80 prompts. They are not the held-out headlines in section 1.

On G1, instruction paraphrase leads at removal 0.845 and S = 0.821. Cross-lingual generation is close on removal but sits at S = 0.784, under the 0.80 floor and near the 0.78 gate. Local edits are weak. Synonym substitution removes 0.286 at a high S of 0.907. Style normalisation removes 0.143.

Document rewrite never clears the floor on G1. Its three intensities reach S = 0.747, 0.760, and 0.750. It is absent from the G1 single table for that reason.

On G2, instruction paraphrase leads at 0.908 and S = 0.885. Document rewrite is close, at 0.892 and S = 0.864. Discourse paraphrase is 0.879. Local edits are weak. Masked-LM infilling removes only 0.042. Style normalisation removes 0.004. Non-origin regeneration removes 0.117 on this subset.

### Pairs and triples, held out

G1, 476 documents, 160 prompts. The best pair is instruction paraphrase, then synonym substitution at 0.4. Removal 0.878, S = 0.812. The share of documents under τ = 0.80 is 0.315. A mean that clears the floor still leaves about a third of documents under it.

The best G1 triple is style normalisation, then masked-LM infilling at 0.3, then instruction paraphrase. Removal 0.838, S = 0.814. It does not beat the pair.

G2, 480 documents, 160 prompts. The held-out table's first row is document rewrite at 0.5, then discourse paraphrase, at removal 0.925 and S = 0.856. The search did not select it. The selected pair is cross-lingual generation, then document rewrite at 0.5. Removal 0.917, S = 0.858. The gap of 0.008 is below 0.05. The share under τ is 0.092, interval 0.065 to 0.119.

The best G2 triple is style normalisation, then non-origin regeneration, then discourse paraphrase. Removal 0.892, S = 0.864. It does not beat the pair.

### Four hypotheses, fixed in advance

| Id | Claim | Outcome |
| --- | --- | --- |
| H1 | Singles differ by more than 0.05 | Supported. The G1 range in the hypothesis table is 0.143 to 0.845. |
| H2 | Best pair beats best single by at least 0.05 | Supported on G1 (0.067). On the boundary on G2 (0.050). |
| H3 | Best triple beats its prefix by less than 0.05 | Supported. Upper ends of the intervals are 0.004 and 0.013. |
| H4 | Some pair differs from its reverse order by more than 0.05 | Not supported. The one reversed pair differs by 0.002. |

### Did the search skip a winner?

The headroom rule refused 73 extensions on G1 and none on G2. Seven G1 refusals were run, about 10% of them. One of the seven would have cleared the floor. The false-skip rate in that sample is 1/7. Measured S beat the additive prediction in all seven, by 0.05 to 0.20. The rule is conservative here. It skips some chains that were still good enough.

The beam left 20 legal pairs unextended on each row. On the search subset, the best off-beam G1 pair removes 0.836, against 0.908 for the selected pair. On G2 the gap is 0.029, below 0.05. No off-beam pair beat the selected pair. Those pairs were not re-scored on the full split.

### Second attacker

Mistral-Nemo-12B re-runs the top chains on the held-out split.

On G2, every Mistral chain stays above the floor. Rank correlation with Qwen is ρ = 0.505. No removal rate moves by more than 0.035.

On G1, rank correlation is ρ = 0.764, but every Mistral chain falls under the 0.78 gate. S lands between 0.695 and 0.723. The extra removal, up to 0.105, is bought by breaking preservation. The Qwen chains stay above 0.78.

ρ is a **rank correlation**. It asks whether the two attackers order the chains the same way. It does not ask whether the rates match.

### Transfer to two more schemes

The main study is one scheme. This subsection asks whether the frontier is about the rewrites or about that one scheme. It re-measures four cells from the G2 search. The cells are the control, the best single, the best pair, and the best triple. The prompt set is 60 prompts per domain from the search split, one key each.

| Arm | What it is | Control | Single | Pair | Triple |
| --- | --- | --- | --- | --- | --- |
| SynthID | The same family, regenerated | 0.000 | 0.891 | 0.916 | 0.916 |
| vLLM Gumbel | Gumbel-max in the serving stack | 0.004 | 0.821 | 0.892 | 0.892 |
| Mistral keyring | Vendor watermark on a hosted API | 0.000 | 0.797 | 0.984 | 0.995 |

Removal does not fall as depth grows. SynthID and vLLM flatten at the pair. The pair and the triple tie. The Mistral arm separates the single from the pair (p < 0.001). The pair-to-triple step is two documents, 189 against 191 of 192, and is not significant.

The vLLM single-to-pair step has p = 0.040. After Holm correction across the three arms, p = 0.079. It does not clear that stricter bar. The SynthID single-to-pair step has p = 0.418.

With only three ranked cells, a perfect rank correlation still has a two-sided p of 0.333. The paper reports a directional copy, not a tested ordering. Absolute rates are not comparable across arms. The schemes differ in length, decoder, and detection rule. The Mistral detector returns a yes-or-no, not a p-value. A failed detection counts as a kept mark, so those rates are lower bounds. The hosted generator sometimes stops early, so those cells hold 192 of 240 documents.

### Per domain

The same recommended chain is scored inside each domain. The PDF table prints COMET, not S. Removal on the held-out documents:

G1. Creative writing 0.900. News 0.891. Long-form QA 0.883. MarkMyWords tasks 0.880, and that domain's chain is masked-LM infilling then instruction paraphrase. The other three domains use instruction paraphrase then synonym substitution at 0.4.

G2. Creative writing 0.975. Long-form QA 0.967. News and MarkMyWords tasks 0.925 each. The winning chain is not the same in every domain. News uses single-pivot back-translation then document rewrite. Creative writing uses cross-lingual generation then document rewrite. The other two use document rewrite then discourse paraphrase.

News and question answering pin entities and facts. Creative writing leaves more room to rephrase.

## 8. Discussion

"Removed" can mean three different claims. Keep them apart.

1. **Statistical.** This detector, with this key, fails to reject the unmarked hypothesis on this document.
2. **Operational.** A detector tuned to a fixed false-positive rate no longer separates attacked text from plain text.
3. **Scheme-independent.** No detector, now or later, could recover the mark.

The third claim is not available. The Sand result says why. An attacker with a quality oracle can walk off a mark that covers only a small part of the good answers. This paper supports the first two claims only.

Composition pays at depth 2. On G1 the pair spends 0.022 of S to gain 0.067 removal. On G2 it spends 0.030 of S to gain 0.050. The third step changes removal by −0.036 and −0.025. Both intervals include zero. The practical budget stops at two tactics.

Order can matter in principle. A local edit before a full rewrite is overwritten. The same edit after the rewrite is what the detector sees. In the data, the only reversed pair that reached a shortlist differs by 0.002. The paper does not claim a general order effect. That is H4.

Published removal rates are not directly comparable. Scheme, length, threshold, and attacker all differ. The direction agrees with earlier work. Paraphrase works. Pivot round trips work. Simple token edits are weaker.

The attacker in this study can call open models and knows the scheme class. The attacker does not have the key, a vendor detector, or a way to query the detector while editing. Results do not transfer on their own to an attacker who has those.

## 9. Limitations and ethics

The oracle uses the same scheme settings and key family as generation. A vendor detector may use a different test, a longer span, or a search over stored generations. Do not read these numbers as "the text is watermark-free."

The detector is MarkLLM's copy. It has its own keying. It is not Google's production detector. No vendor text detector was available for the Gemini API in the sources the paper cites.

The generators are 1.3B and 1.7B parameters. The attackers are 12B to 35B. No published attack system runs. No generator at deployment scale runs. A larger generator puts more evidence in each document, which helps the detector. A stronger rewriter helps the attacker. The frontier can move either way.

The main measurement is one scheme family at depth 30. Section 7 adds a Gumbel arm and a Mistral arm. Three arms do not establish a result for the whole family. textGrain uses a different construction. It ties the next-token distribution to keyed randomness through an optimal-transport problem and an entropy budget. No removal rate here transfers to textGrain. The tactic classes may still be the ones that work, because they replace the tokens the detector scores. The rates should not be copied across.

BERTScore and COMET miss some factual errors. They can reward a rewrite that keeps the first sentence and changes the rest. There is no human rating study. A reader who cares about a changed number should read the per-document scores in the artifact, not S alone.

The G1 recommendation clears the mean floor by 0.012 and still puts 31.5% of documents under 0.80. Length is part of the same gap. A shorter text gives the detector less evidence. The composite may not penalise that enough. Median length is 397 tokens on G1 and 400 on G2. A rate at about 400 tokens does not transfer to a paragraph.

The evaluation is English, with pivots chosen for translation quality. A chain that works in English can behave differently when the source is not English.

The removal targets are model-generated documents. Prompts are self-authored or public benchmark tasks. No third-party document is attacked. The paper reports which tactic class is cheapest to defend against, and where the frontier turns. The author also maintains a separate tool, `watermarks-remover`, that strips provenance marks from content its users own. This study reuses that tool's strategy parser and statistics code. The tool is a competing interest. It is not part of this artifact.

**Read more...** [textGrain technical report](https://cdn.openai.com/pdf/e9508624-d767-41b6-a26d-e34ca798ada6/textgrain-entropy-calibrated-watermarking-for-language-model-text.pdf)

## 10. Conclusion

Stripping a sampling-time watermark is a trade-off. The paper turns that trade-off into a search. The search has a catalogue, a cap of three steps, a floor set in advance, and two ways to count removal. The protocol is meant to outlive the specific ranking. Generators and attackers will change. The ranking will move.

Three next steps follow from the paper.

1. More schemes. Green-list, exponential, and distortion-free designs would test the claim. Three arms are not enough.
2. Adaptive search, where the attacker queries a detector during the search.
3. Defence. Which watermark design, and which detector-side aggregation, pushes the turning point furthest out at the least quality cost?

## Appendix A. Attack prompts

The paraphrase, translation, and regeneration tactics use fixed templates. A paraphrase attack is reproducible only if the instruction is recorded.

Instruction paraphrase asks for new wording and the same meaning, entities, numbers, and order of ideas. Discourse paraphrase may reorder and merge sentences, and must keep every factual claim. Style normalisation asks for a plain register. It bans em dashes, stock transitions, and filler. Cross-lingual generation is three steps in one model. Translate to French, rewrite in French at intensity 1.0, translate back. Return only the final English.

## Appendix B. Hyperparameters

Intensity is a request to the attacker, or a parameter of a rule. It is not the edit rate measured on the output. Seven tactics are swept at three levels. Five discrete tactics have one setting.

Examples of swept values:

- Instruction and discourse paraphrase. Rewrite ratio 0.3, 0.6, 1.0. Default 0.7.
- Synonym substitution. Fraction 0.1, 0.2, 0.4. Default 0.2.
- Document rewrite. Strength 0.5, 0.8, 1.0. Default 0.8.
- Masked-LM infilling. Fraction 0.05, 0.15, 0.3. Default 0.15.
- Pivots. French, or French then German. Not swept.

Search settings to remember follow. Beam width is 8. Depth is at most 3. The floor is 0.80 and the tolerance is 0.02. The skip margin is 0.10. The minimum gap is 0.05. The split seed is 20261117. Each document gets three stochastic repeats. α is 0.05. The corpus point is a 1% false-positive rate.

The attacker request uses temperature 0.9 and top-p 0.8. Generation uses temperature 0.7, top-p 0.9, and 400 new tokens.

## Appendix C. Extra results

**By length.** Detector power grows with the number of tokens. The appendix breaks the recommended chain into length buckets. Do not extrapolate past the buckets that were measured.

**Intensity sweep.** Every depth-1 setting on G1, with the Unicode control at the foot. This is the curve behind Pass 1.

**Floor sensitivity.** The recommendation is computed at τ, then repeated at 0.75 and 0.85. That shows how much the chosen floor moves the answer.

**Shortlist re-score.** The full search split is 716 documents on G1 and 720 on G2. On G1 the small subset overstates removal for the two leading chains, by 0.022 and 0.025. The top two swap, and the gap is 0.002. The selected pair keeps the higher S, 0.815 against 0.805. On G2 every chain loses between 0.001 and 0.022 removal. The selected pair stays first at 0.940 with S = 0.852. No chain crosses the floor in either direction. The largest move is 0.025.

**Failure cases.** The paper does not include a qualitative sample of changed facts. The per-document edit audit that would name a changed number was not run.

## Appendix D. Reproducibility checklist

The paper answers the Machine Learning Reproducibility Checklist, version 2.0, for this commit. The mathematical setting, the assumptions, the splits, and the statistic definitions are marked yes. Complexity, evaluation-code completeness, and energy cost are partial. Energy was not measured. Generation is about 6.0 seconds per document on G1 and 12.4 seconds on G2, at a batch of eight. A detector pass takes 0.02 to 0.04 seconds. Prompts live in `data/prompts/`. The code lives in `src/efface/`. Model revisions are in each run manifest.

**Read more...** Pineau and others, the NeurIPS 2019 reproducibility report, JMLR 2021.

## A ten-minute path through the PDF

1. Read the abstract and the findings list in section 1.
2. Read the objective in section 3. That is equation (3) and the paragraph on why the floor exists.
3. Skim the catalogue table in section 4. Learn the four families.
4. Read the three passes in section 5. Skip the arithmetic of the 57-pair screen on a first pass.
5. Read the findings again against the pair tables and the two frontier figures in section 7.
6. Read section 9 before you quote a number to anyone else.

## Lexicon

Field words used in this file and in the linked files. Entries run in alphabetical order. The table in Part 1 defines the exact phrases of the abstract.

| Term | What it means |
| --- | --- |
| **Ablation** | A test that switches off one part of a setup, to show what that part caused. Here the second attacker replaces the first, and the study checks whether the ranking holds. |
| **Adaptive attacker** | An attack that tunes itself against the detector score. It needs a query loop on that detector. This study runs fixed tactics. Most users hold neither the key nor the detector. |
| **Alpha (α)** | The cutoff the detector uses to call a text marked. At α = 0.05, unmarked text sets off the detector 5% of the time by chance. |
| **Attack** | Any rewrite that tries to remove the mark. Here an attack measures how strong the watermark is. |
| **Baseline** | The result you compare against. Here that is the watermarked text with no attack, and the single-step attacks. |
| **Bootstrap** | A way to estimate uncertainty. Repeat the measurement on many resampled copies of the data. The spread of those results is the interval. |
| **Confidence interval** | The range where the true value probably sits. A range shows the uncertainty. A single number hides it. |
| **Decoding** | How the model picks each word from the probabilities. It may take the most likely word, or draw one at random. Sampling is what makes a watermark possible. |
| **Detector** | The function that scores a text for the mark. It returns a number. A threshold turns that number into a decision. |
| **Document-level Wilson interval** | An error bar that treats each document as independent. It is narrower than the prompt-clustered interval, so it looks more precise than the data allow. The paper reports both. |
| **False positive rate (FPR)** | The share of unmarked texts that the detector calls marked. The paper sets one corpus point at 1%, so every attack faces the same caution level. |
| **Generating key** | The secret key that wrote a given text. Scoring that text under its own key is the strict test of the mark. A test that accepts "no key finds it" overstates removal. |
| **Ground truth** | The known right answer. Here, which texts were really generated with the mark. |
| **Hyperparameter** | A setting chosen before a run, such as how many chains to test. The search reports results. It does not choose these settings. |
| **Logits** | The raw scores the model gives each candidate word, before those scores become probabilities. |
| **Metric** | A number that measures one property, such as BERTScore for meaning. The paper reports several, because one number is not the whole result. |
| **Model snapshot** | A saved model version, named by its revision. Each run records the revision, so a rerun starts from the same weights. |
| **Null level** | The score expected when no mark exists. An attack succeeds when it brings the text back to this level. |
| **p-value** | The chance of a score this extreme if no mark existed. A small p-value is strong evidence of a mark. |
| **Parametric null** | The "no mark" baseline from a formula. The formula uses a normal approximation, not a small set of clean texts. A formula gives a stable threshold. |
| **Prompt** | The input text the model completes. The paper groups texts by prompt. |
| **Prompt-clustered bootstrap** | A bootstrap that resamples prompts, not loose documents. Texts from one prompt are correlated. The 95% interval spans the middle 95% of the resampled results. |
| **Removal rate** | The share of attacked, marked texts that the detector no longer flags. A high rate means the attack broke the mark. |
| **Seed** | A number that fixes the random draws of a run, so the run can repeat. |
| **Split** | A division of the data. One part tunes the choices. Another part reports the results. |
| **Temperature** | A sampling setting that controls how adventurous the word choice is. Low temperature gives predictable text. High temperature gives variety. |
| **Token** | The unit the model reads and writes. It is often a word piece, not a whole word. The tokenizer splits text into tokens. |
| **True positive rate (TPR)** | The share of marked texts that the detector calls marked. The paper reports it at a fixed false-positive rate. |
| **z-score** | How many standard deviations a value sits from the mean. Some detectors report the mark as a z-score. |

## Other files

- [`README.md`](README.md) holds the formal abstract, the status, and how to run the code.
- [`paper/`](paper/) holds the paper source. `make -C paper` builds the PDF.
- [`docs/attack-catalogue.md`](docs/attack-catalogue.md) describes the thirteen removal tactics, one by one.
- [`PREREGISTRATION.md`](PREREGISTRATION.md) is the analysis protocol, frozen before the runs.
