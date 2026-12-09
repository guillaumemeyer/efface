MAIN     = main
VENUE   ?= arxiv
BUILD    = build/$(VENUE)
TECTONIC ?= tectonic
LATEXMK  ?= latexmk
PY ?= $(if $(wildcard ../.venv/bin/python),../.venv/bin/python,python3)
LIMIT   ?= 20

# Shared sources plus the files the venue layer can override.
SOURCES = body.tex refs.bib $(wildcard sections/*.tex) $(wildcard appendix/*.tex) \
	$(wildcard tables/*.tex) $(wildcard figures/*.pdf) \
	$(wildcard venues/$(VENUE)/preamble.tex) $(wildcard venues/$(VENUE)/sections/*.tex)

# Tectonic is the default because it needs no separate BibTeX pass and is the
# only engine installed on the development machine.
all: pdf

# The bundle step writes build/<venue>/: shared files first, then the venue
# layer on top, then main.tex as the venue preamble plus \input{body}.
bundle:
	@$(PY) ../scripts/bundle_paper.py --venue $(VENUE)

# One compile for every venue. An arXiv build also refreshes paper/main.pdf,
# because CI and the release job publish that path.
compile: bundle
	cd $(BUILD) && $(TECTONIC) -X compile $(MAIN).tex --keep-logs
	@if [ "$(VENUE)" = "arxiv" ]; then cp $(BUILD)/$(MAIN).pdf $(MAIN).pdf; fi

pdf: compile

tectonic: pdf

# Kept for machines with a full TeX Live installation.
latexmk: bundle
	cd $(BUILD) && $(LATEXMK) -pdf -interaction=nonstopmode -halt-on-error $(MAIN).tex

# Without latexmk: three passes so that references and citations resolve.
fallback: bundle
	cd $(BUILD) && pdflatex -interaction=nonstopmode $(MAIN).tex
	cd $(BUILD) && bibtex $(MAIN)
	cd $(BUILD) && pdflatex -interaction=nonstopmode $(MAIN).tex
	cd $(BUILD) && pdflatex -interaction=nonstopmode $(MAIN).tex

clean: clean-intermediates
	rm -f $(MAIN).pdf
	rm -rf build

# Everything but the PDF. `arxiv` builds into a staging directory and must not
# delete the paper the reader may still want to open.
clean-intermediates:
	rm -f $(BUILD)/$(MAIN).aux $(BUILD)/$(MAIN).bbl $(BUILD)/$(MAIN).blg \
		$(BUILD)/$(MAIN).fdb_latexmk $(BUILD)/$(MAIN).fls $(BUILD)/$(MAIN).log \
		$(BUILD)/$(MAIN).out $(BUILD)/$(MAIN).toc $(BUILD)/$(MAIN).synctex.gz
	rm -rf $(BUILD)/$(MAIN).tectonic

# Stage the sources in an empty directory, build there, and pack the tarball.
# The build is the check that the tarball is self-contained. The bundler keeps
# figures/README.md out of the archive.
arxiv:
	@$(PY) ../scripts/bundle_paper.py --venue arxiv --out build/arxiv
	cd build/arxiv && $(TECTONIC) -X compile $(MAIN).tex --keep-logs
	tar -czf efface-arxiv.tar.gz -C build/arxiv \
		$(MAIN).tex body.tex refs.bib sections appendix tables figures
	@echo "wrote paper/efface-arxiv.tar.gz"

# Compile, then fail when a table or paragraph spills past the text block.
# Tectonic compiles a wide table without an error, so the log needs a check of
# its own. Compiling here keeps the target usable after `make arxiv`, which
# replaces the build directory.
check-layout: compile
	$(PY) ../scripts/check_layout.py --log $(BUILD)/$(MAIN).log --limit $(LIMIT)

# Fail when a build carries an author name, an ORCID, or a repository URL.
# An anonymous venue must pass this. The arXiv build is allowed to fail it.
check-anonymity:
	$(PY) ../scripts/check_anonymity.py --dir $(BUILD)

.PHONY: all bundle compile pdf tectonic latexmk fallback clean clean-intermediates \
	arxiv check-layout check-anonymity
