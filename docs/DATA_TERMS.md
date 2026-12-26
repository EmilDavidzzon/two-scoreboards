# Terms of the data sources

Read on 26 December 2026. This is a plain reading by a non-lawyer.

| Source | What the terms say | What is committed here |
|---|---|---|
| Polymarket, [terms](https://polymarket.com/tos) and public API | The terms forbid scraping tools on the site and its interfaces, and forbid capital market firms and market data distributors to use or receive the data. The API used here is documented by Polymarket for public use and needs no key | 12-hour prices of the contracts in the study, their questions and settlement summaries, for non-commercial research. Not offered as a data feed |
| Yahoo Finance, [terms](https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html) | No automated collection without permission, no reproduction or derived works without written permission | No prices and no returns, raw or derived. Only regression output, test statistics and counts. The fetch scripts and SHA-256 hashes of the files are here. The bars were fetched with a script for this one-off, non-commercial study, which the terms on automated collection do not allow without permission |
| IMF PortWatch, [IMF terms](https://www.imf.org/en/About/copyright-and-terms) | IMF data may be used, adapted and published with the source named; changes must be stated | Daily counts of tankers and of all ships for the Strait of Hormuz, and averages of them. Source: International Monetary Fund, PortWatch, Daily Chokepoints Data |
| IEA, [terms](https://www.iea.org/terms) | Commentaries and most open pages are under CC BY 4.0. The Oil Market Report is not | Single published figures with a link. One of them (September) comes from a public page of the Oil Market Report and is quoted with its source under the terms for other material |
| EIA, [reuse](https://www.eia.gov/about/copyrights_reuse.php) | Public domain, with a dated acknowledgement | Dated Brent spot price (Source: U.S. Energy Information Administration, December 2026), through the openly licensed [datasets/oil-prices](https://github.com/datasets/oil-prices) |
| Kpler, [terms](https://www.kpler.com/company/terms-of-use) | No publication of data derived from the service | Single figures quoted from public media briefings and one public article, with links. No data from the service |
| Windward, [terms](https://windward.ai/terms/) | No reproduction without written consent | One figure quoted from a public article, with a link |
| julesvntr/comtrack | MIT licence | Used to find sources. Each figure was read in its own source |
| arXiv 2607.09951 | Open paper | Figures from Table B.6, with the page |

PortWatch's own FAQ page did not show any text to the script, so terms specific to PortWatch may exist that were not read. The FRED terms were read but no FRED data are used.
