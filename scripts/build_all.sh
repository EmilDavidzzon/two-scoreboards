#!/bin/sh
# Rebuilds every output from results/ and data/raw/: derived data, tables, figures, paper, site, README and card.
set -e
cd "$(dirname "$0")/.."
.venv/bin/python -W ignore -c "from src.report.site import export; export()"
.venv/bin/python -W ignore -m src.report.tables 2>/dev/null
.venv/bin/python -m src.report.sources
make -C report >/dev/null
.venv/bin/python -W ignore -c "from src.report.site import pages; pages()"
