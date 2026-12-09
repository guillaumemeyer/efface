MAIN    = main
TECTONIC ?= tectonic
LATEXMK ?= latexmk
PY ?= $(if $(wildcard ../.venv/bin/python),../.venv/bin/python,python3)

SOURCES = $(MAIN).tex refs.bib $(wildcard sections/*.tex) $(wildcard appendix/*.tex) \
	$(wildcard tables/*.tex) $(wildcard figures/*.pdf)

# Tectonic is the default because it needs no separate BibTeX pass and is the
# only engine installed on the development machine.
all: pdf

pdf: $(MAIN).pdf

$(MAIN).pdf: $(SOURCES)
	$(TECTONIC) -X compile $(MAIN).tex --keep-logs

tectonic: pdf

# Kept for machines with a full TeX Live installation.
latexmk:
	$(LATEXMK) -pdf -interaction=nonstopmode -halt-on-error $(MAIN).tex

# Without latexmk: three passes so that references and citations resolve.
fallback:
	pdflatex -interaction=nonstopmode $(MAIN).tex
	bibtex $(MAIN)
	pdflatex -interaction=nonstopmode $(MAIN).tex
	pdflatex -interaction=nonstopmode $(MAIN).tex

clean: clean-intermediates
	rm -f $(MAIN).pdf

# Everything but the PDF. `arxiv` builds into a staging directory and must not
# delete the paper the reader may still want to open.
clean-intermediates:
	rm -f $(MAIN).aux $(MAIN).bbl $(MAIN).blg $(MAIN).fdb_latexmk \
		$(MAIN).fls $(MAIN).log $(MAIN).out $(MAIN).toc $(MAIN).synctex.gz
	rm -rf $(MAIN).tectonic

# Stage the sources in an empty directory, build there, and pack the tarball.
# The build is the check that the tarball is self-contained. figures/README.md
# is repository documentation and stays out of the archive.
arxiv: clean-intermediates
	rm -rf $(MAIN).arxiv && mkdir -p $(MAIN).arxiv
	cp -r main.tex refs.bib sections appendix tables figures $(MAIN).arxiv/
	cd $(MAIN).arxiv && $(TECTONIC) -X compile main.tex --keep-logs
	tar -czf efface-arxiv.tar.gz -C $(MAIN).arxiv --exclude='figures/README.md' \
		main.tex refs.bib sections appendix tables figures
	@echo "wrote paper/efface-arxiv.tar.gz"

# Compile, then fail when a table or paragraph spills past the text block.
# Tectonic compiles a wide table without an error, so the log needs a check of
# its own. Compiling here keeps the target usable after `make arxiv`, which
# deletes the log.
check-layout:
	$(TECTONIC) -X compile $(MAIN).tex --keep-logs
	$(PY) ../scripts/check_layout.py --log $(MAIN).log

.PHONY: all pdf tectonic latexmk fallback clean clean-intermediates arxiv check-layout
