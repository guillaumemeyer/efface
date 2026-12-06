# EFFACE

**The Removal–Preservation Frontier of SynthID-Text.**

[![Status: draft](https://img.shields.io/badge/status-draft-orange)](#status)
[![arXiv: pending](https://img.shields.io/badge/arXiv-pending-lightgrey)](#citation)
[![Paper: CC BY 4.0](https://img.shields.io/badge/paper-CC%20BY%204.0-lightgrey)](LICENSE-paper)
[![Code: MIT](https://img.shields.io/badge/code-MIT-blue)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](#setup)

This repository holds the paper and the code for **EFFACE**. EFFACE studies how much of a SynthID-Text-style watermark survives a given amount of meaning-preserving rewrite. The question is constrained. Among the known removal tactics, and among ordered compositions of up to three of them, which one gives the highest removal rate? It must stay at or above a fixed semantic-preservation floor.

## Status

> **Preprint v0.2.0.** The paper source is in [`paper/`](paper/). Every number in it comes from the files in `results/`. The study is complete on both generator rows and on the second-attacker ablation. What remains is submission: arXiv packaging and the public announcement.

Working documents: [`PLAN.md`](PLAN.md) for the task list, [`docs/decisions.md`](docs/decisions.md) for the locked design choices, and [`PREREGISTRATION.md`](PREREGISTRATION.md) for the frozen analysis protocol.

## Abstract

Text watermarking schemes of the SynthID-Text class embed a statistical signal in the sampling process, so the mark lives in the choice of tokens and not in attached metadata. Prior work measures how well such marks survive individual transformations. Each study uses its own operating point and rarely reports what the transformation costs in meaning. This paper asks the joint question. Given a fixed semantic-preservation floor, which single transformation, or which ordered chain of at most three, removes the watermark most reliably? We formalise the problem as a constrained search over an attack catalogue. We measure removal against a same-config detector under the generating key, at a per-document threshold and at a corpus-level true-positive rate. We select chains with a document-level composite of BERTScore and COMET. We evaluate the selection on a held-out split, cluster every interval by prompt, and audit the chains the search skips. The generators are two small open-weight models and the detector is a research reimplementation. On held-out prompts, two-tactic chains remove 0.88 to 0.92 of the marks while the preservation score stays between 0.81 and 0.86. A transfer check repeats the four selected cells under two further watermark schemes. Removal does not fall with chain depth in any arm, and we report the cell order as a directional replication. We release the catalogue, the search procedure, and the evaluation harness.

New to the topic? Read [PLAIN_WORDS.md](PLAIN_WORDS.md) first. It explains the title and the abstract without jargon.

## The paper

| Item | Location |
| --- | --- |
| LaTeX source | [`paper/main.tex`](paper/main.tex) |
| Build instructions | [`paper/README.md`](paper/README.md) |
| Bibliography | [`paper/refs.bib`](paper/refs.bib) |
| Compiled PDF | `paper/main.pdf`, produced by `make -C paper`. Not tracked. |

Section map:

| § | Title | File |
| --- | --- | --- |
| 1 | Introduction | [`paper/sections/01-introduction.tex`](paper/sections/01-introduction.tex) |
| 2 | Related work | [`paper/sections/02-related-work.tex`](paper/sections/02-related-work.tex) |
| 3 | Problem formulation | [`paper/sections/03-problem.tex`](paper/sections/03-problem.tex) |
| 4 | Attack catalogue | [`paper/sections/04-attack-catalogue.tex`](paper/sections/04-attack-catalogue.tex) |
| 5 | Searching over chains | [`paper/sections/05-combination-search.tex`](paper/sections/05-combination-search.tex) |
| 6 | Experimental setup | [`paper/sections/06-experimental-setup.tex`](paper/sections/06-experimental-setup.tex) |
| 7 | Results | [`paper/sections/07-results.tex`](paper/sections/07-results.tex) |
| 8 | Discussion | [`paper/sections/08-discussion.tex`](paper/sections/08-discussion.tex) |
| 9 | Limitations and ethics | [`paper/sections/09-limitations-ethics.tex`](paper/sections/09-limitations-ethics.tex) |
| 10 | Conclusion | [`paper/sections/10-conclusion.tex`](paper/sections/10-conclusion.tex) |
| A–D | Prompts, hyperparameters, extra results, checklist | [`paper/appendix/`](paper/appendix/) |

To build the PDF you need a TeX distribution with `latexmk`:

```sh
make -C paper
```

## Scope

The object of study is a **statistical, sampling-time text watermark** of the SynthID-Text class, detected from the token sequence alone. The study covers:

- removal tactics that change the token stream: paraphrase, back-translation, token edits, and regeneration.
- ordered chains of up to three such tactics.
- removal measured at a per-document threshold and at a corpus operating point.
- preservation measured with BERTScore and COMET, with BLEURT, MAUVE, and length ratio reported beside them.

Out of scope:

- file metadata and C2PA manifests, which carry provenance outside the text.
- image, audio, and video watermarks.
- invisible-Unicode and other edit-based text carriers, which appear only as a control row.
- watermark stealing, forgery, and spoofing, which are a different threat model.

## Contributions

1. **A catalogue.** Twelve removal tactics in four families, plus one control. Each tactic is defined operationally, traced to the paper that introduced or evaluated it, and implemented behind one interface.
2. **A search.** The search scores ordered chains of up to three tactics against a semantic floor fixed in advance. Pruning keeps the evaluation budget bounded, and a held-out split keeps the headline number honest.
3. **A frontier.** Removal and preservation are measured on the same documents across generators and domains and reported at two operating points. The frontier makes the marginal value of the third step explicit.

These are the paper's claims, and the held-out results in [`paper/sections/07-results.tex`](paper/sections/07-results.tex) support them.

## Repository layout

```text
efface/
├── README.md                  this file
├── LICENSE                    MIT, for code
├── LICENSE-paper              CC BY 4.0, for the paper text
├── CITATION.cff               machine-readable citation metadata
├── paper/                     LaTeX source of the paper
│   ├── main.tex
│   ├── sections/
│   ├── appendix/
│   ├── refs.bib
│   └── Makefile
├── src/
│   └── efface/                Python package
│       ├── watermark/         generation through the MarkLLM SynthID reimplementation
│       ├── attacks/           one module per tactic in the catalogue
│       ├── chains/            composition, ordering, intensity
│       ├── detect/            MarkLLM adapter and scoring
│       ├── evaluate/          removal, preservation, intervals
│       ├── search/            beam search, pruning, split handling
│       └── cli.py             command-line entry points
├── configs/                   generators, attackers, tactics, search, metrics
├── data/                      prompt sets and download manifests
├── scripts/                   thin wrappers for the commands in this README
├── results/                   generated reports and the JSON the tables read
└── tests/                     unit tests and a smoke run
```

## Setup

Requirements: Python 3.11 or newer, a MarkLLM checkout for the detector, and API keys for the hosted models you configure. Preservation metrics need the `metrics` extra (`uv pip install -e ".[metrics]"`), which pulls BERTScore and `unbabel-comet`. The first run downloads `roberta-large` and a COMET checkpoint. See [`docs/metric-calibration.md`](docs/metric-calibration.md).

```sh
git clone https://github.com/guillaumemeyer/efface.git
cd efface
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,plot]"
```

Install the detector:

```sh
git clone https://github.com/THU-BPM/MarkLLM.git ~/MarkLLM
export MARKLLM_DIR="$HOME/MarkLLM"
```

Configure the models. Keys live in the environment. Git ignores `.env`.

| Variable | Purpose |
| --- | --- |
| `QWEN_BASE_URL` | Search attacker endpoint, `http://localhost:8000/v1` |
| `QWEN_API_KEY` | vLLM key for the search attacker (`$VLLM_API_KEY`) |
| `MISTRAL_BASE_URL` | Ablation attacker endpoint, `http://localhost:8001/v1` |
| `MISTRAL_API_KEY` | vLLM key for the ablation attacker |
| `MARKLLM_DIR` | Path to the MarkLLM checkout used as the detector |
| `EFFACE_RESULTS_DIR` | Where run reports are written. Defaults to `results/`. |

Both attackers are local open-weight models served by vLLM. See
[`docs/models.md`](docs/models.md) for every model in the study. The container
definitions live in `~/compose.yaml`, outside this repository.

Every model identifier and version is pinned in `configs/`. A run whose config does not record the model version is rejected. A hosted-model update cannot shift a result without notice.

## Quickstart

The three commands below cover one prompt end to end.

```sh
# 1. Generate watermarked documents: one per prompt per key
python -m efface.cli generate --config configs/generators.yaml \
  --row g1 --prompts data/prompts.jsonl --limit 1 --output results/docs.jsonl

# 2. Apply one tactic, or an ordered chain, to every document
python -m efface.cli attack --tactic typo_noise --intensity 0.05 --input results/docs.jsonl
python -m efface.cli attack --strategy "typo_noise@0.05,random_edits@0.1" \
  --input results/docs.jsonl --output results/attacked.jsonl
```

The chain executor caches the text after every prefix under `--cache-dir`
(default `results/cache`), keyed by attacker, document, seed, and prefix. A
depth-3 extension of a depth-2 chain therefore skips the first two steps, and a
rerun reuses paid model calls. The attacker enters the key, so a rerun under a
new model never reuses the old model's text. Each record's `chain` lists the
steps that ran, with their measured character edit rate, and `resumed_at` says
how many prefixes came from the cache.

# 3. Score removal under each document's generating key
python -m efface.cli score --input results/docs.jsonl \
  --null results/null-g1.json --output results/scores.jsonl
```

`score` writes one record per document with the detector score, `n_eff`, the p-value, the null that produced it, the `removed` flag at α = 0.05, and the manifest inherited from generation. The same records feed the tables in the paper.

## Attack catalogue

The catalogue is the unit of comparison. Each tactic has one interface, one intensity parameter, and one implementation. Semantic cost is the expected loss of fidelity at the intensity used in the main sweep. The intensity unit is recorded per tactic in [`configs/tactics.yaml`](configs/tactics.yaml): target rewrite ratio, fraction of word positions, rule set, rewrite strength, pivot count or chain, fraction of content words, character error rate, full generation, or a full scrub.

The Closest relative column names a published system or study, not the system executed. Every model-backed row sends its prompt to Qwen3.6-35B-A3B, except masked infilling, which uses the local `roberta-large` filler. The local rows apply deterministic rules. No DIPPER or Three Bricks model is executed, and the He et al. pipelines are not reimplemented. [`docs/attack-catalogue.md`](docs/attack-catalogue.md) gives the operational difference per row.

| Tactic | Family | What it changes | Semantic cost | Closest relative | Implementation |
| --- | --- | --- | --- | --- | --- |
| Instruction paraphrase | Paraphrase | Whole-passage wording, kept close to the source | Low | Kirchenbauer et al. 2024 reliability study | `src/efface/attacks/model.py` |
| Discourse paraphrase | Paraphrase | Paragraph structure, sentence boundaries, wording | Medium | DIPPER (Krishna et al. 2023) | `src/efface/attacks/model.py` |
| Single-pivot back-translation | Back-translation | Token stream, through one pivot language | Medium | MarkMyWords translation perturbation (Piet et al. 2025) | `src/efface/attacks/model.py` |
| Multi-hop back-translation | Back-translation | Token stream, through two pivots | High | He et al. 2024 cross-lingual study | `src/efface/attacks/model.py` |
| Synonym substitution | Token edits | A seeded fraction of distinct content words | Low | Three Bricks (Fernandez et al. 2023) | `src/efface/attacks/model.py` |
| Random word edits | Token edits | Swap, insert, or delete at random positions | Low | MarkMyWords random perturbation (Piet et al. 2025) | `src/efface/attacks/local.py` |
| Typo and noise injection | Token edits | Character-level noise and misspellings | Low | MarkMyWords character perturbation (Piet et al. 2025) | `src/efface/attacks/local.py` |
| Masked-LM infilling | Token edits | A fraction of word positions, local context only | Low | Self-information rewrite (Cheng et al. 2025) | `src/efface/attacks/mlm.py` |
| Style normalisation | Token edits | Quotes, dashes, filler, and stock transitions by fixed rules | Low | MarkMyWords style perturbation (Piet et al. 2025) | `src/efface/attacks/local.py` |
| Document rewrite | Regeneration | Whole passage from a prompt, no chunk context | High | DIPPER (Krishna et al. 2023) | `src/efface/attacks/model.py` |
| Cross-lingual generation | Regeneration | Translated into the pivot, rewritten there, translated back | High | He et al. 2024 cross-lingual study | `src/efface/attacks/model.py` |
| Non-origin regeneration | Regeneration | The entire token stream, restated from its claims | High | He et al. 2024 regeneration study | `src/efface/attacks/model.py` |
| Unicode scrub (control) | Control | Invisible and zero-width characters only | None | MarkMyWords invisible-character probe (Piet et al. 2025) | `src/efface/attacks/local.py` |

The control row exists to separate two channels. A sampling-time mark does not travel in invisible characters, so the scrub should leave its detection score unchanged. If the score moves, the measurement is picking up something other than the statistical signal.

Cross-lingual generation is the pivot-chain variant. One model translates the document into French, the default and only pivot, rewrites the French translation at intensity 1.0, and translates the result back into English. Its intensity unit is the pivot count.

Two properties of the catalogue matter for the results. First, the families differ in how much of the token stream they replace, which is why a fixed semantic floor ranks them differently from a fixed edit budget. Second, every tactic that calls a model uses a model from a family different from the generator, so the attacker cannot reintroduce the generator's own mark.

## Combining tactics

A chain is an ordered tuple of up to three tactics, applied left to right. Order is part of the chain: paraphrase then back-translate yields a different document from back-translate then paraphrase, because each step conditions on the previous output.

With 12 tactics and depth at most three, the ordered space has 12 + 144 + 1,728 = **1,884 chains** at one intensity. Seven tactics have three intensity levels and five have one, so the crossed grid has 26 + 26² + 26³ = **18,278 cells**. The objective only needs the cells that sit on the preservation floor. EFFACE searches that surface in three passes:

1. Map every tactic at each swept intensity. The operating intensity is the admissible level with the highest removal.
2. Extend a diverse beam of width 8 (four slots by removal, two by preservation headroom, two by the family of the last step). Skip an extension whose predicted preservation is below τ − 0.10, and do not extend an order screen of 57 pairs that misses the 0.05 removal margin. Drop a measured chain that misses the semantic floor or that same margin against its best prefix.
3. On the top five chains and the best single, try the next stronger swept intensity and keep it only when the chain stays admissible and removal rises by at least 0.05.

Choose on the search split, report on the held-out split. Every evaluated chain is scored on the full search split.

The paper reports beam width, pruning margins, and the number of chains actually evaluated, so that the search cost is auditable. It also reports the marginal removal bought by the third step, since a pair that captures most of the achievable removal is the honest recommendation.

## Experimental protocol

Generators and schemes:

| Row | Model | Scheme | Sampling distribution available |
| --- | --- | --- | --- |
| G1 | `facebook/opt-1.3b` | MarkLLM SynthID reimplementation | Yes |
| G2 | `HuggingFaceTB/SmolLM2-1.7B-Instruct` | MarkLLM SynthID reimplementation | Yes |

Both rows are local Transformers models run through the same MarkLLM SynthID configuration, so the sampling distribution is available to the scheme. MarkLLM's SynthID is a research reimplementation with its own keying, not Google's reference implementation, and every removal number is relative to it. Google retired text-watermark detection on its API in August 2026, so the study has no vendor tier and makes no claim about production SynthID-Text detection.

Attackers, all from families other than the generator's:

| Role | Model | Used by |
| --- | --- | --- |
| Paraphrase and style | Qwen3.6-35B-A3B | Instruction paraphrase, discourse paraphrase, style normalisation, document rewrite |
| Translation | Qwen3.6-35B-A3B | All back-translation tactics |
| Masked infilling | `roberta-large` (local) | Masked-LM infilling |
| Synonym candidates | Qwen3.6-35B-A3B | Synonym substitution |
| Regeneration | Qwen3.6-35B-A3B | Non-origin regeneration |
| Second-attacker ablation | Mistral-Nemo-12B | Top five chains, best single, control |

One attacker is used per chain, so a chain's result is not confounded by a model switch inside the chain. The search runs on Qwen3.6-35B-A3B, served locally with thinking disabled. The top five chains, the best single tactic, and the control are re-run end to end with Mistral-Nemo-12B on the held-out split, and the paper reports the rank correlation and the largest removal change. Both attackers cost nothing per call, so the ablation buys a second model family rather than a bigger bill.

Data:

| Domain | Source | Prompts | Target length |
| --- | --- | --- | --- |
| News writing | self-authored, CC BY 4.0 | 100 | 400 tokens |
| Long-form question answering | self-authored, CC BY 4.0 | 100 | 400 tokens |
| Creative writing | self-authored, CC BY 4.0 | 100 | 400 tokens |
| MarkMyWords tasks | Piet et al. 2025, CC BY 4.0 | 100 | 400 tokens |

Fixed settings:

- temperature 0.7, top-p 0.9, at most 400 new tokens and at least 200, batch size 8.
- three watermark keys per prompt (3, 42, 1234). Each document is scored under its generating key.
- a fixed seed list per stochastic tactic.
- documents below 150 tokens discarded and counted (8 on G1, none on G2).

All of these live in `configs/` and are restated in Appendix B of the paper.

## Metrics and decision rule

Removal:

- **Per-document removal rate** at `α = 0.05`: the fraction of documents where the same-config detector fails to reject the unwatermarked null under the key that generated the document, with a 95% prompt-clustered bootstrap interval and a document-level Wilson interval beside it.
- **TPR at 1% FPR**: the corpus-level true-positive rate of the detector at a false-positive rate read from the parametric unwatermarked null, computed over the pooled attacked and unattacked sets.
- **Detection check**: before any attack table, each generator row must show a detection rate of at least 0.80 at `α = 0.05`, with a Wilson lower bound of at least 0.70, on at least 200 documents.

Preservation:

- **BERTScore-F1** for embedding-level similarity to the source.
- **COMET** for adequacy and fluency against the source.
- **BLEURT** as a second learned judgement.
- **MAUVE** for distributional closeness between attacked and unattacked sets.
- **Length ratio**, because a tactic that shortens a document can inflate similarity scores.

The selecting preservation score `S` is the unweighted mean of BERTScore-F1 and COMET, normalised to `[0, 1]`. The harness takes no other metric into `S`. BLEURT, MAUVE, and length ratio are recorded as reported columns on the same documents and stay outside `S` and `τ`, so a tier change cannot move which chain wins. Per-metric values are reported so the composite can be reweighted. The semantic floor `τ` is fixed before the search and reported with every recommendation, along with results at `τ ± 0.05` and the fraction of documents below the floor.

## Results

Held-out numbers on 476 documents for G1 and 480 for G2. Removal is a per-document rate at $\alpha = 0.05$. $S$ is the mean of BERTScore-F1 and COMET.

| Row | Unattacked detection | Best single | Best pair | Best triple | Control |
| --- | --- | --- | --- | --- | --- |
| G1 (OPT-1.3B) | 0.855 | 0.809 at $S$ 0.834 | 0.878 at $S$ 0.812 | 0.838 at $S$ 0.814 | 0.084 at $S$ 0.971 |
| G2 (SmolLM2-1.7B) | 0.993 | 0.867 at $S$ 0.888 | 0.917 at $S$ 0.858 | 0.892 at $S$ 0.864 | 0.000 at $S$ 0.969 |

The third step does not pay on either row: it removes 0.040 less than the pair on G1 and 0.025 less on G2. The search evaluated 138 chains on G1 and 242 on G2. The second attacker reproduces the ordering on G2 (Spearman 0.505), but it pushes every G1 chain below the preservation floor (Spearman 0.764, $S$ 0.695 to 0.723).

The full tables are generated from `results/`: `tab:singles` and `tab:intensity` (`paper/tables/singles-g{1,2}.tex`, `intensity-g{1,2}.tex`), `tab:pairs`, `tab:triples`, `tab:perdomain`, `tab:length`, `tab:tau`, `tab:ablation-g1/g2`, and the frontier figures `fig:pareto-g1` and `fig:pareto-g2` (`paper/figures/frontier-g{1,2}.pdf`). Section~\ref{sec:results} of the paper carries every cell and its interval.

The recommendation is the frontier point with the highest removal among chains at or above `τ`, chosen on the search split and reported on the held-out split.

## Reproducing the paper

Each row names the paper label, the command that produces it, and the measured runtime. The table builders read `results/` and finish in seconds.

| Paper label | What it produces | Command | Runtime |
| --- | --- | --- | --- |
| search log | Every evaluated chain | `python scripts/run_search.py --row g1` | 55.3 h on G1, 48.3 h on G2 |
| holdout pass | Removal and $S$ per held-out document | `python scripts/measure_shortlist.py --row g1 --split holdout --attacker mistral_nemo --control` | about 8 h on G1, 4 h on G2 |
| `tab:singles`, `tab:intensity` | Single-tactic and intensity tables | `make tables ROW=g1` | seconds |
| `tab:pairs`, `tab:triples` | Best ordered pairs and triples | `python scripts/build_tables.py --row g1` | seconds |
| `tab:length`, `tab:tau`, `tab:perdomain` | Bucketed results | `python scripts/build_breakdowns.py --row g1` | seconds |
| `fig:pareto-g1`, `fig:pareto-g2` | Frontier figures, one per row | `make figures` | seconds |
| `fig:transfer` | Removal and preservation across the four cells, one line per scheme | `make figure-transfer` | seconds |
| `fig:ablation` | Second-attacker dumbbell for both rows | `make figure-ablation` | seconds |
| `tab:ablation-g1/g2` | Second-attacker ablation | `python scripts/build_ablation.py --row g1 --table paper/tables` | seconds |
| `tab:transfer` | Three-arm transfer | `python scripts/build_transfer_report.py` | seconds |
| audits | False-skip and off-beam samples | `python scripts/run_audits.py --row g1` | about 1 h per row |

A smoke run that takes under two minutes and exercises one tactic on one prompt set:

```sh
python -m efface.cli smoke --config configs/experiments/smoke.yaml
```

## Reproducibility checklist

Answers to the Machine Learning Reproducibility Checklist v2.0 (Pineau et al., 2021), matching Appendix D of the paper.

| Item | Status |
| --- | --- |
| Mathematical setting and algorithm described | Yes, paper §3 |
| Assumptions stated | Yes, paper §3 and §9 |
| Complexity analysis (time, space, sample size) | Partial. Per-tactic wall clock is in §6. The search budget and the evaluated-chain count in §5 bound the sample size. |
| Dataset statistics and splits | Yes, paper Table 3 |
| Excluded data and preprocessing described | Yes, paper §6 |
| Dataset downloadable | Yes. `data/prompts/*.jsonl`, rebuilt by `scripts/build_prompts.py`. The manifest records every digest. |
| Dependencies specified | Yes. `pyproject.toml` pins the runtime and the `metrics` extra. |
| Evaluation code | Yes. `src/efface/evaluate/`, with the tests in `tests/`. |
| Pretrained models named and versioned | Yes. `configs/generators.yaml` and `configs/attackers.yaml` pin every revision. |
| README maps each result to a command | Yes, the reproduction table above |
| Hyperparameter ranges and selection method | Yes, paper Appendix B |
| Number of evaluation runs | Yes, paper §6 |
| Statistic definitions | Yes, paper §7.1 and this README |
| Central tendency and variation | Yes. Wilson intervals for rates, mean and SD elsewhere. |
| Runtime or energy cost | Partial. 55.3 h on G1 and 48.3 h on G2. Energy is not measured. |
| Computing infrastructure | Yes. One NVIDIA GB10 with 128 GB of unified memory and CUDA 13. |

## Limitations

- **The detector is a same-config oracle.** It is configured with the scheme parameters and key family used at generation, which makes the study reproducible and bounds it. A vendor detector may aggregate differently, and nothing here certifies what a deployed checker reports.
- **One scheme family.** The study measures the SynthID-Text sampling bias, not the whole design space. Anthropic's Claude mark is a version of the same scheme, so the family result speaks to it. OpenAI's [textGrain](https://cdn.openai.com/pdf/e9508624-d767-41b6-a26d-e34ca798ada6/textgrain-entropy-calibrated-watermarking-for-language-model-text.pdf) uses a different construction, an optimal-transport coupling under an entropy budget, and this study does not measure it. The tactic catalogue and the method still apply, so the ordering of tactic classes should hold, but no removal rate transfers.
- **Semantic metrics are proxies.** They miss some factual corruptions and can be gamed by a tactic that keeps the opening intact. A specific failure mode is best read from the per-metric table rather than the composite.
- **No human evaluation.** A human rating study was out of scope, so preservation rests on the automatic metrics. Their blind spots limit the preservation claim.
- **Composition compounds loss.** A chain at the floor on average can still fail on individual documents. The per-document distribution is reported alongside the mean.
- **Length effects.** Detector power grows with tokens, and removal rates do not transfer to short passages.
- **Model drift.** Hosted models change without notice. A committed record of model identifiers and dates is the only mitigation.
- **Language coverage.** The evaluation is English-centric, while watermark strength is known to vary across languages.
- **Ceiling on guarantees.** Impossibility results rule out a scheme-independent guarantee. EFFACE measures what a named detector reports at a named operating point.

## Responsible use

The work measures the robustness of a deployed provenance mark. Scheme designers and standards bodies need that measurement to decide how much rewriting a mark should survive. The removal targets are model-generated documents. Prompts come from self-authored sets and public benchmark tasks. No third-party document is attacked. EFFACE ships no service and no hosted endpoint, and reports results at the level of tactic classes and frontiers. The author maintains [`watermarks-remover`](https://github.com/guillaumemeyer/watermarks-remover), a separate MIT tool that removes provenance marks from content its users own. EFFACE reuses its strategy parser and statistics code. That tool is a competing interest and is disclosed here. The compliance record, including the provider-terms review, is in [`docs/ethics.md`](docs/ethics.md).

## Citation

Machine-readable metadata is in [`CITATION.cff`](CITATION.cff). GitHub renders a "Cite this repository" panel from it. Until the arXiv ID lands:

```bibtex
@misc{efface2026,
  title   = {{EFFACE}: The Removal--Preservation Frontier of {SynthID-Text}},
  author  = {Meyer, Guillaume},
  year    = {2026},
  version = {0.2.0},
  note    = {Preprint, \url{https://github.com/guillaumemeyer/efface/releases/tag/v0.2.0}}
}
```

## References

### Watermarking schemes

- Dathathri, S., See, A., et al. *Scalable watermarking for identifying large language model outputs.* Nature 634, 818–823 (2024). [doi:10.1038/s41586-024-08025-4](https://doi.org/10.1038/s41586-024-08025-4)
- Kirchenbauer, J., Geiping, J., Wen, Y., Katz, J., Miers, I., Goldstein, T. *A Watermark for Large Language Models.* ICML 2023. [arXiv:2301.10226](https://arxiv.org/abs/2301.10226)
- Kuditipudi, R., Thickstun, J., Hashimoto, T., Liang, P. *Robust Distortion-free Watermarks for Language Models.* TMLR (2024). [arXiv:2307.15593](https://arxiv.org/abs/2307.15593)
- Christ, M., Gunn, S., Zamir, O. *Undetectable Watermarks for Language Models.* COLT 2024. [arXiv:2306.09194](https://arxiv.org/abs/2306.09194)
- Fernandez, P., Couairon, G., Jégou, H., Douze, M., Furon, T. *Three Bricks to Consolidate Watermarks for Large Language Models.* 2023. [arXiv:2308.00113](https://arxiv.org/abs/2308.00113)

### Removal attacks and robustness

- Kirchenbauer, J., Geiping, J., Wen, Y., Shu, M., Saifullah, K., Kong, K., Fernando, K., Saha, A., Goldblum, M., Goldstein, T. *On the Reliability of Watermarks for Large Language Models.* ICLR 2024. [arXiv:2306.04634](https://arxiv.org/abs/2306.04634)
- Krishna, K., Song, Y., Karpinska, M., Wieting, J., Iyyer, M. *Paraphrasing evades detectors of AI-generated text, but retrieval is an effective defense.* NeurIPS 2023. [arXiv:2303.13408](https://arxiv.org/abs/2303.13408)
- He, Z., Zhou, B., Hao, H., Liu, A., Wang, X., Tu, Z., Zhang, Z., Wang, R. *Can Watermarks Survive Translation? On the Cross-lingual Consistency of Text Watermark for Large Language Models.* ACL 2024. [arXiv:2402.14007](https://arxiv.org/abs/2402.14007)
- Piet, J., Sitawarin, C., Fang, V., Mu, N., Wagner, D. *Mark My Words: Analyzing and Evaluating Language Model Watermarks.* IEEE SaTML 2025. [arXiv:2312.00273](https://arxiv.org/abs/2312.00273)
- Zhang, H., Edelman, B. L., Francati, D., Venturi, D., Ateniese, G., Barak, B. *Watermarks in the Sand: Impossibility of Strong Watermarking for Generative Models.* ICML 2024. [arXiv:2311.04378](https://arxiv.org/abs/2311.04378)
- Cheng, Y., Guo, H., Li, Y., Sigal, L. *Revealing Weaknesses in Text Watermarking Through Self-Information Rewrite Attacks.* ICML 2025. [arXiv:2505.05190](https://arxiv.org/abs/2505.05190)
- Sadasivan, V. S., Kumar, A., Balasubramanian, S., Wang, W., Feizi, S. *Can AI-Generated Text be Reliably Detected?* TMLR (2024). [arXiv:2303.11156](https://arxiv.org/abs/2303.11156)
- Jovanović, N., Staab, R., Vechev, M. *Watermark Stealing in Large Language Models.* ICML 2024. [arXiv:2402.19361](https://arxiv.org/abs/2402.19361)

### Evaluation metrics

- Zhang, T., Kishore, V., Wu, F., Weinberger, K. Q., Artzi, Y. *BERTScore: Evaluating Text Generation with BERT.* ICLR 2020. [arXiv:1904.09675](https://arxiv.org/abs/1904.09675)
- Sellam, T., Das, D., Parikh, A. P. *BLEURT: Learning a Robust Metric for Text Generation.* ACL 2020. [arXiv:2005.01535](https://arxiv.org/abs/2005.01535)
- Rei, R., Stewart, C., Farinha, A. C., Lavie, A. *COMET: A Neural Framework for MT Evaluation.* EMNLP 2020. [arXiv:2009.12061](https://arxiv.org/abs/2009.12061)
- Pillutla, K., Swayamdipta, S., Zellers, R., Thickstun, J., Welleck, S., Choi, Y., Zettlemoyer, L. *MAUVE: Measuring the Gap Between Neural Text and Human Text using Divergence Frontiers.* NeurIPS 2021. [arXiv:2102.01454](https://arxiv.org/abs/2102.01454)

### Standards and checklists

- Pineau, J., Vincent-Lamarre, P., Sinha, K., Larivière, V., Beygelzimer, A., d'Alché-Buc, F., Fox, E., Larochelle, H. *Improving Reproducibility in Machine Learning Research.* JMLR 22(164), 2021. [Checklist v2.0](https://www.cs.mcgill.ca/~jpineau/ReproducibilityChecklist-v2.0.pdf)
- NeurIPS 2021 Paper Checklist. [neurips.cc](https://neurips.cc/Conferences/2021/PaperInformation/PaperChecklist)

## Materials and tooling

External projects the study depends on or compares against. Each is governed by its own license.

| Project | Role | Link |
| --- | --- | --- |
| MarkLLM | Reference schemes and the same-config detector | [THU-BPM/MarkLLM](https://github.com/THU-BPM/MarkLLM) |
| MarkMyWords | Benchmark tasks and tamper-resistance comparisons | [wagner-group/MarkMyWords](https://github.com/wagner-group/MarkMyWords) |
| DIPPER | Discourse-paraphrase method reference. Not executed, because the paraphrase family uses the attacker model. | [martiansideofthemoon/ai-detection-paraphrases](https://github.com/martiansideofthemoon/ai-detection-paraphrases) |
| Three Bricks | Token-substitution reference | [facebookresearch/three_bricks](https://github.com/facebookresearch/three_bricks) |
| Impossibility watermark | Quality-oracle random-walk attack implementation | [hlzhang109/impossibility-watermark](https://github.com/hlzhang109/impossibility-watermark) |
| Cross-lingual watermark project | Data and code for the pivot round-trip study | [cross-lingual-watermark.github.io](https://cross-lingual-watermark.github.io/) |

## License

Copyright © 2026 Guillaume Meyer.

Code is released under the [MIT License](LICENSE). The paper text and figures are released under [CC BY 4.0](LICENSE-paper).

MAUVE is GPLv3. It is isolated in the optional `metrics-gpl` extra and invoked as a separate process, so the core install remains MIT. See [`NOTICE`](NOTICE) and [`docs/ethics.md`](docs/ethics.md). `facebook/opt-1.3b` is used under the OPT-175B non-commercial research license. No weights or OPT-derived text are redistributed. MarkMyWords task text is third-party content and is not redistributed. Third-party material cited in the paper remains under its own license.

## Contact

Guillaume Meyer, independent researcher. Email [guillaume.meyer@outlook.com](mailto:guillaume.meyer@outlook.com) or ORCID [0009-0006-4683-3704](https://orcid.org/0009-0006-4683-3704). Open an issue for questions about the paper or the harness.
