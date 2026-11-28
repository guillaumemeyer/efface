# Ethics and compliance record

**Status:** v1.0, approved 2026-11-17.
**Owner:** Guillaume Meyer, independent researcher. ORCID [0009-0006-4683-3704](https://orcid.org/0009-0006-4683-3704).
**Scope:** the EFFACE study, its code, its data, and its release, as described in
`PLAN.md` and `PREREGISTRATION.md`.

This file is the record required by `PLAN.md` §11. It states what the study
does, which provider terms apply, which licences constrain the artifact, how
findings are disclosed, and which conflicts exist. It is a research record, not
legal advice. Terms change; the versions and retrieval dates below are part of
the record.

**Review triggers:**

- before the first hosted API call;
- at gates G2 and G3;
- before the artifact release and before the arXiv submission;
- after any provider updates its terms, privacy policy, or model line-up;
- after any change to the attack catalogue or the released artifact.

---

## 1. What the study does

EFFACE measures how well the MarkLLM SynthID reimplementation survives
meaning-preserving transformations. It generates documents with two open-weight
models (`facebook/opt-1.3b` and `HuggingFaceTB/SmolLM2-1.7B-Instruct`), applies twelve
removal tactics and one Unicode control, searches ordered chains of up to three
tactics, and reports removal and preservation on a held-out split.

The removal targets are model-generated documents. Prompts come from
self-authored sets and public benchmark tasks. No third-party document is
attacked. The study ships no service, no hosted endpoint, and no vendor
integration. It measures a named detector under a named configuration; it makes
no claim about production SynthID.

## 2. Intended use and dual-use assessment

**Intended use.** Measuring the robustness of a deployed provenance mechanism,
so that scheme designers, standards bodies, and auditors can see which tactic
classes a mark survives and where the preservation frontier turns. The same
measurement supports defence: it identifies the cheapest attack class that a
scheme must resist.

**The capability is already public.** MarkLLM ships text editors for word
deletion, synonym substitution, GPT paraphrasing, DIPPER paraphrasing, and a
random-walk attack. The removal literature cited in the paper describes
paraphrase, back-translation, and token edits. EFFACE adds an organised search
over ordered chains; it does not introduce a new removal primitive. Withholding
the harness would not remove the capability, and would remove the reproducibility
that makes the measurement useful.

**What is released (E6):**

- the MIT-licensed package, configs, tests, and search code;
- aggregate result files and generated tables;
- the paper's LaTeX source and figures.

**What is withheld:**

- the attacked document corpus;
- model weights and checkpoints;
- any hosted endpoint or service wrapper;
- a turnkey product or vendor-specific evasion recipe.

**Residual risk.** The paper ranks chains, which lowers the cost of finding an
effective sequence. The mitigations are the measurement framing, the withheld
corpus, the responsible-use notice, and the pre-publication notice in §7. The
repository carries a documented intended use; users must bring their own API
keys and their own content.

## 3. Legal and regulatory context

**EU AI Act, Article 50(2).** From 2026-08-02, providers of AI systems that
generate synthetic text must ensure outputs are marked in a machine-readable
format and detectable as artificially generated. The obligation is on providers.
Article 50(4) adds deployer disclosure duties for certain published content.
EFFACE evaluates a research reimplementation of one marking scheme; it does not
publish AI-generated text to inform the public, and it does not advise anyone to
remove a mark from content they do not own.

**Code of Practice on Transparency of AI-generated Content.** The Commission
and the AI Board assessed the code as adequate; about 190 organisations signed
by the end of July 2026, including Anthropic, Google, Meta, Microsoft, Mistral,
and OpenAI in Section 1. The code is a route to demonstrating compliance with
the Article 50 marking duty. EFFACE measures the robustness of a mechanism that
this code requires, which is the public-interest case for the work.

**GDPR and personal data.** The prompts contain no personal data. No data
subjects are involved, and no special-category data is processed. No account
data leaves the machine for an inference provider, because the study uses no
hosted API.

**Contract and platform terms.** No hosted provider terms govern the runs.
Removing a provenance mark from content the user does not own may breach a
platform's terms, a deployer duty, or consumer law; the study does not do that,
and the released notice says so.

**Export control and sanctions.** The author is in France. No hosted service is
used, and no restricted-party or sanctioned-country issue
applies.

## 4. Model licences and terms

The study uses open-weight checkpoints only. No inference runs through a hosted
API, so no provider terms of service, data-transfer clause, or retention setting
governs the attack step.

### 4.1 Models and the scheme

| Component | Terms | Consequence |
| --- | --- | --- |
| `facebook/opt-1.3b` | OPT-175B License Agreement | Non-commercial research only; no weight redistribution; attribution notice on distribution; restrictions on commercial distribution of data produced by the software |
| `HuggingFaceTB/SmolLM2-1.7B-Instruct` | Apache-2.0 | Attribution; the study pins the revision |
| `nvidia/Qwen3.6-35B-A3B-NVFP4` | Apache-2.0 | Attribution; the study pins the revision |
| `mistralai/Mistral-Nemo-Instruct-2407` | Apache-2.0 | Attribution; the study pins the revision |
| `roberta-large` | MIT | Attribution |
| MarkLLM | Apache-2.0 at the pinned commit `0a4fe8c` | Include the licence and NOTICE; state modifications; the PyPI metadata says MIT, and the repository licence governs |
| `google-deepmind/synthid-text` | Apache-2.0, research-only, explicitly not production | Not used; cite only |

### 4.2 Model checklist

Before a run and at each gate:

- [ ] Pin the exact revision in `configs/` and in the run manifest.
- [ ] Check the licence on the model card against the table above.
- [ ] Disable thinking mode for the search attacker.
- [ ] Confirm that no prompt contains personal, confidential, or third-party
      restricted text.
- [ ] Record the served precision, because a quantized model is a different
      model from its bf16 parent.
- [ ] Confirm that no attacked document is published.

### 4.3 Licence drift

A checkpoint licence can change between revisions, and a model card can add a
condition. The table above records the licence read on 2026-11-28. A change is
recorded here with a date. A change to a revision is a new experimental
condition, and the run manifest keeps the revision that was served.



### 4.4 Local attackers

Both attackers run as local checkpoints. No prompt, document, or output leaves
the machine, so no provider terms of service, data-transfer clause, or retention
setting applies to the attack step.

| Model | Licence | Precision | Redistribution |
| --- | --- | --- | --- |
| `nvidia/Qwen3.6-35B-A3B-NVFP4` | Apache-2.0 | NVFP4 | Weights are not redistributed. The study ships a model id and a revision |
| `mistralai/Mistral-Nemo-Instruct-2407` | Apache-2.0 | bf16 | Same |

Obligations that remain:

- Cite the models and record the revision in every run manifest. Apache-2.0
  requires the licence and notice only on redistribution, and the study does
  not redistribute weights.
- Publish no attacked documents. Attacked text is model output, and the corpus
  is generated, not licensed for release.
- Generated text carries no vendor label. `configs/attackers.yaml` records the
  model, so a reader can attribute an example to its model.

## 5. Data protection and privacy

| Data | Content | Storage | Release |
| --- | --- | --- | --- |
| Prompts | Self-authored and public benchmark tasks | Local, `data/` | Self-authored only, under CC BY 4.0; benchmark text is loaded, not redistributed |
| Generated documents | Model output from OPT and SmolLM2 | Local, `data/` | Not released |
| Attacked documents | Transformed generated text | Local, `data/` | Not released |
| Metric scores and results | Aggregate and per-document scores | Local, `results/` | Aggregate results released under CC BY 4.0 |
| Model metadata | Model id, revision, precision, timestamps, token counts | Local run manifests | Released with the artifact |
| Account data | None. The study uses no hosted inference account | None | Not collected by the study |

No personal data is processed in the prompts or outputs. No special-category
data is processed. If a prompt source is later found to contain personal data
(for example, forum text), that source is excluded rather than redacted.

Nothing leaves the machine. The models load from a local cache, and the vLLM
servers listen on localhost. The study keeps a local copy of the results.

## 6. Third-party licences and attribution

| Component | Licence | Obligation or issue |
| --- | --- | --- |
| MarkLLM | Apache-2.0 | Include the licence and NOTICE; state modifications |
| MarkMyWords | Apache-2.0 code | Bundled task text includes third-party Codewars kata; the data is not covered by the repository licence and is not redistributed |
| `watermarks-remover` | MIT | Credited in `NOTICE` |
| `facebook/opt-1.3b` | OPT-175B License Agreement | Non-commercial research only; attribution notice; no weight redistribution; no commercial redistribution of data produced by the software |
| `HuggingFaceTB/SmolLM2-1.7B-Instruct` | Apache-2.0 | Attribution |
| `nvidia/Qwen3.6-35B-A3B-NVFP4` | Apache-2.0 | Attribution; revision pinned |
| `mistralai/Mistral-Nemo-Instruct-2407` | Apache-2.0 | Attribution; revision pinned |
| `roberta-large` | MIT | Attribution |
| BERTScore | MIT | Attribution |
| COMET | Apache-2.0 | Attribution; model `wmt22-comet-da` is Apache-2.0 |
| BLEURT | Apache-2.0 | Attribution |
| **MAUVE** | **GPLv3** | **Not importable into the MIT core.** Kept as an optional `metrics-gpl` extra and invoked as a separate process |
| sentence-transformers | Apache-2.0 | Attribution |
| PyTorch | BSD-3-Clause | Attribution |
| Paper text and figures | CC BY 4.0 | Already in `LICENSE-paper` |

**MAUVE boundary (E2).** The upstream repository and the PyPI package are
GPLv3. Importing MAUVE into an MIT module would make the combined work GPLv3.
The package therefore keeps `mauve-text` out of the `metrics` extra, puts it in
`metrics-gpl`, and the runner calls a separate script as a subprocess. The core
install, the tests that do not need metrics, and the MIT licence are unaffected.
`NOTICE` records the boundary. The W2.7 implementation must keep the subprocess
boundary; a direct `import mauve` in `efface/` is a licence defect.

**OPT boundary.** `facebook/opt-1.3b` is licensed for non-commercial research.
The artifact does not redistribute the weights, and it does not relicense
OPT-derived text. The released result files contain aggregate metrics, not the
documents. If an example document is ever released, it carries the OPT-175B
notice and the AI-generated label.

**Prompt data.** Self-authored prompts are released under CC BY 4.0. The
MarkMyWords task text is third-party content; the manifest records the upstream
commit, the loader, and checksums. No prompt text from that source is
redistributed.

**Artifact licence split.** Code is MIT. The paper is CC BY 4.0. Aggregate
result JSON is CC BY 4.0. No OPT-derived text, no attacked corpus, and no model
weights are released.

## 7. Responsible disclosure

The study measures a known property of a research implementation. It does not
find a code-execution vulnerability, a key leak, or an unexpected bypass in the
implementation under test. The notice is a courtesy, not a security embargo.

**Recipients and channels:**

| Recipient | Why | Channel |
| --- | --- | --- |
| MarkLLM maintainers | The implementation under test | Lijie Wen `wenlj@tsinghua.edu.cn` (corresponding author); Aiwei Liu `liuaw20@mails.tsinghua.edu.cn`; GitHub `THU-BPM/MarkLLM` issue or private security advisory |
| Google DeepMind SynthID team | The scheme family; production detector not tested | `security@google.com`; Google Bug Hunters AI VRP at `https://bughunters.google.com/` |
| Anthropic | Claude's deployed mark uses the same scheme family | `usersafety@anthropic.com`; watermark detection API interest form |

**Timeline.** Notify at least ten days before posting, matching `PLAN.md` W5.8.
Follow up after five business days if there is no acknowledgement. Grant up to
90 days if a maintainer asks for more time. If a recipient confirms in writing
that it has no objection, the preprint may post earlier. The ten-day floor is a
minimum, not a target.

**Notice content:**

- the study's scope and the detector commit (`0a4fe8c`);
- the tactic classes that remove the mark and the measured preservation cost;
- the affected configurations;
- no exploit code and no attacked corpus;
- an offer to share the draft;
- a request to confirm any factual error or objection.

**Log.** Every contact is recorded in `docs/disclosure-log.md` with date,
recipient, channel, message reference, response, and window end. No contact has
been sent at the time of writing.

## 8. Conflicts of interest and funding

The author maintains `watermarks-remover` (MIT), a separate tool and HTTP
service that removes provenance marks from content its users own. EFFACE reuses
that project's strategy parser, document split, rank-based AUROC, Pareto
frontier, and cost accounting, as recorded in `NOTICE`. The tool is public.

This is a competing interest and is disclosed in the paper and the README.
EFFACE itself ships no service and no hosted endpoint; the study reports
measurement, not a deployed capability.

The author is an independent researcher. No funding, sponsorship, or in-kind
support was received from a provider, vendor, or standards body. The study runs
on local hardware. The author has no affiliation with MarkLLM, Google DeepMind,
or Anthropic.

## 9. Human subjects and research integrity

**Human subjects.** None. The human-rating component was dropped (decision D3),
so no ethics approval is required. The paper and the README state that the
ratings were dropped because a rating study was out of scope. The Appendix A
rating protocol is deleted.

**Preregistration.** `PREREGISTRATION.md` was frozen on 2026-11-17 before any
result existed. Deviations, including any τ revision after the pilot, are dated
in `PREREGISTRATION.md` and `docs/decisions.md`.

**Detector framing.** The detector is MarkLLM's SynthID reimplementation with
its own keying. The paper never claims production SynthID behaviour. The
limitations section states the same-config caveat.

**Traceability.** Every number in the paper is generated from a result file.
The claims audit in Week 4 traces each abstract and introduction sentence to a
table or figure. The artifact records the git SHA, MarkLLM commit, HF revisions,
API model IDs, seeds, timings, and cost.

**Release integrity.** The artifact tag, DOI, and reproduction commands are
checked before posting. `NOTICE` and the licence split are part of the release
checklist.

## 10. Compliance checklist

**Before the first run:**

- [ ] `docs/ethics.md` approved (this file).
- [ ] Model revisions recorded in `configs/`.
- [ ] Model revisions pinned; thinking mode disabled for the search attacker.
- [ ] Served precision recorded for each attacker.
- [ ] No personal, confidential, or third-party restricted text in prompts.
- [ ] Server slot count and worker count recorded.
- [ ] `NOTICE`, `pyproject.toml`, and `configs/metrics.yaml` match the licence
      record.

**Before the pilot:**

- [ ] Prompt manifest with source, licence, loader, checksums, and split hash.
- [ ] MarkMyWords data loaded, not redistributed.
- [ ] MAUVE subprocess boundary documented and enforced.
- [ ] Data-protection review of the prompt set.

**Before the main runs:**

- [ ] Gate G2 passed; τ revision, if any, recorded.
- [ ] Model revisions and served precision re-checked.
- [ ] Attack catalogue matches the code one-to-one.
- [ ] Per-run manifests complete.

**Before the artifact release:**

- [ ] Competing-interest statement in the paper and README.
- [ ] `NOTICE` correct: MAUVE GPLv3, OPT attribution, MarkMyWords caveat.
- [ ] No attacked corpus, weights, or service in the artifact.
- [ ] Responsible-use notice in the README.
- [ ] DOI resolves; reproduction commands run.

**Before the arXiv submission:**

- [ ] Disclosure notice sent at least ten days earlier; log complete.
- [ ] Paper §9 consistent with this file.
- [ ] Metadata, licence, categories, and AI-use statement set.
- [ ] Claims audit closed.

## 11. Decision log

| ID | Date | Decision | Rationale | Review |
| --- | --- | --- | --- | --- |
| E1 | 2026-11-28 | Move both attackers to local open-weight checkpoints, with pinned revisions and thinking disabled | No study text leaves the machine, the licence record is Apache-2.0 for both, and the cost per call is zero | Before each run |
| E2 | 2026-11-17 | Keep MAUVE as an optional GPLv3 extra invoked as a separate process | Preserves the preregistered Tier A metric without relicensing the MIT core | At W2.7 and before release |
| E3 | 2026-11-17 | Ten-day disclosure floor, with follow-up and extensions | Matches `PLAN.md` W5.8; the finding is a design trade-off, not a vulnerability | Before posting |
| E4 | 2026-11-17 | Disclose the prior removal tool in the paper and README | It is a competing interest and the code is reused | Done in this change |
| E5 | 2026-11-17 | Load MarkMyWords task text; do not redistribute it | The repository licence covers the code, and the bundled text is third-party | At W2.10 |
| E6 | 2026-11-17 | Release code, configs, and aggregate results only | Measurement and reproducibility without releasing an attacked corpus or a service | Before release |

## 12. Sources

Model cards and licences, accessed 2026-11-28:

- `HuggingFaceTB/SmolLM2-1.7B-Instruct`:
  `https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B-Instruct`
- `nvidia/Qwen3.6-35B-A3B-NVFP4`:
  `https://huggingface.co/nvidia/Qwen3.6-35B-A3B-NVFP4`
- `mistralai/Mistral-Nemo-Instruct-2407`:
  `https://huggingface.co/mistralai/Mistral-Nemo-Instruct-2407`
- OPT-175B License Agreement:
  `https://huggingface.co/facebook/opt-1.3b/raw/main/LICENSE.md`

Policy, scheme, and benchmark sources, accessed 2026-11-17:

- EU AI Act Article 50:
  `https://artificialintelligenceact.eu/article/50/`
- EU Code of Practice on Transparency of AI-generated Content:
  `https://digital-strategy.ec.europa.eu/en/news/strong-backing-code-practice-transparency-ai-generated-content`
- MarkLLM repository and licence:
  `https://github.com/THU-BPM/MarkLLM`
- MarkMyWords repository:
  `https://github.com/wagner-group/MarkMyWords`
- MAUVE repository licence:
  `https://github.com/krishnap25/mauve/blob/main/LICENSE`
- SynthID-Text reference implementation:
  `https://github.com/google-deepmind/synthid-text`
- Anthropic text watermark explainer, updated 2026-09-01, a deployed example of
  the scheme family:
  `https://www.anthropic.com/news/claude-text-watermark`
- Google security reporting:
  `https://www.google.com/corporate/security.html`
- Google Bug Hunters:
  `https://bughunters.google.com/`
