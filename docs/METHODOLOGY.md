# Indicator methodology

## Real GDP growth

Compute every quarterly year-over-year change as 100 × (current real GDP / real GDP four quarters earlier − 1) using MoSPI's constant-price levels on the same base. Label quarters by India's April–March financial year. For example, April–June 2023 is Q1 FY2023-24.

At ingestion, check the coverage of the official 2022-23-base quarterly back series. Use it across the full available history if it covers the earlier quarters. Otherwise use computed 2011-12-base growth through Q4 FY2022-23 and computed 2022-23-base growth from Q1 FY2023-24. Mark the series break at Q1 FY2023-24. Every growth rate must compare quarters on the same base. [MoSPI quarterly release](https://www.mospi.gov.in/uploads/release_calendar/1796035887893_Press_Note_on_GDP_Estimates_for_Q2_2026-27.pdf)

## Core (computed, RBI definition)

Start with the all-India Combined CPI. For an all-items index A, excluded component indices I and published base weights w that sum to 100 across the basket, compute the retained-basket index for each month as follows.

```text
core index = (100 × A − sum(w × I for excluded components))
             / (100 − sum(excluded weights))
core YoY (%) = 100 × (core index this month / core index 12 months earlier − 1)
```

Each exclusion must use a disjoint component, the same basket, geography, sector and month as the all-items index, and its own published weight. Compute both terms of each YoY change within the same basket.

| Months shown | Basket | Remove |
| --- | --- | --- |
| Through December 2025 | 2012=100 | Food and beverages, fuel and light, petrol for vehicles, diesel for vehicles |
| From January 2026 | 2024=100 | Food and beverages, electricity/gas/other fuels, fuels and lubricants for personal transport equipment |

Core starts Jan 2015: MoSPI's vehicle-fuel indices for the 2012 basket begin Jan 2014, so the first YoY under the RBI definition is Jan 2015. Display both lines on the same monthly axis. Missing prices leave a gap in that month's core rate and, if the denominator is missing, the rate twelve months later. The dashed January 2026 marker identifies the new basket. No core index level crosses the break.

The 2012 retained basket removes groups with weights 45.863% and 6.843% and items with weights 2.18697% and 0.14800%. The 2024 calculation removes division 01, group 04.5 and class 07.2.2. The transport-fuel weight is the sum of the three constituent items' contributions across all states and both sectors in Annexure 5.3d, column N. That column sums to 100% over the entire basket. The other two totals agree with the Combined columns in Annexures 5.3a and 5.3b. Each weight and its source are in [the reference table](../data/reference/cpi_weights.csv). [RBI definition](https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=23800)

Headline YoY starts in January 2012. Use the published current-series inflation rate where available, then the same-base published back-series rate. Where the publisher omits the rate, compare the published general index with its same-calendar-month value twelve months earlier. New-basket headline rates start in January 2026. Source levels and published rates are recoverable from the compressed MoSPI response snapshot in `data/raw/`.

## Monetary policy

The RBI Handbook lists changes to multiple policy instruments. Take the repo column on its effective date and skip dashes, which denote changes to other instruments. Supplement the handbook with dated decisions from the current MPC archive and preserve earlier resolutions when the fiscal-year page rolls over. A decision to hold the rate is an observation. A rate remains in effect until the next decision. [RBI Handbook, Table 40](https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=23865) · [RBI policy archive](https://www.rbi.org.in/scripts/annualpolicy.aspx)

Use the repo rate in force at calendar month-end. Subtract the same month's headline CPI YoY to obtain the real policy rate in percentage points. Leave the real rate missing when inflation is unavailable.

## India and US ten-year yields

Use the RBI Handbook's month-end SGL yield for the 10-year residual-maturity row. April is the first column in each Indian fiscal year. Newer Handbook editions supersede overlapping cells. Preserve RBI's reported month-end value on holidays. For the US leg, take the last available nominal Treasury daily par yield in that calendar month and retain its trading date. Join on calendar month-end, omit incomplete months, and leave gaps when either country has no observation. Spread in percentage points equals India minus US. Divide each percentage yield by 100 before computing the gross yield ratio. [RBI Handbook](https://www.rbi.org.in/scripts/PublicationsView.aspx?id=24003) · [US Treasury](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve)

## Merchandise trade

DGCI&S publishes current and previous fiscal-year cumulative exports and imports through each report month, in USD millions. Use the Total row of the commodity-group summary for all merchandise. Subtract the previous calendar month's cumulative total within each fiscal year. The April total is already a one-month flow. Apply the same rule to exports and imports, divide by 1,000 for USD billions, then subtract imports from exports. A trailing average uses twelve consecutive monthly observations, including the observation month. Preliminary totals can change when DGCI&S updates the reports. [Commerce exports](https://tradestat.commerce.gov.in/ftpa/export_commodity_group_new) · [Commerce imports](https://tradestat.commerce.gov.in/ftpa/import_commodity_group_new)

## Indian basket crude

The historical input is PPAC’s unmodified **Crude Oil FOB Price (Indian Basket)** workbook, downloaded December 8, 2026, SHA-256 `116f875046314fe2f7b4a83fa3b9731bc09613463c9e8c35915fb415e2a1aa8d`. Each fiscal-year row has April through March in columns B through M. Map months by position and retain column O’s sour-to-sweet ratio in metadata. Store source precision and display USD per barrel to two decimal places. The published fiscal-year average and template date headers are excluded. [PPAC price reports](https://ppac.gov.in/prices/international-prices-of-crude-oil)

The public FY2026–27 report follows the historical workbook directly. Use complete calendar months and retain the report URL. In March 2026, the mix changed from 78.71% sour and 21.29% sweet to 38.98% sour and 61.02% sweet. The chart marks that month and starts in January 2012. Stored history begins in April 2000.

## Monthly exchange rate

Monthly average of the official reference rate as published by RBI: FEDAI indicative rates to Apr 2012, RBI reference rate May 2012–9 Jul 2018, FBIL reference rate from 10 Jul 2018. Same concept throughout; no adjustment applied.

Use ₹ per US dollar for the quotation. Multiply the monthly USD/barrel oil price by the same month's monthly-average exchange rate to obtain ₹ per barrel. The INR chart ends at the last common month. For the RER, invert the FX quotation before multiplying by India's CPI relative to US CPI. [RBI Handbook, Table 205](https://www.rbi.org.in/scripts/PublicationsView.aspx?id=24030)

## Government debt and fiscal balance

India's WEO year denotes the fiscal year beginning in April of that calendar year. Compare the WEO SDMX observations with the matching IMF workbook and read each series' latest actual fiscal year from its own metadata. The October 2026 vintage gives FY2024–25 for both series. Later values include staff estimates and projections. State government outturns can arrive later than central government data. A changed API vintage that fails to reconcile with the available workbook fails validation. [IMF WEO](https://data.imf.org/en/datasets/IMF.RES:WEO)

## Bilateral real exchange rate

For the India CPI level, multiply earlier 2012-base Combined general indices by MoSPI's published 0.5267 linking factor. Use observed 2024-base levels from January 2025, the first overlap month. This operation links the headline price level used in the RER only. Core YoY uses the separate basket rule above. For the US use BLS all-items unadjusted CPI-U, US city average (1982–84=100). Intersect these monthly dates with RBI monthly-average FX. Compute (1 / ₹ per US dollar) × India CPI / US CPI, then multiply by 100 and divide by the mean over the full matched dashboard sample beginning January 2012. Chart filters preserve that normalization. [MoSPI linking FAQ, question 38](https://mospi.gov.in/uploads/documents/documents/1770891066052-Annexure_V.pdf#page=5) · [BLS series](https://data.bls.gov/timeseries/CUUR0000SA0)

## Validation

Missing fields, malformed dates, duplicate or unordered observations, invalid numbers, inconsistent units and breached numeric bounds fail validation. The release check also reconciles metadata row counts and date ranges and verifies the hashes of every source file used by the derived series. Run it after rebuilding dependent series.

Potentially valid economic events are flagged for review. A jump is a consecutive-period change whose distance from the historical median change exceeds both the series-specific floor in `pipeline/validate.py` and six scaled median absolute deviations. Report calendar gaps separately. Do not bridge them for jump detection. Freshness is measured from period-end, with review thresholds of 65 days for monthly series and 135 days for quarterly series. Use 120 days since the latest event for repo decisions and 225 days since the WEO publication for fiscal forecasts. These thresholds are dashboard operating choices. An unavailable source marks its retained series and dependent calculations as “Retry pending”. “Stale” applies only when the observation exceeds its freshness threshold. The header count includes series successfully checked and within that threshold. Its timestamp is the last publication with a success or partial result. Flag dates and ages are stored per series in `data/metadata.json`.

## RBI source handoff after June 2026

Retain the Handbook through its last published month. From July 2026, use the simple mean of RBI's published daily USD reference rates over each completed calendar month. Use observation days only. The price quotation remains ₹ per US dollar. For yields, use the 10 Years column of DBIE’s **Month-end Yield of SGL Transactions in Government Dated Securities for Various Maturities**. The public report displays the calendar month and term to maturity. The refresh reads that table through the published browser interface using Playwright and Chromium. [Reference-rate archive](https://www.rbi.org.in/Scripts/ReferenceRateArchive.aspx) · [RBI DBIE catalogue](https://data.rbi.org.in/DBIE/#/dbie/home)

Before appending observations, require all six January–June 2026 comparisons and a maximum absolute difference of 0.00005 in the series' native units. That is half the Handbook's last displayed decimal place, or 0.005 basis points for yields. Each release archives the input tables and the individual comparisons. FX and US CPI are joined only in months for which both countries' CPI levels and the exchange rate exist. October 2025 is missing from the US all-items index following the federal shutdown. [BLS publication notice](https://www.bls.gov/cpi/additional-resources/2025-federal-government-shutdown-impact-cpi-faq.htm)

## Chart comparisons and display precision

The GDP reference line is the unweighted arithmetic mean of the observed quarterly YoY rates from FY2012-13 onward, excluding every quarter of FY2020-21 and FY2021-22. Those observations remain in the bars. The 5Y, 10Y and Max controls change the visible dates while preserving this reference and the full-sample RER normalization.

GDP growth uses one decimal place, headline CPI and the RBI policy decision rate use two, PPAC USD per barrel uses two, and the WEO fiscal values use one decimal in tiles, headlines and readings. Derived trade averages and yield spreads use two decimals, and the RER tile leads with the one-decimal percentage deviation from its sample mean. Downloads retain the committed numeric precision and source information. Each card downloads its full series history, including the projection status for WEO.

The masthead presents the release timestamp in Asia/Kolkata and America/Chicago, including US daylight-saving transitions. For the manually published release, the timestamp comes from successful dataset publication and the status pill summarizes the committed validation records. The individual cards distinguish decision dates, completed months, fiscal quarters and fiscal years.

## Rule-based readings

Every chart card displays a fixed-template reading. Its expander identifies the rule. The stored reading includes the comparison date, rule and output in [readings.json](../data/processed/readings.json). Build it from the processed observations with `python -m dashboard.readings --write`. Run `python -m dashboard.readings` to check reproducibility.

Inflation treats 2% and 6% as within the band. Trade compares average monthly balances across two adjacent, complete twelve-month windows. Debt compares actual general government debt with the actual exactly five fiscal years earlier. Oil compares the price in the same currency one calendar month earlier. Unavailable calendar comparators produce an explicit missing-comparison reading. History filters preserve the latest reading and its comparison period.
