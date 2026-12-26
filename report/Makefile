# make: build report.pdf from the committed files in generated/. make numbers: rewrite generated/ from results/ (needs data/raw).
report.pdf: main.tex references.bib sections/*.tex generated/*
	latexmk -pdf -interaction=nonstopmode -halt-on-error -jobname=report main.tex

numbers:
	cd .. && .venv/bin/python -m src.report.tables

clean:
	latexmk -C -jobname=report main.tex

.PHONY: numbers clean
