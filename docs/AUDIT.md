# Independent checks

Four separate Claude sessions checked the finished analysis on 26 December 2026. None had seen the build, and each got only what its task needed. They share a model with the session that built the study, so they do not replace a human referee. A second audit was made after publication: [report and what was done about it](SECOND_AUDIT.md), [prompt](SECOND_AUDIT_PROMPT.md).

**Outcome.** Two errors in the code were found and corrected: the dates of six currency series, and step counts of two variants that were shown nowhere. No conclusion about a hypothesis changed. The wording of several conclusions became weaker: the question whether the link loosened after 1 August is now called open.

The registered main test was not changed. Where the code does what the registration says, a flaw in the design is reported next to the result and not repaired in it.

## 1. Recalculation

New code from the raw files and `PREREGISTRATION.md` alone ([replication/core.py](replication/core.py), [replication/fc.py](replication/fc.py)).

| Estimate | Study | Recalculation |
|---|---|---|
| Steps, contract-steps | 264, 2,838 | 263, 2,834 at first reading; 264, 2,838 with the jump rule read as below |
| Average gap (H1) | 0.0030, p 0.79 | 0.0029, p 0.79 |
| Change after 1 August (H2) | 0.0279, raw p 0.117 | 0.0280, raw p 0.113 |
| Yardstick | -0.0641 | -0.0680 |
| Ridge, five days, sets A and B, R² (before the currency fix) | 0.0035, 0.0113, p 0.244, 76 days | -0.0067, 0.0008, p 0.150, 85 days |

| Finding | What it was | What was done |
|---|---|---|
| 263 steps and not 264 | "Flagged hours sum to more than 2%" can mean Brent's moves or its moves in excess of WTI's. The code uses the second | stated in `DECISIONS.md` |
| Yardstick differs in the third decimal | the recalculation used only the 264 steps of the main test. On all steps with a political contract it gives -0.0656, and the last step (25 November 12:00 to 26 November 00:00) and the point where the volatility average starts explain the rest | no change |
| Forecast cell differs | the study skips weekdays without a Brent price at 00:00 UTC (76 days against 85) and uses OVX and VIX in logarithms. With both, the recalculation gives 0.0039, 0.0115 and p 0.246. The remaining 0.0004 is dividends: the study uses adjusted share prices | all three stated in the paper's appendix and `DECISIONS.md` |
| "23 of 179 days" carried forward could not be reproduced | the count covers days with a Brent price up to 26 November. The model ends on 20 November, with 19 of 175 | explained in the paper. The recalculation's guess that other price limits had been used is wrong |
| Without winsorising, H1 is 0.025 (-0.010 to 0.060) and H2 -0.014 | confirmed with the study's code | in the paper's robustness section, the discussion, the dashboard and the README |
| 35 prices are stamped before the contract's listed start | confirmed. Without them H1 is 0.000 and H2 0.032 (p 0.084, or 0.17 after the correction for two tests) | in the paper's appendix |
| 38% of the PortWatch odds do not change over a step after 1 August, 14% before | confirmed | in the paper's appendix |

## 2. Leakage and timing

| Finding | Kind | What was done |
|---|---|---|
| Six currency series were one day old. Yahoo's bar dated D holds the price at 00:00 UTC of D | error in the code | fixed. H3: P 0.18 to 0.16 and 0.02 to 0.03. Forecasts: smallest raw p 0.068 to 0.038, smallest Holm p 1.00 to 0.92, 0 of 24 tests pass before and after, best five-day R² 10.2% to 11.7%. The audit named eight series. CNY and INR match 01:00 UTC, so moving them would look ahead by an hour, and they were left |
| Step counts before and after the break in two variants counted from 1 August | error in the code, not shown anywhere | fixed. No estimate changed |
| The jump rule misses four changes of delivery month (23 March, 25 August, 18 September, 18 November) | weakness of the registered rule | confirmed against Yahoo's daily series and one contract file. Reported next to the result |
| 66 of 5,411 usable odds prices were set three or more hours after their stamp, 27 of them on 29 July and 5 August | weakness of the registered definition | confirmed with 3-hour data. Reported next to the result |
| Without the missed changes and the late prices, H2 is 0.037 (-0.009 to 0.082), raw p 0.046 against the cut-off 0.038, calibrated p 0.062, or 0.12 after the correction for two tests. The registered test has 0.14 and 0.28. Other versions of the registered test put H2 at 0.000 (daily steps), 0.005 (price limits of 0.05 and 0.95), 0.002 (only the starting price must be usable) and -0.014 (no winsorising) | consequence of the two above | in the paper, the dashboard and the README. H3 (P 0.13 and 0.02) and the forecasts (0 of 24) keep their conclusions with corrected data |
| The series changes month 3 to 8 trading days before expiry, and it is a NYMEX contract that settles on ICE Brent | wrong statement in the paper, wrong assumption in the registration | text corrected. The registered steps around expiries stay dropped |
| The political index rests on one contract on 16 June and reaches 13.7 in log-odds. Five days make up 93% of the variance of its daily changes | weakness | three other versions of the index reported. P(political share larger) with that index first lies between 0.14 and 0.64. H3 fails in all |
| Time stamps of bars, volatility from past steps only, training windows, scaling, inner gap, five-day targets, test formulas, posterior and bootstrap | checked and found correct | none needed |

## 3. Claims and citations

About 230 sentences with numbers in the paper, 85 elsewhere and all 28 cited works were compared with the result files and the texts. Every generated number was right. These statements were wrong or unsupported and have been corrected (12 and 13 only in part at first, and completed after the second audit):

1. The appendix on the checks was a placeholder, and `docs/AUDIT.md` was missing.
2. "Actual traffic went the other way" after 1 August. The estimates do not show a steady rise.
3. The caption of the odds figure said that the PortWatch line hardly moves from August. It falls from about 30% to about 5%.
4. The dashboard said that it fell to about 10%.
5. "Adding odds improved 0 of 24 forecast comparisons." Accuracy rose slightly in 8 of 24. No test passed.
6. The sentence on detectable forecast gains said the reverse of what was meant and did not name the test.
7. "7% of the tankers in the strait" by August. It is 7% of what published estimates imply, on average from August to November.
8. The IEA's Oil Market Report is not under CC BY 4.0.
9. Local projections do not have wider intervals for both indices.
10. "Nearly all" of the five-day forecast power comes from the volatility indices. It is most of it.
11. "WTI has no jumps between delivery months." It has fewer.
12. The dates with larger placebo estimates were listed incompletely.
13. 800,000 contracts in a cited study. Its result rests on about 529,000.
14. The clause on alternative sources is in 13 of the 15 PortWatch contracts, not all.
15. The main sample ends on 20 November. The registered window ends on 25 November.
16. A reason in `DECISIONS.md` contradicted its own numbers.
17. The jumps on 22 July were given as 11% and 10%. Both are about 11%.
18. The time at the top of `GATE.md` was later than the file's own commit.

Of the borderline wordings, "to the same degree", "stays small everywhere" and "both respond less" were weakened, and what was known before the registration is now listed in full.

## 4. Hostile referee

The report recommended rejection.

| Objection | Answer |
|---|---|
| A failing count would lower the level of the odds and hardly change their response in log-odds. The test has power against a loss of about 60% of the response, not against that | agreed. For an event with a probability of 25% and a pay-out chance cut to a quarter, the gap would be 0.013, found 21% of the time. Now in the discussion |
| H2 could not detect even a complete loss of the response after 1 August | agreed. Power is 44%. H2 is now called open in the abstract, introduction, results, conclusion and dashboard |
| The threshold of 60 ships was out of reach even for a perfect count | agreed, now in the section on contracts |
| 1 August is not a clear break. No estimate covers July, and the corrected counts of Veetil and Vemmarath show none | agreed at the time. The second audit found that Table B.6 in the same paper has oil volumes for June and July, so the sentence that no estimate covers July is gone. The doubt about the date stays in the section on the count and on the dashboard |
| The political group consists of other contracts before and after the summer, so "something common to both groups" does not follow | agreed. The sentence is gone and the shares are reported. H2 was not estimated again within families, because only two of the five political families are there in both periods and that test was not registered |
| The factor model's political index jumps when contracts enter or leave | agreed, see part 2 |
| The jump rule may remove real news about the strait. One pass in eleven variants is not chance, because the variants overlap | agreed, both now stated |
| One question, few contracts | already in the limits. Contracts per step added |
| Detectable forecast gains are for one unadjusted test | agreed, now stated |
| The abstract does not mention the corrected gate check | not added for lack of room. It is in the design section, the discussion, Appendix A, the README and the dashboard |
