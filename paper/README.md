# Paper source

LaTeX source for **EFFACE: The Removal–Preservation Frontier of SynthID-Text**.
The text carries held-out numbers and no placeholders as of 2026-12-06.

## Layout

| Path | Contents |
| --- | --- |
| `main.tex` | Preamble, title block, section includes, bibliography, appendices |
| `sections/` | One file per section, numbered in reading order |
| `appendix/` | Prompts, hyperparameters, extra results, reproducibility checklist |
| `tables/` | Generated table fragments, written by the scripts in `../scripts/` |
| `figures/` | Generated figures: `frontier-g{1,2}.pdf`, `transfer.pdf`, `ablation.pdf`, written by `make figures`, `make figure-transfer`, and `make figure-ablation` |
| `refs.bib` | BibTeX entries for every work cited |

## Build

```sh
make            # tectonic -X compile main.tex --keep-logs -> main.pdf
make latexmk    # latexmk -pdf main.tex
make fallback   # pdflatex + bibtex + pdflatex + pdflatex
make arxiv      # stage in an empty directory, build, write efface-arxiv.tar.gz
make check-layout  # compile, then fail on an overfull box wider than 20pt
make clean      # remove build products, including main.pdf
```

`make` uses [Tectonic](https://tectonic-typesetting.github.io/), which downloads
packages on first use and runs BibTeX itself (`brew install tectonic`). The
`latexmk` target needs a full TeX Live installation, and the `fallback` target
needs a plain `pdflatex`/`bibtex` install. `make arxiv` is the arXiv check: it
copies the sources to an empty directory, builds there, and packs the result.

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
- New sections go in `sections/` with a two-digit prefix and an `\input` line in `main.tex`.
- Report a number only when a file in `results/` backs it.
