# Plan: add four references, and correct the SynthID scrubbing claim

Date: 2026-12-04
Author: Hermes (plan mode)
Scope: `paper/refs.bib`, `paper/sections/01-introduction.tex`, `paper/sections/02-related-work.tex`, `paper/sections/08-discussion.tex`, `paper/sections/09-limitations-ethics.tex`

## Goal

Cite the four missing watermark papers in the right places, and make the two SynthID scrubbing sentences report what the source actually measured.

## Current context and assumptions

The writer verified on 2026-12-04 that four relevant papers are absent from the bibliography. The verification covered the repository and the arXiv API. All five arXiv IDs in the source list resolve, and the titles match.

Verified facts:

- `paper/refs.bib` holds 30 entries. Every entry is cited. Every cite key resolves. There are no duplicates. `paper/main.blg` is warning-free.
- The only paper from the reader's list already in the file is `jovanovic` (arXiv 2402.19361). `paper/sections/02-related-work.tex:8` cites it.
- The other four papers appear nowhere in the repository. A search for their titles and author surnames returns no hits in `.bib`, `.tex`, or `.md` files.
- The four missing papers are arXiv preprints with no journal reference and no venue. All four are `cs.CR` on arXiv v1, except Omidi et al., which is v2.
- `plainnat.bst` drops the `eprint` field. Today the `clsa` entry renders as "Gokul Ganesan. Cross-lingual summarization as a black-box watermark removal attack, 2025." with no arXiv pointer. New preprint entries therefore need a visible `howpublished` field, not only `eprint`.
- The paper builds with `tectonic`. The binary is at `/home/linuxbrew/.linuxbrew/bin/tectonic`.
- `paper/08-discussion.tex:14` and `paper/02-related-work.tex:8` describe the ETH blog post as an "independent evaluation" and say "an off-the-shelf paraphraser clears the mark in over 90%". The blog post says more than that, and less than that. Read the next section before you edit.

Source facts for the SynthID scrubbing sentences, read from `https://www.sri.inf.ethz.ch/blog/probingsynthid` on 2026-12-04:

- Success is measured as `FNR*@1e-3`. This counts only attempts that stay good paraphrases under the P-SP metric. The attempt must also be treated as unwatermarked at a false-positive rate of `1e-3`.
- The baseline paraphraser is DIPPER-11B. Texts average 1,000 tokens, and about 900 tokens after scrubbing.
- SynthID-Text configurations reach above 90% scrubbing without any stealing. Larger context, tournament sampling, and caching each contribute to that figure.
- Two red-green baselines score 2% and 26% under the same paraphraser. Stealing raises them to 90% and 85%.
- Nearly 100% is reachable by stealing first, then scrubbing.

Assumptions:

- The reader wants citations placed where they carry an argument, not a block of new entries.
- No new section is needed. Every addition is one to three sentences inside an existing paragraph.
- The paper's existing citation style holds: `\citet{}` for a claim about an author, `\citep{}` for support.

## Approach

Add four `@misc` entries to `paper/refs.bib`, each with a visible arXiv link in `howpublished`. Place one or two sentences per paper in the sections that already argue the matching point. Analysis and removal breadth go in related work, detector access goes in limitations, and privacy motivation goes in the introduction. Then rewrite the two scrubbing sentences. The new sentences name DIPPER-11B, state the quality filter, and give the red-green contrast that the blog reports.

## Step-by-step tasks

### Task 0: Record the failing test (2 minutes)

This is the test for the whole plan. Run it before you change anything.

```bash
cd /home/guillaume/code/efface && python3 - <<'PY'
import re, glob
bib = open('paper/refs.bib').read()
keys = re.findall(r'^@\w+\{([^,]+),', bib, re.M)
tex = "".join(open(f).read() for f in glob.glob('paper/sections/*.tex')
              + glob.glob('paper/appendix/*.tex') + ['paper/main.tex'])
cited = {k.strip() for m in re.finditer(r'\\cite[a-z]*\{([^}]*)\}', tex)
         for k in m.group(1).split(',')}
required = {"synthidanalysis", "vaporizer", "publicdetector", "privacyprovenance"}
print("bib entries:", len(keys))
print("cited keys:", len(cited))
print("cited but NOT in bib:", sorted(cited - set(keys)))
print("in bib but NEVER cited:", sorted(set(keys) - cited))
print("duplicate keys:", sorted({k for k in keys if keys.count(k) > 1}))
print("missing required keys:", sorted(required - set(keys)))
raise SystemExit(1 if (required - set(keys)) or (set(keys) - cited) else 0)
PY
```

Expected now, with exit code 1:

```
bib entries: 30
cited keys: 30
cited but NOT in bib: []
in bib but NEVER cited: []
duplicate keys: []
missing required keys: ['privacyprovenance', 'publicdetector', 'synthidanalysis', 'vaporizer']
```

The last line is your failing test. Keep it green from Task 1 onward.

### Task 1: Add the four bibliography entries (3 minutes)

Open `paper/refs.bib`. The file ends with the `clsa` entry, which closes on line 267. Append this block after it, with one blank line between entries:

```bibtex

@misc{synthidanalysis,
  author        = {Omidi, Romina and Dong, Yun and Wang, Binghui},
  title         = {On {Google}'s {SynthID-Text} {LLM} Watermarking System: Theoretical Analysis and Empirical Validation},
  year          = {2026},
  eprint        = {2603.03410},
  archivePrefix = {arXiv},
  howpublished  = {arXiv preprint, \url{https://arxiv.org/abs/2603.03410}}
}

@misc{vaporizer,
  author        = {Ng, Jonathan Hong Jin and Ngo, Anh Tu and Chattopadhyay, Anupam},
  title         = {{Vaporizer}: Breaking Watermarking Schemes for Large Language Model Outputs},
  year          = {2026},
  eprint        = {2605.07481},
  archivePrefix = {arXiv},
  howpublished  = {arXiv preprint, \url{https://arxiv.org/abs/2605.07481}}
}

@misc{publicdetector,
  author        = {Milis, Georgios and Sander, Tom and Sou\v{c}ek, Tom\'a\v{s} and Huang, Heng and Fernandez, Pierre},
  title         = {Could {LLM} Watermark Detection be Public?},
  year          = {2026},
  eprint        = {2610.12106},
  archivePrefix = {arXiv},
  howpublished  = {arXiv preprint, \url{https://arxiv.org/abs/2610.12106}}
}

@misc{privacyprovenance,
  author        = {Han, Elise L. and Hashimoto, Tatsunori},
  title         = {Reconciling Privacy with Provenance for Language Model Watermarks},
  year          = {2026},
  eprint        = {2611.06100},
  archivePrefix = {arXiv},
  howpublished  = {arXiv preprint, \url{https://arxiv.org/abs/2611.06100}}
}
```

Do not add a `doi` field. Do not rename existing keys. Do not reformat the file.

Verify only the parse:

```bash
cd /home/guillaume/code/efface && grep -c '^@' paper/refs.bib
```

Expected: `34`.

### Task 2: Rewrite the two scrubbing sentences in related work (5 minutes)

File: `paper/sections/02-related-work.tex`, paragraph `Removal attacks`, line 8.

Replace this exact text:

```
An independent evaluation applies the attack to SynthID-Text and reports that an off-the-shelf paraphraser clears the mark in over 90\% of roughly 1,000-token samples at a \(10^{-3}\) false-positive rate \citep{probingsynthid}.
```

with:

```
The same group applies its stealing attacker to SynthID-Text in a blog study, and reports that DIPPER-11B alone scrubs the mark in over 90\% of roughly 1,000-token samples at a \(10^{-3}\) false-positive rate \citep{probingsynthid}. That figure counts only attempts which stay good paraphrases under the study's P-SP filter. The same paraphraser scrubs 2\% and 26\% of two red-green baselines, and stealing raises those two to 90\% and 85\%, so the gap follows the tournament configuration and not paraphrase in general. \citet{synthidanalysis} give the first theoretical analysis of SynthID-Text together with an empirical validation of the same system. \citet{vaporizer} run an extensive suite of meaning-preserving modifications, covering lexical edits, translation, and neural paraphrase, against several production-oriented schemes.
```

Then place the new sentences so the paragraph still ends with the `synguard` sentence. Do not move the `synguard` sentence.

Verify the paragraph reads in order and the two new keys appear once each:

```bash
cd /home/guillaume/code/efface && grep -o '\\cite[a-z]*{[^}]*}' paper/sections/02-related-work.tex | grep -E 'synthidanalysis|vaporizer' 
```

Expected:

```
\citep{synthidanalysis}
\citep{vaporizer}
```

### Task 3: Cite the detector-access paper against adaptive attacks (2 minutes)

File: `paper/sections/02-related-work.tex`, paragraph `Attacks this search does not run`, line 17.

Replace:

```
Adaptive paraphrasers \citep{diaaadaptive} require access to the detector and are a different threat model.
```

with:

```
Adaptive paraphrasers \citep{diaaadaptive} require access to the detector and are a different threat model. A public detector would supply that access, which is why \citet{publicdetector} measure the liability of releasing one, at access levels from token scores to a binary verdict, and propose a split-key design that exposes a single key.
```

Verify:

```bash
cd /home/guillaume/code/efface && grep -c 'publicdetector' paper/sections/02-related-work.tex
```

Expected: `1`.

### Task 4: Cite the same paper in the limitations paragraph on detector access (2 minutes)

File: `paper/sections/09-limitations-ethics.tex`, paragraph `The detector is a research reimplementation`, line 8.

Replace:

```
no vendor text detector is available for the Gemini API \citep{googleforum}.
```

with:

```
no vendor text detector is available for the Gemini API \citep{googleforum}. Detector access is also a design choice. \citet{publicdetector} quantify what an attacker gains from a released detector at several access levels, from token scores to a binary verdict.
```

Verify:

```bash
cd /home/guillaume/code/efface && grep -c 'publicdetector' paper/sections/09-limitations-ethics.tex
```

Expected: `1`.

### Task 5: Add the privacy motivation to the introduction (2 minutes)

File: `paper/sections/01-introduction.tex`, second paragraph, line 6.

Replace:

```
Practitioners therefore face a trade-off rather than a binary outcome, and the trade-off has not been mapped systematically.
```

with:

```
Practitioners therefore face a trade-off rather than a binary outcome, and the trade-off has not been mapped systematically. Users also give privacy as a reason to remove marks, and \citet{privacyprovenance} argue that provenance and privacy reconcile when the aim shifts from tracking individuals to estimating aggregate use.
```

Verify:

```bash
cd /home/guillaume/code/efface && grep -c 'privacyprovenance' paper/sections/01-introduction.tex
```

Expected: `1`.

### Task 6: Correct the comparison sentence in the discussion (3 minutes)

File: `paper/sections/08-discussion.tex`, paragraph `Comparison with prior work`, line 14.

Replace:

```
An independent evaluation of SynthID-Text reports scrubbing success above 90\% for an off-the-shelf paraphraser at a \(10^{-3}\) false-positive rate on texts of roughly 1,000 tokens \citep{probingsynthid}.
```

with:

```
A blog study reports that DIPPER-11B scrubs SynthID-Text in over 90\% of roughly 1,000-token samples at a \(10^{-3}\) false-positive rate, and that the figure counts only attempts which stay good paraphrases \citep{probingsynthid}. The same paraphraser scrubs 2\% and 26\% of two red-green baselines, so the operating point, and not paraphrase alone, decides the outcome.
```

Leave the next sentence about our own operating point in place. It still reads correctly.

Verify:

```bash
cd /home/guillaume/code/efface && grep -c "off-the-shelf paraphraser" paper/sections/08-discussion.tex paper/sections/02-related-work.tex
```

Expected after the edit, one line per file, both zero:

```
paper/sections/08-discussion.tex:0
paper/sections/02-related-work.tex:0
```

### Task 7: Give the withdrawn preprint a visible pointer (2 minutes, optional but recommended)

The `clsa` entry has no arXiv link in the rendered PDF, because `plainnat.bst` ignores `eprint`. This is the same defect the new entries avoid.

In `paper/refs.bib`, inside `@misc{clsa,`, add one line after `archivePrefix = {arXiv},`:

```
  howpublished  = {arXiv preprint, \url{https://arxiv.org/abs/2510.24789}},
```

Keep the existing `note` field. Verify:

```bash
cd /home/guillaume/code/efface && grep -A6 'misc{clsa' paper/refs.bib
```

Expected: the block shows `eprint`, `archivePrefix`, `howpublished`, and then `note`, in that order.

### Task 8: Build and verify the rendered bibliography (5 minutes)

```bash
cd /home/guillaume/code/efface && make -C paper pdf
```

Expected: exit code 0, and a final line that names the output, for example `Writing main.pdf (XXX KiB)`. Tectonic prints progress and no `!` errors.

Then verify the rendered text:

```bash
cd /home/guillaume/code/efface && pdftotext -layout paper/main.pdf - | grep -oE '2603\.03410|2605\.07481|2610\.12106|2611\.06100' | sort | uniq -c
```

Expected:

```
      1 2603.03410
      1 2605.07481
      1 2610.12106
      1 2611.06100
```

If `pdftotext` splits a URL across two lines, the count comes out low. Read the bibliography page instead, and verify four arXiv links by eye.

Then verify that no citation is undefined:

```bash
cd /home/guillaume/code/efface && grep -c 'Citation.*undefined' paper/main.log || echo 0
```

Expected: `0`. Tectonic keeps `paper/main.log` because the Makefile passes `--keep-logs`.

Then re-run the Task 0 test. Expected: exit code 0, with `missing required keys: []`, `in bib but NEVER cited: []`, and `bib entries: 34`.

### Task 9: Commit (1 minute, only with the reader's approval)

This repository is not mine to commit to. Stage only these files:

```bash
cd /home/guillaume/code/efface && git add paper/refs.bib paper/sections/01-introduction.tex paper/sections/02-related-work.tex paper/sections/08-discussion.tex paper/sections/09-limitations-ethics.tex && git status --short
```

Expected: five modified paper files staged. Leave `efface/search/runner.py`, `scripts/measure_shortlist.py`, `tests/test_runner.py`, and the untracked scripts alone. They belong to other work.

```bash
cd /home/guillaume/code/efface && git commit -m "Cite four watermark papers and correct the SynthID scrubbing figures"
```

Do not push.

## Tests and validation

- Task 0 is the failing test. Task 8 re-runs it and expects a pass.
- The build is the integration test. A bad key, a malformed entry, or a missing comma stops tectonic.
- `pdftotext` verifies that the four arXiv identifiers reach the rendered page. A `refs.bib` edit that never renders is the failure mode this test catches.
- `grep -c 'off-the-shelf paraphraser'` verifies that both overgeneralised sentences are gone.
- No unit tests cover the paper. `make test` and `make lint` exercise the Python package and are unaffected by this change.

## Risks, tradeoffs, and open questions

- **Journal style.** The four new entries are `@misc` with a `howpublished` link, matching `clsa`. If the venue later requires `@article`, the change is mechanical, but the crossref lookup must be redone at that time.
- **Blog as evidence.** The 90% figure comes from a 2024 blog post, not from a peer-reviewed paper. The revised sentences name the tool and the metric, which is the strongest claim the source supports. Omidi et al. do not report a scrubbing rate, so they cannot replace it.
- **Citation count inflation.** Four new citations in a related-work section can look padded. Each one carries a distinct argument: analysis of the system, breadth of attack suite, detector release, privacy motivation. If a reviewer disagrees, the two in `09-limitations-ethics.tex` and `01-introduction.tex` are the ones to drop first.
- **Spelling risk in `publicdetector`.** `Sou\v{c}ek, Tom\'a\v{s}` must render as "Souček, Tomáš". Task 8 prints the bibliography, so verify that line by eye.
- **Build churn.** `make -C paper pdf` rewrites `paper/main.pdf` and the log files. If the repository tracks `main.pdf`, the diff will be binary. Verify `git status` after the build.
- **Open question for the reader.** Does the paper want a sentence that contrasts Vaporizer's per-scheme ordering against our per-tactic frontier? The current task only cites it. A comparison sentence needs the Vaporizer numbers, which are not read yet.
