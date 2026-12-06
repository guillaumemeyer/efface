# Figures

Generated figure assets live here. A script writes every file. Do not change a
file by hand.

| File | Script | Command |
| --- | --- | --- |
| `frontier-g1.pdf` | `scripts/plot_frontier.py` | `make figures` |
| `frontier-g2.pdf` | `scripts/plot_frontier.py` | `make figures` |
| `transfer.pdf` | `scripts/plot_transfer.py` | `make figure-transfer` |
| `ablation.pdf` | `scripts/plot_ablation.py` | `make figure-ablation` |

`make check-figures` fails when a `\includegraphics` target is missing or when
a PDF still carries the placeholder sentence. We track the directory so that
the build in `paper/README.md` has a real target.
