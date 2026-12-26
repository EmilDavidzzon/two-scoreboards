# make: build report.pdf from the committed files in generated/. latexmk decides what is out of date, since a clone has the PDF but none of its logs. make numbers: rewrite generated/ from results/ (needs data/raw).
report.pdf:
	latexmk -pdf -interaction=nonstopmode -halt-on-error -jobname=report main.tex

numbers:
	cd .. && .venv/bin/python -m src.report.tables

clean:
	latexmk -C -jobname=report main.tex

.PHONY: report.pdf numbers clean
