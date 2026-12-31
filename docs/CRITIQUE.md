# The critique of 31 December 2026

Twenty-two critics went through the finished project, each with one field: econometrics, statistics and preregistration, Bayesian VAR, forecasting, oil trading, shipping and AIS, prediction markets, data forensics, recalculation of the numbers (two), consistency, citations (two), copy editing, figures, the web page, software, reproduction, a hostile referee, a hiring manager, law and data terms, and the timeline of the war. Three more then tried to refute the findings that mattered most.

**All of them are Claude sessions and share a model with the session that built the study.** They are not a substitute for a human referee.

## Verdict

No error was found in a registered result. The main test was run again from the raw files and matched `results/main.json`, and no conclusion depends on the seed of the bootstrap. The conclusions stand: no difference over the whole period, and an open question after 1 August.

The critics wrote 227 findings, many of them the same one seen from two sides. They were classed as A, an error of fact (71), B, a weakness in the design (18), C, for a later version (13), and D, wording or layout (125). The registered test, its result file, the registration and the two earlier audits were not touched.

## The findings that mattered most

| Finding | From | What was done |
|---|---|---|
| The paper did not say who settles a contract. Seven of the 68 political contracts were challenged, all on a permanent peace deal, and the six that paid out were challenged twice each. No PortWatch contract was | prediction markets, citations | new paragraph in Section 2, and a line on the dashboard. Checked in Polymarket's own data |
| The searches returned 59 more contracts of at least 100,000 dollars that settle on PortWatch's count. They were left out by their titles, and this was not disclosed | prediction markets | disclosed in the paper and in `DECISIONS.md`. Not added: that would be a new test after the results |
| The largest oil moves of the war are not in the test. The odds archive has no prices on 7 April, when Brent fell by about 14% in 12 hours | oil trader | disclosed in the paper and on the dashboard |
| The charts show dated Brent, the tests use futures, and the two were at times more than 20 dollars apart | oil trader | stated in the paper, the figure and the dashboard |
| 1 August, the break date, is also the day on which the United States called off strikes on Iran | timeline | stated in Section 7 and on the dashboard. A critic's run without the pause of 1 to 30 August gives a change of 0.027 instead of 0.028 |
| The upper end of the interval for the change after 1 August is twice a complete loss. The paper called it 72% of the earlier response, which made the test look sharper | referee | corrected |
| The check with random dates was read as evidence against 1 August. It has almost no power, because a real break would raise the other dates too | statistics | reworded in the paper and on the dashboard |
| The discussion used the factor model's lean towards the PortWatch odds, which its own section says is not a finding | referee, statistics, Bayesian VAR | sentence removed |
| "A complete loss would be found in 44% of samples" holds before the correction for two tests | statistics | stated. A critic's own runs give about a third after it |
| "9 times out of 10" is about a gap that lasts the whole period, not one that opens in August | statistics | stated wherever the figure is given |
| Kpler's weekly figures are preliminary and usually settle 1.5 to 2 times higher, and its figure for late September includes cargo moved between ships outside the strait | shipping, citations, numbers | stated. PortWatch's share after 1 August was probably lower than 7% |
| PortWatch has revised its counts upwards. For February the paper quoted 69.9 transits a day from a download in August, and the file of December gives 78.2 | shipping | both are given |
| "43% of the world's seaborne crude exports" is a share of what UN Comtrade records, which is much less than world trade | citations | replaced by the tonnes in the same source |
| The practical point about central banks did not follow, because their formula uses the level of the odds and this study tests how they respond | referee | rewritten |
| The full analysis could not be run again as the README described it: no command downloaded the oil prices, and the power simulation ran 500 samples and not 4,000 | software | commands corrected and seven tests added for the code that builds the steps. The complete list has not been run from an empty folder |
| The contract lookup on the dashboard said "in the main test" for eight contracts that never qualified, gave four contracts the wrong rule, and drew lines across holes in the data | web, forensics, consistency | corrected |

The rest were corrections of wording, page numbers, captions, table formats, data terms and code comments.

## Refuted, or corrected before use

- **Many more low prices in the PortWatch group than in the political one.** In the prices used here about a third are below 10 cents in both. The remark about a coarse price grid was left out.
- **"The PortWatch odds followed oil more closely before August."** This was a sentence written during the critique. The sign depends on the controls and on the cap, so it was taken out.
- **The controls hide an effect.** For the change after 1 August they make the estimate larger.
- **A quarter-size discount could not be seen.** That holds at low odds only.
- **The timing check leaves the main estimates as they were.** The change after 1 August goes from 0.028 to 0.036, which is now in the text.
- **The table of the power simulation hides which samples it uses.** The text above it said so already.

## Not changed

- Volume can be set against volume, using PortWatch's own estimate of tonnage. A critic gets about 18% before 1 August and 1.5% after, which would make the break look sharper than the registered 26% and 7%. The registered measure stays.
- PortWatch's tanker count had already fallen before the war. With December to February as the base, the same critic gets 35% and 9%.
- The IEA's October report implies 7.2 million barrels a day for August and not 7.6. The average share after 1 August stays at 7%.
- Windward also publishes total transits, and Lloyd's List Intelligence published weekly shares of dark tankers for July. Neither is used.
- The main test with every contract, whatever its volume, gives a gap of -0.003 and a change of 0.015 in a critic's run. Other block lengths and an extra term in the equation change nothing.
- With other seeds, the corrected p-value for the version without the faults in the data lies between 0.12 and 0.19. The published 0.12 is at the low end. It never passes.
- The factor model assumes normal errors, and the political index has a few very large jumps. A model that allows for them was not run.
- `yfinance` is installed and not used.

## Five objections, with answers

1. **The two groups are about different events, so the gap says nothing about settlement.** Correct for a causal claim, and the paper makes none. Only two contracts on the same event with different sources could isolate the source, and none existed.
2. **You looked where the effect can't be seen.** Partly true. A discount that cuts a low price by a fixed share hardly moves log-odds. The result rules out large differences in the 12-hour response and is silent on the level of the odds.
3. **The break date is for tankers, but the contracts count all ships.** True. The date marks when the count lost the tankers. That is one more reason to leave the question about August open.
4. **The comparison group changed.** Its response fell by two thirds and it consists of other contracts after the summer. The test for August has little power and rests on an assumption that can't be checked, so no conclusion is drawn from it.
5. **The null depends on the cap.** The cap was registered before the results, but without it the gap is 0.025 and a gap of 0.040 is not excluded. Most of that comes from one weekend in June. Both versions are reported.

## Left for a human

- Someone who does not share a model with the author should read the paper.
- The paper's text and figures have no licence. The repository's MIT licence covers the code.
