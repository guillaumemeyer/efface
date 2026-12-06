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
make clean      # remove build products, including main.pdf
```

`make` uses [Tectonic](https://tectonic-typesetting.github.io/), which downloads
packages on first use and runs BibTeX itself (`brew install tectonic`). The
`latexmk` target needs a full TeX Live installation, and the `fallback` target
needs a plain `pdflatex`/`bibtex` install. `make arxiv` is the arXiv check: it
copies the sources to an empty directory, builds there, and packs the result.

The PDF is a build artifact and is not tracked. The release workflow attaches it
to a GitHub release. See `../.github/workflows/release.yml`.

## Placeholders

`make -C .. check-placeholders` must report "no placeholders". When a sentence
needs a number that no result file provides, delete the sentence rather than
invent the number.

## Conventions

- Citations use `natbib` numeric style. Add new entries to `refs.bib` and cite with `\citep{key}`.
- Tables use `booktabs` rules and no vertical lines.
- New sections go in `sections/` with a two-digit prefix and an `\input` line in `main.tex`.
- Report a number only when a file in `results/` backs it.
