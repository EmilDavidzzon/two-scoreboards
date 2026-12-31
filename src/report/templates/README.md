# Two scoreboards for one war

During the 2026 closure of the Strait of Hormuz, some contracts on the prediction market Polymarket settled on the ship count that IMF PortWatch builds from tracking signals. Others settled on political events in the same war. Measured against published estimates, the count saw about {{VisEarly}}% of the tankers before 1 August and about {{VisLate}}% after. Did the odds that settled on the count follow the oil price less closely?

**No difference was found over the whole period, March to November 2026. Whether the link weakened after 1 August stays open.**

![Response of each group's odds to a rise in oil of one standard deviation, before and after 1 August, with 95% intervals](docs/fig_arms.png)

*How much the log-odds move when Brent rises by one standard deviation over 12 hours, with 95% intervals. Each group is estimated alone here. The gap in the text comes from the registered test, which compares the groups within the same step and adds controls, so it can't be read off the chart.*

- **Size.** The political odds fell by about {{YardOddsPct}}% ({{YardEst}} in log-odds) when Brent rose by one standard deviation over 12 hours, on average about {{VolAll}}%. The gap to the PortWatch-settled odds is {{MainHoneEst}} (95% interval {{MainHoneCI}}). A positive number means that the PortWatch-settled odds followed oil less. The upper end of the interval is about {{GapShareOfYard}}% of the political odds' estimated response. It is an average over the whole period.
- **What the test could see.** The registered test, which caps the largest 1% of odds changes at each end, would have found a gap of {{GapSix}} over the whole period about {{PowerTimes}} times out of 10. That gap is {{GapSixShare}}% of the political odds' own response, so this is a test for large differences. Without the cap, a version run after the results and not registered, such a gap is not excluded: the estimate is then {{RobRawHone}} (95% interval {{RobRawHoneCI}}).
- **After 1 August.** The gap changed by {{MainHtwoEst}} ({{MainHtwoCI}}, p = {{MainHtwoCal}}, or {{MainHtwoHolm}} after the correction for two tests). This test is weak: a complete loss of the PortWatch group's response would have been found in only {{PowerLoss}}% of simulated samples, and in {{PowerLossHolm}}% after the correction for two tests.
- **Main caveat.** The two groups are about different events, not only different settlement sources. Even an equal response would not prove that the source is irrelevant.
- **Two further results.** Unexpected moves in the political odds were not shown to explain more of Brent's variance than those in the PortWatch-settled odds. None of {{FcTests}} tests found that adding odds improves a forecast of Brent.

[Dashboard](https://emildavidzzon.github.io/two-scoreboards/) | [Paper (PDF)](https://emildavidzzon.github.io/two-scoreboards/report.pdf) | [Preregistration](PREREGISTRATION.md)

## What to know before relying on it

- **The registration is from the same day as the analysis.** It was pushed on 26 December 2026 at 19:14 UTC, and the main analysis ran less than two minutes later. The war and the path of oil prices were known by then. No odds had been compared with the real order of oil returns. [PREREGISTRATION.md](PREREGISTRATION.md) lists what had been seen.
- **One feasibility check failed first.** A Brent price was available at both ends of {{GthreeFirst}}% of the steps, and at least 90% was required. The wording of the check was changed after that number was seen, but before any odds were compared with oil returns. It then gave {{GthreeSecond}}%. If steps in which the oil price series switches to another delivery month count as missing, it gives {{GthreeStrict}}%, which is too low. The first run is kept in [GATE.md](GATE.md).
- **The change after 1 August depends on the version.** It is {{RobWtiHtwo}} with WTI in place of Brent, the one of eleven variants that passes (p = {{RobWtiHtwoCal}}, or {{RobWtiHtwoHolm}} after the correction for two tests). It is {{RobDailyHtwo}} with daily steps, {{RobLimitsHtwo}} with price limits of 0.05 and 0.95, and {{RobStartHtwo}} when only the starting price must be usable. Two more versions were not registered and were run after the results: without the cap it is {{RobRawHtwo}}, and with the faults found in the oil and odds data removed it is {{RobFixHtwo}} (p = {{RobFixHtwoCal}}, or {{RobFixHtwoHolm}} after the correction for two tests).
- **The checks were made by Claude too.** [Four separate sessions](docs/AUDIT.md) checked the finished work, [one more](docs/SECOND_AUDIT.md) did so after publication, and [a group of critics](docs/CRITIQUE.md) went through everything on 31 December 2026. They share a model with the session that built the study, so they do not replace a human referee.

The registered wording of the main result is: "No difference was found. The test would have found a gap of the size in G6 about {{PowerTimes}} times out of 10." G6 is the power check in [GATE.md](GATE.md), and the gap is {{GapSix}} over the whole period. The sentence does not describe the test for a change after 1 August.

## Reproduce it

Python 3.12 and a LaTeX installation with latexmk.

```bash
uv venv --python 3.12 .venv && uv pip install -r requirements.txt
```

The tests on simulated data and on the committed files:

```bash
.venv/bin/python -m pytest
```

The paper builds from committed files alone. With another version of LaTeX the new PDF can differ from the committed one in its bytes, so copy it to the site before you run the tests again:

```bash
make -C report && cp report/report.pdf site/report.pdf
```

The full analysis needs the raw files, which are not committed. `data/manifest.jsonl` lists the address, time, size and SHA-256 of each. The first command downloads the hourly oil prices, and the other files are downloaded when a script first needs them. The sources may have changed since. In this order:

```bash
.venv/bin/python -m src.fetch.yahoo
.venv/bin/python -m src.gate.visibility
.venv/bin/python -m src.gate.brent
.venv/bin/python -m src.gate.calendar
.venv/bin/python -m src.gate.jumps_as_missing
.venv/bin/python -m src.gate.power 4000               # slow: 4,000 samples with 1,999 draws each
.venv/bin/python -m src.gate.power 4000 --start-only
.venv/bin/python -m src.analysis.main
.venv/bin/python -m src.analysis.robustness
.venv/bin/python -m src.analysis.favar
.venv/bin/python -m src.analysis.forecast
.venv/bin/python -m src.analysis.after_audit          # not registered, answers the referee report
.venv/bin/python -m src.analysis.after_replication    # not registered
.venv/bin/python -m src.analysis.after_timing         # not registered
.venv/bin/python -m src.analysis.after_second_audit   # not registered, answers the second audit
.venv/bin/python -m src.analysis.after_critique       # not registered, answers the critique
.venv/bin/python -m src.analysis.after_critique_power # not registered, slow: the same 4,000 samples
sh scripts/build_all.sh                               # tables, figures, paper, dashboard and this file, but not docs/fig_arms.png
```

`src.analysis.main` stops when `results/main.json` exists, as it does in a clone. To run it again, move that file away first or add `--bugfix`, and compare the new file with the committed one.

## Where things are

| Folder | Content |
|---|---|
| `config/` | the contracts with a hash of their rules, and the published tanker estimates |
| `data/` | manifest of the raw files, and derived series that may be shared |
| `src/` | code: `fetch`, `gate`, `model`, `analysis`, `report` |
| `results/` | every estimate as JSON |
| `report/` | the paper; `generated/` is written by code |
| `site/` | the dashboard |
| `docs/` | decisions, data terms, search log, audits, critique |
| `papers/` | cited papers whose licence allows redistribution |

## Sources

- [report/SOURCES.md](report/SOURCES.md): every cited work with the version read, link, download time, SHA-256 and licence
- [report/citation_audit.md](report/citation_audit.md): what each work is cited for, with page numbers
- [docs/DATA_TERMS.md](docs/DATA_TERMS.md): the datasets and repositories used, with links and what their terms allow

A paper's PDF is in `papers/` only if its licence clearly allows that.

## Who did what

The code, analysis and text were produced with Claude, an AI model made by Anthropic.

## Data and licence

The [MIT licence](LICENSE) covers the code in `src/`, `scripts/`, `tests/`, `docs/replication/` and `site/`. It does not cover the data in `data/derived/`, `site/data/` and `config/`, which stay under the terms of their sources ([docs/DATA_TERMS.md](docs/DATA_TERMS.md)), nor the fonts in `site/fonts/` (SIL Open Font License 1.1), nor `papers/mahrous2026.pdf` (CC BY 4.0). Yahoo Finance prices were used in the tests and are not in this repository. Ship counts: Source: International Monetary Fund, PortWatch, [Daily Chokepoints Data](https://portwatch.imf.org/datasets/3da2b9ca97684916b75c4013f95d18ab/about); averages are my own calculations. Oil price in the charts: Source: U.S. Energy Information Administration (Dec 2026). Nothing here is trading advice.

Finished project. Data frozen on 26 December 2026.
