# Plan: cite four vendor watermark deployments in the introduction

## Goal

Add one sentence per vendor (Google, Anthropic, OpenAI, SpaceXAI) to
`paper/sections/01-introduction.tex`, each with a working citation. The opening
paragraph must then show that text watermarking is a product feature at every
major provider.

## Current context / assumptions

Checked in this checkout on 2026-11-26 16:02 PST, branch `main`, tree clean.

- The introduction is `paper/sections/01-introduction.tex`, 20 lines. Paragraph
  one (line 4) opens: "Provenance marks for generated text are now deployed at
  scale. SynthID-Text, the scheme Google ships with Gemini, ...". It cites
  `synthidtext` only.
- `paper/refs.bib` holds 29 entries. Three vendor sources are already there and
  already cited elsewhere, but not in the introduction:
  - `synthidhf` — Google DeepMind / Hugging Face, "Introducing SynthID Text"
    (cited in `paper/sections/06-experimental-setup.tex:72`).
  - `anthropicwatermark` — "How Claude's text watermarking works"
    (same line in §06).
  - `textgrainreport` — OpenAI, "textGrain: Entropy-Calibrated Watermarking for
    Language Model Text", 5 October 2026 (same line in §06).
- No xAI / SpaceX / SpaceXAI entry exists anywhere in the tree:
  `grep -rn "xai\|SpaceX" --include=*.bib --include=*.tex paper` prints nothing.
- The fourth vendor is xAI, which SpaceX acquired and renamed **SpaceXAI**. Its
  developer documentation is served as "SpaceXSI Docs" at
  `https://docs.x.ai/developers/advanced-api-usage/watermarking` and states
  that the Grok implementation "uses SynthID Text". Text watermarking there is
  off by default and a team admin turns it on per model.
- Two consequences for the prose. (a) Name the company `SpaceXAI` and keep the
  claim to what the page says. (b) Do not claim Grok text is watermarked by
  default, because the page says it is not.
- Build: `make -C paper pdf` (tectonic, present at
  `/opt/homebrew/bin/tectonic`). Last build succeeded: one "Output written" line
  in `paper/main.log`, no undefined citations. There is no `main.bbl`, so
  check printed references from the PDF with `pdftotext` (present).
- Baselines captured before any edit. Task 0 repeats them.

| Check | Baseline |
|---|---|
| `grep -roF '\ph{' paper/sections paper/appendix paper/main.tex \| wc -l` | 127 |
| `ste-lint` hard violations on the stripped intro | 5 (7 findings total) |
| `grep -c "^@" paper/refs.bib` | 29 |
| `grep -c "spacexsidocs" paper/sections/01-introduction.tex` | 0 |
| URL probes for all five sources (Task 2) | 200 each |

- `ste-lint.py` reads stdin only when the call has no file argument, and it
  rejects `-`. Pipe the LaTeX through the `sed` filter in Task 5 into a scratch
  file, and pass that path.

## Architecture / proposed approach

One new bibliography entry (`spacexsidocs`) plus four short sentences inserted
into paragraph one of the introduction, all inside the existing sentence that
already introduces SynthID-Text. No new sections, no new macros, no changes to
`paper/main.tex`. The three existing vendor entries are reused as they are, so
only one new source needs verification.

## Step-by-step tasks

Each task is a few minutes. Run every command from the repo root,
`/Users/guillaume/Documents/code/efface`.

### Task 0 — Capture the baseline (2 min, read-only)

```sh
cd /Users/guillaume/Documents/code/efface
grep -roF '\ph{' paper/sections paper/appendix paper/main.tex | wc -l
grep -c '^@' paper/refs.bib
for k in synthidhf anthropicwatermark textgrainreport spacexsidocs; do
  printf '%-20s %s\n' "$k" "$(grep -c "$k" paper/sections/01-introduction.tex)"
done
git status --porcelain
```

Expected: `127`, `29`, then four lines reading `0`, and no `git status` output.
If a number differs, stop and report it before editing.

### Task 1 — Add the failing test: the intro names no vendor (1 min)

```sh
grep -c 'anthropicwatermark\|textgrainreport\|spacexsidocs' \
  paper/sections/01-introduction.tex
```

Expected: `0`, and exit status 1. That is the failing test. It passes in Task 3.

### Task 2 — Probe the five URLs (2 min)

```sh
for u in \
  "https://www.nature.com/articles/s41586-024-08025-4" \
  "https://huggingface.co/blog/synthid-text" \
  "https://www.anthropic.com/news/claude-text-watermark" \
  "https://cdn.openai.com/pdf/e9508624-d767-41b6-a26d-e34ca798ada6/textgrain-entropy-calibrated-watermarking-for-language-model-text.pdf" \
  "https://docs.x.ai/developers/advanced-api-usage/watermarking"; do
  printf '%s %s\n' "$(curl -sS -o /dev/null -w '%{http_code}' -L --max-time 30 "$u")" "$u"
done
```

Expected: five lines, each starting with `200`. A source that does not answer
200 is dropped, and its sentence is not written.

### Task 3 — Add the `spacexsidocs` bibliography entry (3 min)

Failing test first:

```sh
grep -c 'spacexsidocs' paper/refs.bib
```

Expected: `0`.

Append the entry to `paper/refs.bib`, directly after the `textgrainreport`
entry (it currently ends at line 206). With the `patch` tool, use this
`old_string`:

```bibtex
  howpublished = {Technical report, \url{https://cdn.openai.com/pdf/e9508624-d767-41b6-a26d-e34ca798ada6/textgrain-entropy-calibrated-watermarking-for-language-model-text.pdf}},
  note         = {Accessed 21 November 2026}
}
```

and this `new_string`:

```bibtex
  howpublished = {Technical report, \url{https://cdn.openai.com/pdf/e9508624-d767-41b6-a26d-e34ca798ada6/textgrain-entropy-calibrated-watermarking-for-language-model-text.pdf}},
  note         = {Accessed 21 November 2026}
}

@misc{spacexsidocs,
  author       = {{SpaceXAI}},
  title        = {Output Watermarking},
  year         = {2026},
  howpublished = {SpaceXSI Developer Docs, \url{https://docs.x.ai/developers/advanced-api-usage/watermarking}},
  note         = {Last updated 13 November 2026; accessed 26 November 2026}
}
```

Run the same test again:

```sh
grep -c 'spacexsidocs' paper/refs.bib
grep -c '^@' paper/refs.bib
```

Expected: `1`, then `30`.

Commit:

```sh
git add paper/refs.bib
git commit -m "Add the SpaceXAI watermarking documentation to the bibliography"
```

### Task 4 — Write the four vendor sentences into paragraph one (5 min)

Open `paper/sections/01-introduction.tex`. The failing test from Task 1 still
returns `0`.

With the `patch` tool, replace the whole of line 4. `old_string`:

```latex
Provenance marks for generated text are now deployed at scale. SynthID-Text, the scheme Google ships with Gemini, biases the sampling distribution at generation time and detects the bias later from the token sequence alone \citep{synthidtext}. The same design space contains green-list schemes that boost a keyed subset of the vocabulary \citep{kgw}, exponential and Gumbel variants that key the sampler noise \citep{kuditipudi}, and distortion-free constructions with formal guarantees \citep{christ}. What these schemes share is that the signal is spread thinly across every token: a mark is a statistical property of the whole passage, and each sentence carries only a small part of the evidence.
```

`new_string`:

```latex
Provenance marks for generated text are now deployed at scale. Google ships SynthID-Text with Gemini \citep{synthidtext,synthidhf}. Anthropic applies a variant of the same scheme to Claude worldwide \citep{anthropicwatermark}. OpenAI released textGrain, an entropy-calibrated alternative \citep{textgrainreport}. SpaceXAI documents SynthID-Text watermarks on Grok API text \citep{spacexsidocs}. SynthID-Text biases the sampling distribution at generation time and detects the bias later from the token sequence alone \citep{synthidtext}. The same design space contains green-list schemes that boost a keyed subset of the vocabulary \citep{kgw}, exponential and Gumbel variants that key the sampler noise \citep{kuditipudi}, and distortion-free constructions with formal guarantees \citep{christ}. What these schemes share is that the signal is spread thinly across every token: a mark is a statistical property of the whole passage, and each sentence carries only a small part of the evidence.
```

Why this word order: Google introduces the scheme, Anthropic and OpenAI follow,
SpaceXAI closes. The mechanism sentence still carries the Nature citation, so
`synthidtext` keeps its place as the technical reference.

Run the Task 1 test:

```sh
grep -c 'anthropicwatermark\|textgrainreport\|spacexsidocs' \
  paper/sections/01-introduction.tex
grep -o 'synthidhf\|anthropicwatermark\|textgrainreport\|spacexsidocs' \
  paper/sections/01-introduction.tex | wc -l
```

Expected: `1`, then `4`. (The first command counts matching lines, and all
three keys sit on line 4. The second counts the four distinct keys.)

Commit:

```sh
git add paper/sections/01-introduction.tex
git commit -m "Cite four vendor text-watermark deployments in the introduction"
```

### Task 5 — Style check on the edited paragraph (2 min)

```sh
sed -E 's/\\citep\{[^}]*\}//g; s/\\citet\{[^}]*\}//g; s/\\[a-zA-Z]+\{?//g; s/[{}]//g' \
  paper/sections/01-introduction.tex > "$TMPDIR/intro-stripped.txt"
.venv/bin/python .agents/skills/chat/ste100/scripts/ste-lint.py "$TMPDIR/intro-stripped.txt"
```

Expected: the same 7 findings as the baseline, ending with
`7 violations (5 hard, baseline 0)` and exit status 1. The five hard findings
are pre-existing long sentences on lines 4, 6, 10, 13, and 15. If the count
rises to 8, one new sentence is too long. Split it.

Manual check of the four new sentences: each is under 14 words, active voice,
no semicolon, and no phrasal verb.

### Task 6 — Build the paper and check that the citations resolve (4 min)

```sh
make -C paper pdf
grep -c 'Output written' paper/main.log
grep -ciE 'undefined (citation|reference)' paper/main.log
grep -roF '\ph{' paper/sections paper/appendix paper/main.tex | wc -l
pdftotext -q paper/main.pdf - | grep -ci 'spacexsidocs\|SpaceXAI'
pdftotext -q paper/main.pdf - | grep -ci 'textgrain'
```

Expected, in order: exit 0, `1`, `0`, `127`, at least `2`, at least `4`. The
`127` must not change. The `2` counts `SpaceXAI` in the prose and in the
reference list, against a baseline of `0`. The `4` counts `textGrain`, against a
baseline of `3`.

If `\ph{` moves off 127, a paragraph was lost. Restore it and redo Task 4.

### Task 7 — Record the new entry in the verification log (3 min)

`docs/citation-verification.md` says "Entry count: 29" and covers 29 entries.
That statement is now false. Patch line 8 to:

```markdown
**Entry count:** 29 at this run; 30 after the `spacexsidocs` addition recorded in
the last section of this file.
```

Then append this section at the end of the file:

```markdown
## Vendor page added, 2026-11-26 16:10 local

`refs.bib` now carries 30 entries. The addition is `spacexsidocs`, cited in
`paper/sections/01-introduction.tex` with the other three vendor sources.
Behavioural change only: no other entry was touched, and the W5.1 verdicts above
stand as recorded.

| Entry | Probe | Result |
| --- | --- | --- |
| `spacexsidocs` | `curl -L https://docs.x.ai/developers/advanced-api-usage/watermarking` | HTTP 200 on 2026-11-26; page title "Output Watermarking \| SpaceXSI Docs", last updated 13 November 2026 |

No scholarly index covers a vendor documentation page, so the entry is
UNVERIFIED in the same sense as the other seven `@misc` entries: reachable, not
content-verified. The page states that the Grok implementation "uses SynthID
Text", which is the claim the introduction cites it for.
```

Commit:

```sh
git add docs/citation-verification.md
git commit -m "Record the SpaceXAI documentation entry in the verification log"
```

### Task 8 — Final gate (2 min)

```sh
make test
make lint
git status --porcelain
git log --oneline -4
```

Expected: pytest passes, `ruff check` reports "All checks passed!" or no
findings, `git status` is empty, and the four newest commits are the three
above plus the prior head (`28e93c4`).

## Tests / validation

The repo has no test that reads LaTeX, so each task carries a shell assertion
instead of a pytest case. Order is test-first:

1. `grep -c 'anthropicwatermark\|textgrainreport\|spacexsidocs' paper/sections/01-introduction.tex` → `0` before, `1` after.
2. `grep -c 'spacexsidocs' paper/refs.bib` → `0` before, `1` after.
3. `grep -c '^@' paper/refs.bib` → `29` before, `30` after.
4. `grep -ciE 'undefined (citation|reference)' paper/main.log` → `0` after the build.
5. `grep -roF '\ph{' ...| wc -l` → `127` before and after.
6. `ste-lint` hard violations → `5` before and after.
7. PDF text contains `SpaceXAI` → `0` before, at least `2` after.

## Risks, tradeoffs, and open questions

1. **Naming: SpaceXAI versus SpaceXSI.** The user asked for "spacexai". The
   documentation page titles itself "SpaceXSI Docs", and a 5 November 2026
   report says xAI became SpaceXAI and then SpaceXSI. The plan uses `SpaceXAI`
   in the prose and in the bib `author`, with the served name kept in
   `howpublished`. If the rename settles on SpaceXSI, change one word in
   two places (`paper/refs.bib` author and the intro sentence) and rebuild.
2. **"Deployed at scale" now covers two opt-in vendors.** OpenAI's textGrain is
   off by default for API customers, and Grok API text watermarking is off by
   default. The sentences therefore say "released" and "documents", not
   "watermarks all output". A reviewer may still push on the first sentence. If
   that comes up, change it to "Provenance marks for generated text are now a
   product feature at every major provider." and cite the same four sources.
3. **Google is cited twice in one paragraph** (`synthidtext` and `synthidhf`).
   This is deliberate: the Nature paper supports "ships with Gemini", and the
   release post supports the open implementation. Merging them into one cite
   would weaken one claim.
4. **Reference list grows by one line.** Page breaks may shift by a line. The
   box-warning set in `paper/main.log` may change. An overfull hbox in the
   introduction would mean one new sentence needs a shorter phrasing.
5. **Out of scope.** `paper/sections/02-related-work.tex` and §06 already
   discuss these schemes. Do not touch them. Do not edit `PLAN.md`. It has no
   box for this change.

## Definition of done

- `paper/sections/01-introduction.tex` paragraph one cites all four vendors.
- `paper/refs.bib` has 30 entries, and `spacexsidocs` resolves in the PDF.
- `make -C paper pdf` exits 0, no undefined citations, `\ph{` count still 127.
- `docs/citation-verification.md` records the new entry with a date and a probe.
- Three commits on `main`, working tree clean.
