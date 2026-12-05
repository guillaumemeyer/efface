PY ?= .venv/bin/python
UV ?= uv
ROW ?= g1
MEASUREMENTS ?= results/measurements-$(ROW).jsonl

SINGLES ?= results/singles-$(ROW).json
TABLES ?= paper/tables

.PHONY: install test lint smoke tables figure pdf release check-placeholders

install:
	$(UV) venv --python 3.11 .venv
	$(UV) pip install -e ".[dev]"

test:
	$(PY) -m pytest

lint:
	$(PY) -m ruff check .

smoke:
	$(PY) -m efface.cli smoke

figure:
	$(PY) scripts/plot_frontier.py --row $(ROW) --measurements $(MEASUREMENTS)

pdf:
	$(MAKE) -C paper tectonic

release:
	$(PY) scripts/release.py

tables:
	$(PY) scripts/build_tables.py --row $(ROW) --measurements $(MEASUREMENTS) \
		--singles $(SINGLES) --out $(TABLES)

check-placeholders:
	@if grep -rn '\\ph{' paper/sections paper/appendix paper/main.tex; then \
		echo "placeholders remain"; exit 1; \
	else \
		echo "no placeholders"; \
	fi
