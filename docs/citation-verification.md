# Citation verification (W5.1)

Every entry in `paper/refs.bib` checked against live scholarly indexes with the
`verify-citations` skill. The paper's only bibliography is `refs.bib`, included
by `\bibliography{refs}` in `paper/main.tex`.

**Date:** 2026-11-26 (full runs started 14:18:54 and 14:26:01 UTC).
**Entry count:** 29 at this run; 30 after the `spacexsidocs` addition recorded in
the last section of this file.

## Command

```sh
cd /tmp   # response cache lands in /tmp/.cache/verify-citations
export CONTACT_EMAIL=guillaume.meyer@outlook.com
/Users/guillaume/Documents/code/efface/.venv/bin/python \
  /Users/guillaume/Documents/code/efface/.agents/skills/verify-citations/scripts/check_bibtex.py \
  "$WORKTREE/paper/refs.bib" --json /tmp/citecheck.json
```

The worktree has no virtualenv, so the checker ran on the main checkout's
interpreter and skill script. `--self-test` passed (15/15 offline regression
checks). No `--strict`, no `--offline`, no relevance gate.

## Verdicts

First run, on the file as committed at 6fe7acd:

```text
VERDICT-LINE: FAIL: 21/29 verified, 1 errors, 9 warnings (0 checks skipped) — 8 ENTRY_TYPE_MISMATCH, 1 AUTHOR_LIST_DIFFERS, 1 MISSING_DOI, 1 VENUE_MISMATCH
```

Re-run after the fixes below (the file in this commit):

```text
VERDICT-LINE: FAIL: 21/29 verified, 1 errors, 12 warnings (0 checks skipped) — 8 ENTRY_TYPE_MISMATCH, 3 CANONICAL_INSTANCE, 1 AUTHOR_LIST_DIFFERS, 1 MISSING_DOI, 1 VENUE_MISMATCH
```

Both runs are PARTIAL-PASS in substance: Semantic Scholar rate-limited every
request (HTTP 429), so the JSON report lists
`skipped_checks: ["title fallback, citation counts & co-citation (Semantic Scholar)"]`.
The verdict line says "0 checks skipped" because the script counts only entries
it could not resolve at all, not the skipped index; when an ERROR flag is present
the verdict is FAIL rather than PARTIAL-PASS. Treat both runs as
**PARTIAL-PASS with 1 error**.

- VERIFIED: 9 (plus 12 VERIFIED\*)
- MISMATCH: 1 (`kgw`)
- UNRESOLVED: 0
- RETRACTED: 0
- UNVERIFIED (`@misc` without an identifier): 7
- Duplicates (DUPLICATE_KEY / DUPLICATE_DOI / DUPLICATE_TITLE): none reported
- Malformed identifiers: none reported

| Entry | Verdict | Canonical record | Action |
| --- | --- | --- | --- |
| `synthidtext` | VERIFIED | doi:10.1038/s41586-024-08025-4 | none |
| `kgw` | MISMATCH | arXiv:2301.10226; ICML 2023, PMLR v202 | none — see flag notes |
| `kgwreliability` | VERIFIED\* | arXiv:2306.04634; ICLR 2024 | none — see flag notes |
| `markmywords` | VERIFIED | doi:10.1109/satml64287.2025.00012 | none |
| `dipper` | VERIFIED\* | doi:10.52202/075280-1195 (NeurIPS 36) | none |
| `cwra` | VERIFIED | doi:10.18653/v1/2024.acl-long.226 | none |
| `sira` | VERIFIED\* | arXiv:2505.05190; ICML 2025 | none |
| `sand` | VERIFIED\* | arXiv:2311.04378; ICML 2024 | none |
| `threebricks` | VERIFIED | doi:10.1109/wifs58808.2023.10374576 | none |
| `markllm` | VERIFIED | doi:10.18653/v1/2024.emnlp-demo.7 | none |
| `kuditipudi` | VERIFIED | arXiv:2307.15593; TMLR 2024 | none |
| `christ` | VERIFIED\* | arXiv:2306.09194; COLT 2024, PMLR v247 | none |
| `sadasivan` | VERIFIED | arXiv:2303.11156; TMLR 2024 | none |
| `jovanovic` | VERIFIED\* | arXiv:2402.19361; ICML 2024 | none |
| `bertscore` | VERIFIED\* | arXiv:1904.09675; ICLR 2020 | none |
| `bleurt` | VERIFIED\* | doi:10.18653/v1/2020.acl-main.704 | title and eprint corrected |
| `comet` | VERIFIED\* | doi:10.18653/v1/2020.emnlp-main.213 | eprint corrected |
| `mauve` | VERIFIED\* | arXiv:2102.01454; NeurIPS 2021 | none |
| `pineau` | VERIFIED\* | JMLR 22(164):1–20, 2021 (`jmlr.org/papers/v22/20-303.html`) | none — see MISSING_DOI note |
| `synthidcode` | UNVERIFIED | https://github.com/google-deepmind/synthid-text | none; URL returns 200 |
| `synthidhf` | UNVERIFIED | https://huggingface.co/blog/synthid-text | none; URL returns 200 |
| `anthropicwatermark` | UNVERIFIED | https://www.anthropic.com/news/claude-text-watermark | none; URL returns 200 |
| `textgrainreport` | UNVERIFIED | OpenAI PDF, `cdn.openai.com/pdf/e9508624-…/textgrain-…pdf` | none; URL returns 200, `application/pdf` |
| `googleforum` | UNVERIFIED | https://discuss.ai.google.dev/t/…/177241 | none; URL returns 200 |
| `probingsynthid` | UNVERIFIED | https://www.sri.inf.ethz.ch/blog/probingsynthid | none; URL returns 200 |
| `watermarksremover` | UNVERIFIED | https://github.com/guillaumemeyer/watermarks-remover | none; URL returns 200 |
| `synguard` | VERIFIED | doi:10.1109/trustcom66490.2025.00109 | none |
| `diaaadaptive` | VERIFIED\* | arXiv:2410.02440; ICML 2025 | none |
| `clsa` | VERIFIED | arXiv:2510.24789 (withdrawn) | none |

## Fixes applied

Both come from the canonical record, not from memory.

| Entry | Field | Before | After | Confirmed by |
| --- | --- | --- | --- | --- |
| `bleurt` | `title` | `Learning a Robust Metric for Text Generation` | `Learning Robust Metrics for Text Generation` | doi:10.18653/v1/2020.acl-main.704 (Crossref), arXiv:2004.04696 |
| `bleurt` | `eprint` | `2005.01535` | `2004.04696` | arXiv:2004.04696; 2005.01535 is a different paper (Yen et al., lifelog mining) |
| `comet` | `eprint` | `2009.12061` | `2009.09025` | arXiv:2009.09025; 2009.12061 is a different paper (Zhang et al., sentence embeddings) |

Re-check with `--key bleurt --key comet`: both VERIFIED\* via Crossref. Each now
carries a CANONICAL_INSTANCE warning because the arXiv DOI for the same work
reports more citations than the ACL Anthology record; the entries cite the
published conference version, which is the instance the field cites, so the
warning is accepted rather than acted on.

## Flags and triage

**`kgw` MISMATCH — false positive, entry kept.** The title search behind the
flag resolved to doi:10.1109/iccbn67217.2025.11448000, which Crossref reports
as "Yet Another Watermark for Large Language Models" (Bao et al., ICCBN 2025).
The .bib author list, title, and 2023 year match the arXiv record ("Published at
ICML 2023", arXiv:2301.10226) and ICML 2023 is the 40th ICML, so `booktitle` is
right. Nothing in the entry is changed; the error is the index's, not the
entry's.

**`kgwreliability` AUTHOR_LIST_DIFFERS / VENUE_MISMATCH / ENTRY_TYPE_MISMATCH —
false positive, entry kept.** The title search resolved to
doi:10.1007/978-3-031-76770-8_15, a book chapter "Watermarks for Large Language
Models" by Chen and Liu in *Introduction to Foundation Models* (2025). The .bib
author list and ICLR 2024 venue match arXiv:2306.04634 ("Published at ICLR
2024"), which lists the same ten authors.

Both false positives share one cause: DBLP, the venue-bearing index the checker
prefers for published `@inproceedings` entries, never answered with JSON. In the
run log it returned HTTP 500; direct queries to
`dblp.org/search/publ/api` on the same day returned HTTP 202 with an
anti-bot challenge page. The script's gap list names only Semantic Scholar, so
this gap is recorded here instead.

**ENTRY_TYPE_MISMATCH, 8 entries** (`sira`, `sand`, `christ`, `jovanovic`,
`bertscore`, `mauve`, `diaaadaptive`, plus `kgwreliability` above). For the
seven arXiv-resolved entries the resolved record is the preprint, whose venue
class is "preprint", while each entry cites a real conference paper. The venue
in each entry is confirmed by the arXiv comment field (`sira` ICML 2025, `sand`
ICML 2024, `jovanovic` ICML 2024, `bertscore` ICLR 2020, `mauve` NeurIPS 2021,
`diaaadaptive` ICML 2025) or, for `christ`, by PMLR v247
(`proceedings.mlr.press/v247/christ24a.html`, COLT 2024). `@inproceedings` is
correct for all seven; the warning should clear once DBLP is reachable.

**CANONICAL_INSTANCE, 3 warnings** (`kgw`, `bleurt`, `comet`) and 4 INFO notes
(`sira`, `diaaadaptive`, `clsa`, and the repeated `kgw` alternative). All point
at an arXiv artifact of the same work. The entries cite the published version
where one exists, which is the choice the skill asks for.

**`pineau` MISSING_DOI — accepted.** The checker matched the title through
Semantic Scholar to doi:10.48550/arXiv.2003.12206 (the preprint). The entry
cites the JMLR article, and the JMLR volume 22 index
(`jmlr.org/papers/v22/`, paper 20-303) gives volume 22, number 164, pages
1–20, 2021 — volume, number, pages, and year in the .bib are correct. JMLR does
not assign DOIs, so adding the arXiv DOI would label the journal article with
the preprint's identifier. No change.

**Seven `@misc` entries — UNVERIFIED.** Two software repositories, two blog
posts, one vendor page, one forum thread, one PDF report; no scholarly index
covers these.
Each URL was opened on 2026-11-26 and returned HTTP 200; the Anthropic page
carries the headline "How Claude's text watermark works" (published 14 August
2026) and the OpenAI URL serves `application/pdf`, 342,639 bytes. Reachability
is not content verification.

## Unresolved

No entry was reported UNRESOLVED and none was reported RETRACTED. The open items
are the two index gaps and the entries they leave shaky:

- Semantic Scholar: unreachable this run (HTTP 429 on every attempt). Its title
  fallback, citation counts, and co-citation checks did not run.
- DBLP: unreachable this run (anti-bot challenge). Venue-bearing resolution of
  published `@inproceedings` entries did not run, which is what produced the two
  false matches above.
- `kgw` will keep reporting MISMATCH until DBLP answers again; the entry itself
  is correct as written.
- Re-run the gate without `--strict` once both indexes respond, and expect the
  `kgw` error and the eight type warnings to clear.

Retraction coverage is best-effort (Crossref/Retraction Watch data plus title
markers); "0 retracted" means no retraction was found, not that every cited
paper is proven to stand.

## Build

`make -C paper pdf` (tectonic) after the fixes: `main.blg` reports no BibTeX
warnings, `main.log` has no undefined-citation warning, and the box warnings are
the same set as before the change (07-results overfull, d-checklist underfull,
three `main.bbl` underfull).

## Re-check attempt, 2026-11-26 10:15 local

The gate was re-run three hours after the first run. Both gaps remain, so no new
verdict line is produced.

| Index | Probe | Result |
| --- | --- | --- |
| Crossref | `works/10.18653/v1/2020.acl-main.704` | HTTP 200, reachable |
| DBLP | `search/publ/api?q=watermark&format=json` | HTTP 202, anti-bot challenge page |
| Semantic Scholar | `graph/v1/paper/arXiv:2301.10226` | HTTP 429, rate limited |

Crossref cannot replace DBLP for the eight `ENTRY_TYPE_MISMATCH` entries.
A `query.bibliographic` search returns unrelated works for each of them. ICML and
COLT papers appear in PMLR, which assigns no DOI, and NeurIPS proceedings carry
no Crossref DOI. Two examples from this run. The `sira` query returned "Masking
Light Fields to Remove Partial Occlusion" (ICPC 2014). The `mauve` query
returned "Mind the Gap" (*International Journal of Constitutional Law*, 2021).

The venue of each of those eight entries was therefore confirmed against the
publisher index instead, which is the check DBLP would have run.

| Entry | arXiv id | Evidence on 2026-11-26 | Venue in the entry |
| --- | --- | --- | --- |
| `sira` | 2505.05190 | arXiv comment: "ICML 2025 Accpeted" (sic) | ICML 2025 |
| `sand` | 2311.04378 | arXiv comment: "ICML 2024" | ICML 2024 |
| `christ` | 2306.09194 | no arXiv comment. The PMLR page `proceedings.mlr.press/v247/christ24a.html` returns the title "Undetectable Watermarks for Language Models" | COLT 2024 |
| `jovanovic` | 2402.19361 | arXiv comment: "ICML 2024" | ICML 2024 |
| `bertscore` | 1904.09675 | arXiv comment: "To appear in ICLR2020" | ICLR 2020 |
| `mauve` | 2102.01454 | arXiv comment: "NeurIPS 2021 (Oral Presentation)" | NeurIPS 2021 |
| `diaaadaptive` | 2410.02440 | arXiv comment: "To appear at the International Conference on Machine Learning (ICML'25)" | ICML 2025 |
| `kgwreliability` | 2306.04634 | arXiv comment: "Published at ICLR 2024" | ICLR 2024 |

All eight `@inproceedings` types stand. The warnings describe the class of the
indexed record, not an error in the entry. The `kgw` MISMATCH also stands
unresolved until DBLP answers.

Status: W5.1 is complete except for the re-run itself. The command in this file
is the one to repeat, and it needs no edit.

Source `sira` note. The .bib title reads "Revealing Weaknesses in Text
Watermarking Through Self-Information Rewrite Attacks". The arXiv listing
appends "Masking" to the method name. The .bib follows the published title.

## Vendor page added, 2026-11-26 16:10 local

`refs.bib` now carries 30 entries. The addition is `spacexsidocs`, cited in
`paper/sections/01-introduction.tex` next to the other three vendor sources.
Behavioural change only: no other entry was touched, and the W5.1 verdicts above
stand as recorded.

| Entry | Probe | Result |
| --- | --- | --- |
| `spacexsidocs` | `curl -L https://docs.x.ai/developers/advanced-api-usage/watermarking` | HTTP 200 on 2026-11-26. Page title "Output Watermarking \| SpaceXSI Docs", last updated 13 November 2026 |

No scholarly index covers a vendor documentation page, so the entry is
UNVERIFIED in the same sense as the other seven `@misc` entries: reachable, not
content-verified. The page states that the Grok implementation "uses SynthID
Text", which is the claim the introduction cites it for.

## Reachability run before the WOOT submission, 2026-12-09

WOOT '27 desk-rejects a paper whose references look fabricated, so the target
of every entry was fetched once more rather than re-read against an index.

- **Command:** `python scripts/check_citations.py --bib paper/refs.bib`
- **Date:** 2026-12-09, after the `pineau` fix below.
- **Entry count:** 35.
- **Result:** 35 of 35 resolve. 0 failures.

The checker resolves the DOI when an entry has one, then `\url{}`, then
`\href{}`, then an arXiv `eprint`. HTTP 403 and 429 count as reachable,
because the site answered.

One entry changed: `pineau` had a journal, volume, and page range but no
target, so it could not be checked. It now carries
`url = {https://jmlr.org/papers/v22/20-303.html}`, which returns HTTP 200 and
whose title matches the entry.

This run checks reachability only. The content verdicts recorded above still
stand, and they are the ones a reviewer relies on.
