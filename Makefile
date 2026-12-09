# Local runs use the project venv. CI installs into the runner interpreter,
# so fall back to python3 when no venv exists.
PY ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
UV ?= uv
ROW ?= g1
MEASUREMENTS ?= results/measurements-$(ROW).jsonl

SINGLES ?= results/singles-$(ROW).json
TABLES ?= paper/tables

.PHONY: install test lint smoke tables rescore figure figures figure-transfer figure-ablation \
	pdf release check-placeholders check-figures check-layout arxiv

install:
	$(UV) venv --python 3.11 .venv
	$(UV) pip install -e ".[dev,plot]"

test:
	$(PY) -m pytest

lint:
	$(PY) -m ruff check .

smoke:
	$(PY) -m efface.cli smoke

figure:
	$(PY) scripts/plot_frontier.py --row $(ROW) --measurements $(MEASUREMENTS) \
		--out paper/figures/frontier-$(ROW).pdf

# Both rows, so neither run overwrites the other.
figures:
	$(MAKE) figure ROW=g1
	$(MAKE) figure ROW=g2

figure-transfer:
	$(PY) scripts/plot_transfer.py --report results/transfer/report.json \
		--out paper/figures/transfer.pdf

figure-ablation:
	$(PY) scripts/plot_ablation.py --out paper/figures/ablation.pdf

pdf:
	$(MAKE) -C paper tectonic

release:
	$(PY) scripts/release.py

tables:
	$(PY) scripts/build_tables.py --row $(ROW) --measurements $(MEASUREMENTS) \
		--singles $(SINGLES) --out $(TABLES)

# Shortlist re-score on the full search split (App. C).
rescore:
	$(PY) scripts/build_rescore.py --row $(ROW) --out $(TABLES)

check-placeholders:
	@if grep -rn '\\ph{' paper/sections paper/appendix paper/body.tex paper/venues; then \
		echo "placeholders remain"; exit 1; \
	else \
		echo "no placeholders"; \
	fi

# A missing figure can still compile, because the placeholder PDF exists.
# This target fails when a referenced figure is absent or still a placeholder.
check-figures:
	$(PY) scripts/check_figures.py

# A wide table still compiles. This target compiles the paper and then fails
# when a box spills past the text block.
check-layout:
	$(MAKE) -C paper check-layout

# The arXiv bundle is a build product, not a tracked file. CI builds it and
# attaches it to a release.
arxiv:
	$(MAKE) -C paper arxiv
