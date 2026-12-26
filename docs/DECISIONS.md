# Decisions

All dated 26 December 2026. None was based on a relation between odds and oil. The first table was written during the first run of the gate; two of its rows were replaced by the correction in `GATE.md` and are marked.

| Choice | Alternatives | Reason |
|---|---|---|
| Deadlines are read from the question text, at 23:59:59 New York time | `endDate` from the API | `endDate` is wrong for at least one contract (peace deal by June 30 is dated May 31) |
| "Will Strait of Hormuz traffic not return to normal in 2026?" is left out | include it with the sign reversed | it is the mirror image of the contract for December 31, 2026 and would count it twice |
| G2 counts a step when at least one contract per arm has a usable price at its start; the version that needs both ends is reported too | only one of the two | the prompt does not say which end; both pass G2 |
| (replaced) "Days when Brent trades" means weekdays with at least one hourly bar; other definitions are reported | days with 12 or more bars; all days with a bar | plain reading; G3 fails under all of them |
| (replaced) Friday evening steps stay in the G3 count | leave them out because the market is closed | the prompt defines the steps by day and does not exclude them; leaving them out after seeing the result would change a threshold in practice |
| Kpler's pre-war level for March is 15.1 mb/d, derived from its own page | 14.6 mb/d in the pinned table, partly from a Reuters quote | the Reuters figure could not be confirmed |
| Power simulation masks one to three steps around each ICE Brent expiry | mask one step | the exact roll time in Yahoo's series was not established; masking more is the cautious choice |
| Power uses unadjusted 5% tests | Holm-adjusted | the gate says "at the 5% level" |

## After the correction to G3, before the freeze

| Choice | Alternatives | Reason |
|---|---|---|
| G3 passes on the wording of the correction, although many `BZ=F` prices come from another contract month | count those steps as missing, which gives 87.0% and a stop | the correction defines what counts as missing: holidays and holes in the data. Adding a definition of my own would change the gate. The fault is stated at the top of `GATE.md` and in the paper |
| Steps that start and end on different contract months have no return in the main test | keep them; replace the jump with WTI's move | section 5 sets roll steps to missing for the same reason. Both alternatives are reported as robustness |
| A jump is an hour with a Brent move above 2% that also exceeds WTI's by 2% in the same direction | 2.5% or 3% (31 and 28 steps instead of 30) | the count hardly depends on it |
| The H2 cut-off comes from samples 1 to 2,000 and its power from samples 2,001 to 4,000 | the same samples for both | a cut-off judged on the samples that set it looks better than it is |
| H2's p-value enters the Holm correction as its rank among the simulated p-values without a gap | use the raw p-value with a changed cut-off | gives 5% at the 5% level and also a correct value at 2.5%, which Holm needs |
| Dated Brent (EIA, through the `datasets/oil-prices` repository) is the line in public charts | Yahoo futures | Yahoo's terms do not allow derived data to be published; the EIA's data are in the public domain |
| Papers are cited only from open versions that were opened. Kilian (2009), Manski (2006), Politis and Romano (1994), Diebold and Mariano (1995), Arslanalp et al. (2021), IMF WP 2026/218 and Ng et al. (2026) were not reachable | cite them from memory | the build prompt says to leave them out |

## After the freeze

| Change | Kind | Reason, and numbers before and after |
|---|---|---|
| The first forecast run stopped at a check that sets A, B and C are scored on the same days. In the version with every contract, set A had been taken from the main version's days. It now runs on the days of its own version | bug fix | no forecast result had been printed or saved, so there are no numbers from before |
| The FAVAR's posterior draws of the error covariance left out the prior scale matrix | bug fix, found by a test on simulated data | fixed before the model was run on real data |
| Six of the eight currency series were one day old. Yahoo's bar dated D holds the price at 00:00 UTC of D, and it was read as the price at the end of D. The six are moved by one day. The bars of CNY and INR match about 01:00 UTC of D and stay, because moving them would use a price from after the forecast time | bug fix, found by the timing audit. The registration asks for the latest daily change | political first: political share 3.1% to 2.7%, PortWatch share 6.0% to 5.7%, P 0.18 to 0.16. PortWatch first: 1.6% to 1.5%, 7.5% to 7.0%, P 0.02 to 0.03. Forecasts: smallest raw p 0.068 to 0.038, smallest Holm p 1.00 to 0.92, tests passed 0 of 24 before and after, best five-day R² 10.2% to 11.7%. The main test does not use these series |
| The stored step counts before and after the break in the variants with a break on 1 July and 1 September counted from 1 August | bug fix, found by the timing audit. The counts were not shown anywhere | July: 126 and 138 to 90 and 174. September: 126 and 138 to 164 and 100. No estimate changed |
| Four changes of delivery month that the registered jump rule misses, and odds prices set three or more hours after their stamp | not a bug: the code does what the registration says. The registered result stays, and corrected versions are reported next to it (`src/analysis/after_timing.py`) | not registered |
| Power at other effect sizes, the gap after 1 August, the main test without winsorising and without prices stamped before a contract's listed start | additions after the independent checks (`after_audit.py`, `after_replication.py`) | not registered |
| Every p-value for the change after 1 August is given before and after Holm's correction for two tests, and the versions in which the change nearly disappears or turns negative stand next to the corrected version | wording, asked for by Emil after publication | no estimate changed. As registered 0.14 and 0.28, corrected data 0.062 and 0.12. The text had said that the corrected version comes closer to passing, which is removed |
| The Brent check with jumps between contract months counted as missing is computed in `src/gate/jumps_as_missing.py` | addition, not a change to the gate | 275 of 316, 87.0%. With the changes of delivery month found after the results also counted, 272 of 316, 86.1% |
| The dashboard's data file was rounded to four decimals and the page rounded again. The file now has seven | bug fix in the display, found when the texts were compared with the page after publication | 17 displayed values changed by one in the last decimal, for example the WTI version from 0.050 to 0.049 and the political odds before August from -0.104 to -0.105 in the chart's table. The paper and the results were right |
| Wording of the portfolio card, of the sentence on the average gap in the paper's introduction, and of the summary in `SECOND_AUDIT_PROMPT.md` | wording, asked for by Emil after publication | no estimate changed. The introduction said that the PortWatch odds moved by 0.003 more, which can be read the wrong way round. They fell by 0.003 less |
| Links, SHA-256 values and licences of all cited works in `report/SOURCES.md`, links in the reference list, and links for every dataset in `DATA_TERMS.md` | addition, asked for by Emil after publication | no estimate changed. A PDF is committed only where the file or its page states a licence that clearly allows redistribution. That holds for one work. General terms of a website that exclude parts of the file, such as the Bank of Canada's logo, were not taken as clear |

Definitions that the registration left open, found by the independent recalculation. They were in the code before the results: a weekday without a Brent price at 00:00 UTC is skipped and its move belongs to the next day; OVX and VIX enter the forecasts as logarithms; share prices are adjusted for dividends; "flagged hours sum to more than 2%" means the sum of Brent's move in excess of WTI's.
