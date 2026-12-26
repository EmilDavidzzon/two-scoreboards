# Two scoreboards for one war

Does it matter what a prediction market settles on? During the 2026 closure of the Strait of Hormuz, one group of Polymarket contracts paid out on the ship count that IMF PortWatch derives from tracking signals. Another group paid out on political events in the same war. From 1 August PortWatch saw about {{VisLate}}% of the tankers implied by published estimates. This project tests whether the odds that settled on the count followed the oil price less closely.

**No difference was found. The test would have found a gap of the size in G6 about {{PowerTimes}} times out of 10.** G6 is the power check in [GATE.md](GATE.md), and that gap is {{GapSix}} in log-odds per standard deviation of the 12-hour Brent return. This applies to the registered test, which caps the largest 1% of odds changes at each end. Without the cap a gap of {{GapSix}} is not excluded: the estimate is then {{RobRawHone}} (95% interval {{RobRawHoneCI}}).

The registered estimate is {{MainHoneEst}} (95% interval {{MainHoneCI}}). The change after 1 August is {{MainHtwoEst}} ({{MainHtwoCI}}, p = {{MainHtwoCal}}, or {{MainHtwoHolm}} after the correction for two tests). The political odds alone move by {{YardEst}}.

The test for a change after 1 August is weak. Both groups followed oil so loosely by then that it would have found even a complete loss of the PortWatch group's response in only {{PowerLoss}}% of samples. That question stays open.

Separate Claude sessions then checked the work and found faults in the oil and odds data. With those removed, the change after 1 August is {{RobFixHtwo}} (p = {{RobFixHtwoCal}}, or {{RobFixHtwoHolm}} after the correction for two tests), which does not pass. In other versions of the registered test the change nearly disappears: {{RobDailyHtwo}} with daily steps, {{RobLimitsHtwo}} with price limits of 0.05 and 0.95, and {{RobStartHtwo}} when only the starting price must be usable. It turns negative ({{RobRawHtwo}}) without the cap on extreme odds changes.

One of seven feasibility checks failed on the first run: a Brent price was there for {{GthreeFirst}}% of the steps, and the limit was 90%. The wording of the check was changed after that number was seen, but before any odds were compared with oil returns. It then gave {{GthreeSecond}}%. If steps that jump between contract months count as missing, it gives {{GthreeStrict}}%, below the limit.

The main caveat: the two groups are about different events, not only different settlement sources.

- [Dashboard](https://emildavidzzon.github.io/two-scoreboards/)
- [Paper (PDF)](https://emildavidzzon.github.io/two-scoreboards/report.pdf)
- [Preregistration](PREREGISTRATION.md), committed before any odds were compared with oil returns
- [Feasibility checks](GATE.md), including the first run, which failed one check
- [Independent checks and what they changed](docs/AUDIT.md)
- [Second audit, after publication, and what was done about it](docs/SECOND_AUDIT.md)

Two further results: surprises in the political odds do not explain more of Brent than surprises in the PortWatch-settled odds, and none of {{FcTests}} tests found that adding odds improves a forecast of Brent.

## Reproduce it

Python 3.12 and a LaTeX installation with latexmk.

```bash
uv venv --python 3.12 .venv && uv pip install -r requirements.txt
```

The paper builds from committed files alone:

```bash
cd report && make
```

The tests on simulated data and on the committed files:

```bash
.venv/bin/python -m pytest
```

The full analysis needs the raw files, which are not committed. `data/manifest.jsonl` lists the address, time, size and SHA-256 of each. The fetch scripts in `src/fetch/` download them again, but the sources may have changed since. Then, in this order:

```bash
.venv/bin/python -m src.gate.calendar
.venv/bin/python -m src.gate.power
.venv/bin/python -m src.analysis.main
.venv/bin/python -m src.analysis.robustness
.venv/bin/python -m src.analysis.favar
.venv/bin/python -m src.analysis.forecast
.venv/bin/python -m src.analysis.after_audit      # not registered, answers the referee report
.venv/bin/python -m src.analysis.after_replication # not registered
.venv/bin/python -m src.analysis.after_timing      # not registered
.venv/bin/python -m src.analysis.after_second_audit # not registered, answers the second audit
.venv/bin/python -m src.report.site
.venv/bin/python -m src.report.tables
```

`src.analysis.main` refuses to overwrite its result unless it is told that the run is a bug fix.

## Where things are

| Folder | Content |
|---|---|
| `config/` | the contracts with a hash of their rules, and the published tanker estimates |
| `data/` | manifest of the raw files, and derived series that may be shared |
| `src/` | code: `fetch`, `gate`, `model`, `analysis`, `report` |
| `results/` | every estimate as JSON |
| `report/` | the paper; `generated/` is written by code |
| `site/` | the dashboard |
| `docs/` | decisions, data terms, search log, audits |
| `papers/` | cited papers whose licence allows redistribution |

## Sources

- [report/SOURCES.md](report/SOURCES.md): every cited work with the version read, link, download time, SHA-256 and licence
- [report/citation_audit.md](report/citation_audit.md): what each work is cited for, with page numbers
- [docs/DATA_TERMS.md](docs/DATA_TERMS.md): the datasets and repositories used, with links and what their terms allow

A paper's PDF is in `papers/` only if its licence clearly allows that.

## Who did what

Emil Fekete Davidsson chose the topic and set the conditions for the project. The question was developed together with Claude, an AI model made by Anthropic. Claude wrote the code, ran the analyses and drafted the text, following a design fixed before the results were known.

## Data and licence

Code is under the MIT licence. What each data source allows is in [docs/DATA_TERMS.md](docs/DATA_TERMS.md). Yahoo Finance prices were used in the tests and are not in this repository. Ship counts: Source: International Monetary Fund, PortWatch, Daily Chokepoints Data. Oil price in the charts: Source: U.S. Energy Information Administration (Dec 2026). Nothing here is trading advice.

Finished project. Data frozen on 26 December 2026.
