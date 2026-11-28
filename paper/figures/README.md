# Figures

Generated figure assets live here. `frontier.pdf` is produced by
`make figure` (or `python scripts/plot_frontier.py --row g1`) from the
results archive. The directory is tracked so that the build in
`paper/README.md` has a real target.

The tracked `frontier.pdf` is a placeholder page that says the figure is
pending. Replace it by running `make figure` after the G1 sweep writes
`results/measurements-g1-*.jsonl`. Do not hand-edit the PDF.
