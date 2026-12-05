# Plan: explain the results statistics in `PLAIN_WORDS.md`

## Goal

Add six layman's-terms entries to the lexicon in `PLAIN_WORDS.md`, so a non-specialist can read the
paper's statistics sentence without a glossary of their own.

## Current context / assumptions

- Target file: `/home/guillaume/code/efface/PLAIN_WORDS.md` (131 lines, UTF-8, Markdown).
- §7 (`## 7. The research vocabulary in the abstract`) is a table of abstract phrases. It already
  covers "Same-config detector under the generating key" (line 86) and "Corpus-level true-positive
  rate at a 1% false-positive rate" (line 87). Do not duplicate those.
- §8 (`## 8. Lexicon`) is a single table of single terms. Entries run in case-insensitive
  alphabetical order. The §8 intro says so on line 94. Do not break that order.
- The §8 table has 23 rows and the file has 29 table rows in total (verified: `grep -c '^| \*\*'`).
- Existing entries to reuse wording from, not restate: `Bootstrap` (line 103), `Confidence interval`
  (line 104), `Detector` (line 106), `False positive rate (FPR)` (line 107), `Null level` (line 113),
  `p-value` (line 114), `True positive rate (TPR)` (line 120).
- `PLAIN_WORDS.md` already fails the STE linter with **6 hard violations** (baseline, all in §1–§6).
  This task adds no prose to those sections. The gate is "hard count stays at 6", not "zero".
- Formatting rule: every table row is one line with exactly 3 pipes (2 columns), starting `| **`.
- Assumption: the source sentence is the §6 results sentence in `paper/sections/06-experimental-setup.tex`
  (lines 76–82). The definitions below match `efface/evaluate/stats.py`:
  `is_removed` = `pvalue > alpha` (line 78), `clustered_rate` resamples clusters whole with a
  percentile interval (lines 81–118).
- No code changes. `make test` and `make lint` (ruff on Python) cannot regress. Do not run them.
- The working tree has 2 pre-existing modified files (`paper/appendix/d-checklist.tex`,
  `paper/sections/06-experimental-setup.tex`). Leave them alone. Stage only `PLAIN_WORDS.md`.

## Approach

Add six rows at four anchor points in §8, using the existing table vocabulary (`bootstrap`, `error
bar`, `mark`, `clean text`). Each new row gets a plain-language definition, one idea per sentence.
No new section, no §7 edit: the file already has one section per concept, and §7 already owns the
phrase-level versions.

## Step-by-step tasks

### Task 0: Confirm the starting state

```bash
cd /home/guillaume/code/efface
grep -c '^| \*\*' PLAIN_WORDS.md
grep -o '^| \*\*[^*]*\*\*' PLAIN_WORDS.md | sort | uniq -d
awk '/^## 8\. Lexicon/,0' PLAIN_WORDS.md | grep '^| \*\*' | grep -v 'Term' \
  | sed 's/^| \*\*//; s/\*\*.*//' | LC_ALL=C sort -f -c && echo alphabetical
```

Expected output:

```
29
alphabetical
```

The duplicate check prints nothing. If any line differs, stop and report; the file has changed.

### Task 1: Write the failing acceptance check

Run this. It must report all six terms missing.

```bash
cd /home/guillaume/code/efface
for t in '**Alpha (α)**' '**Document-level Wilson interval**' '**Generating key**' \
         '**Parametric null**' '**Prompt-clustered bootstrap**' '**Removal rate**'; do
  grep -qF "$t" PLAIN_WORDS.md || echo "MISSING $t"
done
```

Expected output (6 lines, order as listed):

```
MISSING **Alpha (α)**
MISSING **Document-level Wilson interval**
MISSING **Generating key**
MISSING **Parametric null**
MISSING **Prompt-clustered bootstrap**
MISSING **Removal rate**
```

### Task 2: Add the `Alpha (α)` row

Use the `patch` tool with `mode='replace'`.

`old_string`:

```
| **Adaptive attacker** | An attack that tunes itself against the detector's score, so it needs a query loop on that detector. This study runs fixed tactics instead, because most users hold neither the key nor the detector. |
| **Attack** | Any rewrite that tries to erase the mark. Attacks are not hacks here. They measure how strong the watermark is. |
```

`new_string`:

```
| **Adaptive attacker** | An attack that tunes itself against the detector's score, so it needs a query loop on that detector. This study runs fixed tactics instead, because most users hold neither the key nor the detector. |
| **Alpha (α)** | The cutoff the detector uses to call a text marked. At α = 0.05, unmarked text sets off the detector 5% of the time by chance. So α fixes how often the test may wrongly flag clean text. |
| **Attack** | Any rewrite that tries to erase the mark. Attacks are not hacks here. They measure how strong the watermark is. |
```

Verify:

```bash
grep -c '^| \*\*' PLAIN_WORDS.md   # expect 30
grep -c 'Alpha (α)' PLAIN_WORDS.md # expect 1
```

### Task 3: Add the two interval rows and the key row

`old_string`:

```
| **Detector** | The function that scores a text for the mark. It returns a number. A threshold converts that number to a decision. |
| **False positive rate (FPR)** | The share of unmarked texts that the detector wrongly calls marked. The paper sets it at 1%, so every attack gets the same caution level. |
| **Ground truth** | The answer you know is right. Here: which texts were really generated with the mark. |
```

`new_string`:

```
| **Detector** | The function that scores a text for the mark. It returns a number. A threshold converts that number to a decision. |
| **Document-level Wilson interval** | A textbook error bar that treats each document as independent evidence. It is narrower than the clustered interval, so it looks more precise than the data allows. The paper reports it beside the clustered one. |
| **False positive rate (FPR)** | The share of unmarked texts that the detector wrongly calls marked. The paper sets it at 1%, so every attack gets the same caution level. |
| **Generating key** | The secret key that produced a given text. Scoring that text under its own key is the strictest test of the mark. A weaker test accepts "no key finds it", and that overstates removal. |
| **Ground truth** | The answer you know is right. Here: which texts were really generated with the mark. |
```

Verify:

```bash
grep -c '^| \*\*' PLAIN_WORDS.md              # expect 32
grep -c 'Document-level Wilson interval' PLAIN_WORDS.md # expect 1
grep -c 'Generating key' PLAIN_WORDS.md        # expect 1
```

Note: `Generating key` also matches §7's "Same-config detector under the generating key". The count
above is case-sensitive, so it returns 1. That is fine.

### Task 4: Add the `Parametric null` row

`old_string`:

```
| **p-value** | The chance of a score this high if no mark existed. A small p-value is strong evidence of a mark. |
| **Prompt** | The input text or instruction that the model completes. Here, the paper groups texts by prompt. |
```

`new_string`:

```
| **p-value** | The chance of a score this high if no mark existed. A small p-value is strong evidence of a mark. |
| **Parametric null** | The "no mark" baseline computed from a formula. The formula uses a normal approximation, not a small set of clean texts. A formula gives a stable threshold. A handful of clean texts does not. |
| **Prompt** | The input text or instruction that the model completes. Here, the paper groups texts by prompt. |
```

Note the placement: `p-value` sorts before `Parametric null` under `sort -f`, because the hyphen is
lower than a letter. Do not put `Parametric null` next to `Null level`.

Verify:

```bash
grep -c '^| \*\*' PLAIN_WORDS.md     # expect 33
grep -c 'Parametric null' PLAIN_WORDS.md # expect 1
```

### Task 5: Add the two removal rows

`old_string`:

```
| **Prompt** | The input text or instruction that the model completes. Here, the paper groups texts by prompt. |
| **Seed** | A number that fixes the random draws of a run, so the run repeats. Local attacks repeat. Model attacks may not. |
```

`new_string`:

```
| **Prompt** | The input text or instruction that the model completes. Here, the paper groups texts by prompt. |
| **Prompt-clustered bootstrap** | A bootstrap that resamples prompts, not documents. Texts from one prompt are correlated, so counting each as independent would make the error bar too narrow. The 95% interval spans the middle 95% of the resampled results. |
| **Removal rate** | The share of attacked, marked texts that the detector no longer flags. A high rate means the attack broke the mark. |
| **Seed** | A number that fixes the random draws of a run, so the run repeats. Local attacks repeat. Model attacks may not. |
```

Verify:

```bash
grep -c '^| \*\*' PLAIN_WORDS.md             # expect 35
grep -c 'Prompt-clustered bootstrap' PLAIN_WORDS.md # expect 1
grep -c 'Removal rate' PLAIN_WORDS.md         # expect 1
```

### Task 6: Run the full validation

```bash
cd /home/guillaume/code/efface

# 1. all six terms present
for t in '**Alpha (α)**' '**Document-level Wilson interval**' '**Generating key**' \
         '**Parametric null**' '**Prompt-clustered bootstrap**' '**Removal rate**'; do
  grep -qF "$t" PLAIN_WORDS.md || echo "MISSING $t"
done

# 2. no duplicate term names
grep -o '^| \*\*[^*]*\*\*' PLAIN_WORDS.md | sort | uniq -d

# 3. §8 still alphabetical, case-insensitive
awk '/^## 8\. Lexicon/,0' PLAIN_WORDS.md | grep '^| \*\*' | grep -v 'Term' \
  | sed 's/^| \*\*//; s/\*\*.*//' | LC_ALL=C sort -f -c && echo alphabetical

# 4. every table row still has 2 columns
awk -F'|' '/^\| \*\*/ {if (NF != 4) print NR": "NF-1" cols"}' PLAIN_WORDS.md

# 5. STE hard violations did not increase
python3 ~/.agents/skills/chat/ste100/scripts/ste-lint.py PLAIN_WORDS.md | tail -3
```

Expected:

1. No output.
2. No output.
3. `alphabetical`
4. No output.
5. The summary line reads `N violations (6 hard, baseline 0)`. The total `N` may rise because new
   rows add words, but the hard count must stay **6**. If it is 7 or more, the new row has a long
   sentence or a semicolon. Shorten that row and rerun.

Exit code of the linter is 1 because of the baseline. That is expected. Do not treat it as failure.

### Task 7: Read the result

```bash
sed -n '/^## 8\. Lexicon/,$p' PLAIN_WORDS.md
```

Check by eye:

1. Each new row reads as one idea per sentence.
2. No undefined jargon appears in a new row.
3. Row order matches Task 6 step 3.

### Task 8: Commit

```bash
cd /home/guillaume/code/efface
git add PLAIN_WORDS.md
git commit -m "Explain the results statistics in the plain-words lexicon"
git status --short
```

Expected: the commit succeeds. `git status --short` lists only the two pre-existing
`paper/` files. Do not push. Do not stage those files.

## Tests / validation

There is no test suite for Markdown. The shell checks above are the test suite, and they follow the
TDD cycle in order:

1. Task 1 writes the failing check (6 missing terms, verified by output).
2. Tasks 2–5 add one anchor point each and run a count check after each patch.
3. Task 6 reruns the acceptance check and the invariant checks (no duplicates, alphabetical order,
   column count, lint baseline).
4. Task 8 commits.

Definition of done: Task 6 prints no missing terms, no duplicates, `alphabetical`, no column errors,
and `6 hard` in the lint summary.

## Risks, tradeoffs, and open questions

- **Lint baseline is already red (6 hard violations).** The plan compares counts, so an unrelated
  cleanup cannot be confused with a regression. If the user wants the file fully clean, that is a
  separate task that rewrites §1–§6 prose.
- **`α` is a non-ASCII character.** Some editors and diff tools render it badly. The paper uses `α`,
  so the lexicon should match. Do not replace it with "alpha" in the term name.
- **Onward duplication.** `Bootstrap`, `Null level`, and `True positive rate` now overlap with the
  new rows. The new rows only add the missing idea (clustering, formula, absence), and each stays
  under 25 words per sentence. Merging entries would rename anchors and break links, so keep them
  apart.
- **`Removal rate` vs `Removal` elsewhere.** `PLAIN_WORDS.md` does not define "removal" as a bare
  term today; §3–§6 use it in prose. Adding the entry makes the term citable from §6.
- **Open question:** should "95% confidence" get its own entry? `Confidence interval` already
  covers the idea, and the bootstrap row now gives the 95% mechanics. YAGNI says no. Revisit only if
  a reader asks.
- **Open question:** should §7 gain the worked one-breath translation of the results sentence?
  It would help a reader who lands on that sentence, but it duplicates the six rows in prose. Left
  out on purpose. Ask the user before adding it.
