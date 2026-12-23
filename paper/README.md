# Paper source

LaTeX source for **EFFACE: The Removal–Preservation Frontier of SynthID-Text**.
The text carries held-out numbers and no placeholders as of 2026-12-06.

One body and one thin layer per venue. The body is never copied, so a number
changes once and every venue follows.

## Layout

| Path | Contents |
| --- | --- |
| `body.tex` | Section includes, bibliography, appendices. No preamble |
| `venues/<venue>/preamble.tex` | Document class, page budget, title, author block or anonymity |
| `venues/<venue>/sections/` | Files that replace a shared section for that venue only |
| `sections/` | One file per section, numbered in reading order |
| `appendix/` | Prompts, hyperparameters, extra results, reproducibility checklist |
| `venues/woot/appendix/` | Appendix that only the page-limited venue carries: limitations detail |
| `tables/` | Generated table fragments, written by the scripts in `../scripts/` |
| `figures/` | Generated figures: `frontier-g{1,2}.pdf`, `transfer.pdf`, `ablation.pdf`, written by `make figures`, `make figure-transfer`, and `make figure-ablation` |
| `refs.bib` | BibTeX entries for every work cited |
| `build/<venue>/` | Generated build directory. Not tracked |

Venues in the tree:

| Venue | Format | Notes |
| --- | --- | --- |
| `arxiv` | 11pt article, letter | Default. Named authors. No page cap |
| `woot` | USENIX two-column, 10pt | 13 pages of body text, double-blind |

## Build

```sh
make                     # arXiv build, copied to paper/main.pdf
make VENUE=woot          # build/woot/main.pdf
make arxiv               # stage, build, write efface-arxiv.tar.gz
make check-layout        # compile, then fail on an overfull box wider than 20pt
make check-anonymity     # fail when a build names the author
make clean               # remove the build directory and main.pdf
```

Each target runs `../scripts/bundle_paper.py` first. It copies the shared
files into `build/<venue>/`, applies the venue layer on top, and writes a
`main.tex` that is the venue preamble plus `\input{body}`.

`make` uses [Tectonic](https://tectonic-typesetting.github.io/), which downloads
packages on first use and runs BibTeX itself (`brew install tectonic`). The
`latexmk` target needs a full TeX Live installation, and the `fallback` target
needs a plain `pdflatex`/`bibtex` install. `make arxiv` is the arXiv check: it
builds in an empty directory and packs the result, so a missing source fails
before upload.

The PDF and the arXiv bundle are build artifacts and are not tracked. CI builds
both on every push and uploads them as the `paper` artifact. The release
workflow rebuilds them and attaches `efface-preprint.pdf` and
`efface-arxiv.tar.gz` to a GitHub release. See `../.github/workflows/ci.yml` and
`../.github/workflows/release.yml`.

`make -C .. check-layout` fails when a table or paragraph spills past the text
block. Tectonic reports an overfull box in the log and still produces a PDF, so
the check runs as its own CI step.

## Placeholders

`make -C .. check-placeholders` must report "no placeholders". When a sentence
needs a number that no result file provides, delete the sentence rather than
invent the number.

## Conventions

- Citations use `natbib` numeric style. Add new entries to `refs.bib` and cite with `\citep{key}`.
- Tables use `booktabs` rules and no vertical lines.
- New sections go in `sections/` with a two-digit prefix and an `\input` line in `body.tex`.
- A venue-only section goes in `venues/<venue>/sections/11-venue-extra.tex`. A venue-only appendix goes in `venues/<venue>/appendix/`, and `body.tex` includes `appendix/e-limitations-detail.tex` when the file exists.
- A sentence that differs by venue is a macro in each preamble, not a copied section. See `\competinginterest` and `\venueopening`.
- Report a number only when a file in `results/` backs it.
