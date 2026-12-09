# Source verification

## PDF parser feasibility

MoSPI's November 30, 2026 quarterly GDP release reports year-over-year changes at constant prices. The published column below was transcribed from a rendering of Statement 2, printed page 10 (PDF page 11). The extracted column comes from the GDP row in the same table using pdfplumber 0.11.9.

| Fiscal quarter | Extracted GDP growth | Published GDP growth | Match |
| --- | ---: | ---: | --- |
| Q1 FY2025-26 | 6.9% | 6.9% | Yes |
| Q2 FY2025-26 | 8.1% | 8.1% | Yes |
| Q1 FY2026-27 | 7.8% | 7.8% | Yes |
| Q2 FY2026-27 | 7.9% | 7.9% | Yes |

Checked December 8, 2026. [MoSPI release, Statement 2](https://www.mospi.gov.in/uploads/release_calendar/1796035887893_Press_Note_on_GDP_Estimates_for_Q2_2026-27.pdf#page=11)

The original release is stored in `tests/fixtures/mospi_gdp_q2_fy2026_27.pdf` (SHA-256 `38d4f22a494648a076ece7a494f6eb0b647a0ac1b86ccaf007c0256eb7ac2e89`). Run `python -m pytest -q tests/test_mospi_pdf.py` to reproduce the comparison. This checks extraction for that release layout. The latest and historical dashboard observations are checked in the source-comparison table below.

## All-India Combined core inflation

Comparison of all ten 2024-basket YoY observations in the December 8, 2026 snapshot. Figures are percent YoY, with differences in percentage points. The RBI comparison uses the latest listed bulletin vintage for each month or the January figure at the precision stated in the monetary policy report. The calculation uses MoSPI's published, rounded component indices. The old-basket series and historical RBI publications use different transport-fuel exclusions in some vintages and require separate comparison.

| Month | Dashboard | RBI | Dashboard minus RBI | Source |
| --- | ---: | ---: | ---: | --- |
| 2026-01 | 3.6550 | 3.7 | -0.0450 | [RBI](https://www.rbi.org.in/Scripts/PublicationsView.aspx?Id=23800) |
| 2026-02 | 3.6932 | 3.7 | -0.0068 | [RBI](https://www.rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=24132) |
| 2026-03 | 3.6692 | 3.66 | +0.0092 | [RBI](https://www.rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=24199) |
| 2026-04 | 3.7114 | 3.7 | +0.0114 | [RBI](https://www.rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=24264) |
| 2026-05 | 3.9095 | 3.89 | +0.0195 | [RBI](https://www.rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=24328) |
| 2026-06 | 3.8987 | 3.9 | -0.0013 | [RBI](https://www.rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=24400) |
| 2026-07 | 3.8669 | 3.87 | -0.0031 | [RBI](https://www.rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=24471) |
| 2026-08 | 4.1492 | 4.16 | -0.0108 | [RBI](https://www.rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=24542) |
| 2026-09 | 4.3312 | 4.33 | +0.0012 | [RBI](https://www.rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=24613) |
| 2026-10 | 4.5086 | 4.51 | -0.0014 | [RBI](https://www.rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=24613) |

## Month-end government yields

| Series | Date | Extracted | Publisher | Match | Checked UTC |
| --- | --- | ---: | ---: | --- | --- |
| India 10-year | 2012-01-31 | 8.2878% | [8.2878%](https://www.rbi.org.in/scripts/PublicationsView.aspx?id=15977) | Yes | 2026-12-08 |
| India 10-year | 2026-06-30 | 6.7362% | [6.7362%](https://www.rbi.org.in/scripts/PublicationsView.aspx?id=24003) | Yes | 2026-12-08 |

For June 30, 2026, the nominal US 10-year column reads 4.44%. The corresponding spread equals 2.2962 percentage points. This is a source-side control for the Treasury adapter. [US Treasury, June 2026](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?field_tdr_date_value=202606&type=daily_treasury_yield_curve)

## Merchandise trade

The January 2012 reconstruction gives exports of USD 25.37905 billion and imports of USD 42.95247 billion. The RBI Handbook reproduces the Commerce figures rounded to USD millions with one decimal place, 25,379.1 and 42,952.5. The adapter uses the Commerce tables. [Commerce export totals](https://tradestat.commerce.gov.in/ftpa/export_commodity_group_new) · [Commerce import totals](https://tradestat.commerce.gov.in/ftpa/import_commodity_group_new) · [RBI Handbook cross-check](https://rbi.org.in/scripts/PublicationsView.aspx?id=15990)

For October 2026 the Commerce database yields USD 49.41875 billion of exports and USD 89.29247 billion of imports. The November 13 preliminary press release reported 49.47 and 89.35 respectively. The adapter retains the database vintage, updated November 30. [Commerce provisional release](https://www.pib.gov.in/PressReleaseIframePage.aspx?PRID=2335914&lang=2&reg=48)

## Indian basket crude

| Observation | Historical workbook or public table | Independent check | Result |
| --- | ---: | --- | --- |
| January 2012 | USD 110.47/bbl at display precision | [Petroleum Ministry answer to Parliament, p. 69](https://eparlib.sansad.in/bitstream/123456789/2975289/1/lsd_eng_15_10_15-03-2012.pdf#page=69), USD 110.47/bbl | Match |
| March–April 2026 | USD 113.49/bbl in March, USD 114.48/bbl in April | Historical workbook ends in March, public table starts in April | Consecutive months |
| November 2026 | USD 93.28/bbl | [PPAC fiscal-year price table](https://ppac.gov.in/prices/international-prices-of-crude-oil), USD 93.28/bbl | Match |

Checked December 8, 2026. December’s in-progress average is excluded.

## Monthly average exchange rate

All values and differences are ₹ per US dollar. The Federal Reserve monthly release uses New York noon rates. It supplies a timing cross-check. The RBI monthly-average USD column supplies the dashboard. Checked December 8, 2026.

| Month | Dashboard | RBI | Federal Reserve | RBI minus Fed |
| --- | ---: | ---: | ---: | ---: |
| January 2012 | 51.3392 | [51.3392](https://www.rbi.org.in/scripts/PublicationsView.aspx?id=17341) | [51.0015](https://www.federalreserve.gov/releases/g5/20120201/) | +0.3377 |
| June 2018 | 67.7931 | [67.7931](https://www.rbi.org.in/scripts/PublicationsView.aspx?id=19933) | [67.7900](https://www.federalreserve.gov/releases/g5/20180702/) | +0.0031 |
| August 2018 | 69.5465 | [69.5465](https://www.rbi.org.in/scripts/PublicationsView.aspx?id=19933) | [69.6317](https://www.federalreserve.gov/releases/g5/20180904/) | −0.0852 |

The Treasury adapter read 4.44% from the June 30 nominal ten-year XML field. Its retained trading date is June 30, 2026. The joined dashboard spread is 2.2962 percentage points. All three figures match the month-end controls above.

## Computed quarterly GDP growth

The November 28, 2025 release is the last quarterly release on the 2011–12 base. For the four FY2022–23 quarters, the adapter computes 13.4908%, 5.9582%, 4.8441% and 6.8969%. Each agrees with the published 13.5%, 6.0%, 4.8% and 6.9% at one decimal. [MoSPI, Figure 1](https://www.mospi.gov.in/uploads/latestreleasesfiles/1764326755064-GDP%20Press%20Note%20on%20Q2%202025-26N.pdf#page=3)

The November 30, 2026 release uses the 2022–23 base. Computed Q1 and Q2 growth is 6.8592% and 8.1167% for FY2025–26 and 7.8175% and 7.9208% for FY2026–27. These match the four published cells verified above at one decimal. The full dashboard series uses levels from the API vintage retrieved on December 8, 2026. [MoSPI, Statement 2](https://www.mospi.gov.in/uploads/release_calendar/1796035887893_Press_Note_on_GDP_Estimates_for_Q2_2026-27.pdf#page=11)

## Phase 4 release audit

December 8, 2026. All 70 local tests passed on Python 3.12, including one release audit for each of the 24 series below. The finite-value, schema, ordering, range and dependent-input checks passed. The review flags identify individual changes and stale series. See `data/metadata.json` for each flagged date.

| Series | Source used | Access method | First observation | Latest observation | Rows | Series audit | Review flags |
| --- | --- | --- | --- | --- | ---: | --- | --- |
| cpi_core_yoy | MoSPI | JSON API + published weights | 2015-01-01 | 2026-10-01 | 136 | Pass | 6 missing month(s) |
| cpi_headline_yoy | MoSPI | JSON API | 2012-01-01 | 2026-10-01 | 178 | Pass | None |
| fiscal_balance | IMF WEO | SDMX CSV + XLSX metadata | 1988-04-01 | 2031-04-01 | 44 | Pass | 1 jump(s) |
| gdp_yoy | MoSPI | JSON API | 2012-04-01 | 2026-07-01 | 58 | Pass | 5 jump(s) |
| govt_debt | IMF WEO | SDMX CSV + XLSX metadata | 1991-04-01 | 2031-04-01 | 41 | Pass | 1 jump(s) |
| india_10y | RBI Handbook | HTML | 2012-01-31 | 2026-06-30 | 174 | Pass | Stale |
| india_cpi_linked | MoSPI | JSON API + linking factor | 2012-01-01 | 2026-10-01 | 178 | Pass | None |
| indian_basket_usd | PPAC | XLSX + public JSON | 2000-04-01 | 2026-11-01 | 320 | Pass | 3 jump(s) |
| inr_per_usd | RBI Handbook | HTML | 2012-01-01 | 2026-06-01 | 174 | Pass | Stale |
| oil_inr | PPAC + RBI | XLSX/JSON × HTML | 2012-01-01 | 2026-06-01 | 174 | Pass | Stale, 2 jump(s) |
| rbi_repo | RBI Handbook + MPC | HTML | 2008-06-12 | 2026-12-04 | 61 | Pass | None |
| real_policy | RBI + MoSPI | HTML + JSON API | 2012-01-31 | 2026-10-31 | 178 | Pass | None |
| repo_month_end | RBI Handbook + MPC | HTML → month-end | 2012-01-31 | 2026-11-30 | 179 | Pass | None |
| rer | RBI + MoSPI + BLS | HTML + JSON APIs | 2012-01-01 | 2026-06-01 | 173 | Pass | Stale, 1 missing month(s) |
| trade_balance | Commerce / DGCI&S | HTML fiscal-year totals | 2010-02-01 | 2026-10-01 | 201 | Pass | None |
| trade_balance_12m | Commerce / DGCI&S | HTML fiscal-year totals | 2011-01-01 | 2026-10-01 | 190 | Pass | None |
| trade_export | Commerce / DGCI&S | HTML fiscal-year totals | 2010-02-01 | 2026-10-01 | 201 | Pass | None |
| trade_export_12m | Commerce / DGCI&S | HTML fiscal-year totals | 2011-01-01 | 2026-10-01 | 190 | Pass | None |
| trade_import | Commerce / DGCI&S | HTML fiscal-year totals | 2010-02-01 | 2026-10-01 | 201 | Pass | None |
| trade_import_12m | Commerce / DGCI&S | HTML fiscal-year totals | 2011-01-01 | 2026-10-01 | 190 | Pass | None |
| us_10y | US Treasury | XML API → month-end | 2012-01-31 | 2026-11-30 | 179 | Pass | None |
| us_cpi_u | BLS | JSON API | 2012-01-01 | 2026-10-01 | 177 | Pass | 1 missing month(s) |
| yield_ratio | RBI + US Treasury | HTML + XML API | 2012-01-31 | 2026-06-30 | 174 | Pass | Stale |
| yield_spread | RBI + US Treasury | HTML + XML API | 2012-01-31 | 2026-06-30 | 174 | Pass | Stale |

Fiscal coverage ends at the last projection in FY2031–32. The latest actual is FY2024–25 for both series. Dates identify the fiscal year or quarter by its first day and month-end financial series by calendar month-end. The RER and US CPI omit October 2025. Core CPI omits March–May 2020 and the three corresponding YoY comparisons in 2021. In the original Phase 4 snapshot, the Handbook tables ended in June 2026. The subsequent RBI source handoff below extends both series.

## Core inflation comparison, January–October 2026

Across the ten published RBI comparisons above, the **mean absolute gap is 0.010965 percentage points**. The **maximum is 0.045040 percentage points** in January (computed 3.654960%, RBI 3.7%). Both statistics use the unrounded computed values and RBI's published precision. Rounded inputs affect how precisely either series can be compared.

## Review of the twelve movements flagged in the Phase 4 snapshot

Changes in GDP growth are changes in the YoY growth rate between adjacent quarters. Fiscal changes are percentage points of GDP. The source observations are retained for every flag.

| Series and period | Previous → current | Event or arithmetic behind the movement |
| --- | ---: | --- |
| GDP, Q1 FY2020–21 | +2.94% → −23.13% | The national lockdown curtailed production and in-person activity. [IMF Article IV](https://www.imf.org/-/media/files/publications/cr/2021/english/1indea2021001.pdf#page=11) |
| GDP, Q2 FY2020–21 | −23.13% → −5.84% | Activity resumed as mobility recovered. Output remained below its year-earlier level. [IMF Article IV](https://www.imf.org/-/media/files/publications/cr/2021/english/1indea2021001.pdf#page=11) |
| GDP, Q1 FY2021–22 | +3.29% → +22.63% | The YoY denominator was the national-lockdown quarter. [MoSPI quarterly data](https://api.mospi.gov.in/nas) |
| GDP, Q2 FY2021–22 | +22.63% → +9.87% | The comparison moved to a quarter when the economy had already partly reopened. [MoSPI quarterly data](https://api.mospi.gov.in/nas) |
| GDP, Q1 FY2022–23 | +4.45% → +13.49% | Recovery was measured against the second COVID wave. RBI identified a favourable base effect. [RBI Bulletin](https://www.rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=21269) |
| Fiscal balance, FY2020–21 | −7.85% → −13.15% of GDP | Revenue fell and pandemic support increased borrowing. [IMF Article IV](https://www.imf.org/-/media/files/publications/cr/2021/english/1indea2021001.pdf#page=17) |
| Government debt, FY2020–21 | 76.54% → 90.39% of GDP | The larger deficit raised borrowing while the contraction reduced the GDP denominator. [IMF Article IV](https://www.imf.org/-/media/files/publications/cr/2021/english/1indea2021001.pdf#page=54) |
| Oil, October 2008 | $96.81 → $69.12/bbl | The global financial crisis weakened oil demand. This flag is in the stored history before the chart's January 2012 start. [Congressional Research Service](https://www.everycrsreport.com/reports/R40187.html) |
| Oil, March 2026 | $69.01 → $113.49/bbl | Gulf supply disruptions coincided with the sour-to-sweet composition change. The series alone cannot identify the contribution of each. [RBI Monetary Policy Report](https://www.rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=24513) · [PPAC](https://ppac.gov.in/prices/international-prices-of-crude-oil) |
| Oil, November 2026 | $119.91 → $93.28/bbl | Recovering Gulf exports eased physical supply tightness after the October price spike. [IEA November oil market report](https://www.iea.org/reports/oil-market-report-november-2026) |
| Oil in rupees, March 2026 | ₹6,260.92 → ₹10,527.42/bbl | The dollar oil shock and basket change reached the rupee series. A weaker monthly-average rupee amplified the rise. [PPAC](https://ppac.gov.in/prices/international-prices-of-crude-oil) · [RBI](https://www.rbi.org.in/Scripts/ReferenceRateArchive.aspx) |
| Oil in rupees, June 2026 | ₹10,155.32 → ₹7,903.36/bbl | Physical oil prices fell as the June ceasefire raised expectations of restored Hormuz flows. The rupee strengthened slightly against the dollar. [IEA July oil market report](https://www.iea.org/files/b63ffd2e-418a-44be-8bfd-936c2e0cc48c/-10JULY2026_OilMarketReport.pdf#page=56) |

## RBI source overlap and switch

| 2026 month | Handbook ₹/USD | RBI daily mean ₹/USD | Handbook India 10Y, % | DBIE India 10Y, % |
| --- | ---: | ---: | ---: | ---: |
| January | 90.7991 | 90.799085 | 6.7797 | 6.7797 |
| February | 90.7308 | 90.730847 | 6.7119 | 6.7119 |
| March | 92.7608 | 92.760800 | 7.0782 | 7.0782 |
| April | 93.5502 | 93.550242 | 7.0796 | 7.0796 |
| May | 95.5975 | 95.597500 | 7.0267 | 7.0267 |
| June | 94.9695 | 94.969548 | 6.7362 | 6.7362 |

The FX maximum absolute difference was ₹0.00004762 per dollar in June. The maximum yield difference was 0.0000 percentage points. Both passed the 0.00005 native-unit tolerance. The November DBIE table reports 7.3398%. Publication rows in the table determine coverage, including when the search catalogue lags the underlying report. [RBI FX Handbook](https://www.rbi.org.in/scripts/PublicationsView.aspx?id=24030) · [RBI daily FX](https://www.rbi.org.in/Scripts/ReferenceRateArchive.aspx) · [RBI SGL Handbook](https://www.rbi.org.in/scripts/PublicationsView.aspx?id=24003) · [RBI DBIE](https://data.rbi.org.in/DBIE/#/dbie/home)

After the source switch, the spread and gross yield ratio end in November 2026 at 2.4098 percentage points and 1.022966. INR oil ends in November at ₹8,735.70/barrel. RER ends in October at 83.3104, the latest month with both CPI levels. All 24 series passed the December 8 freshness check. Extending FX introduced one additional jump in INR oil in November (₹11,452.16 to ₹8,735.70), reflecting the already flagged dollar-price decline and a firmer rupee. This brings the current total to 13.

<!-- verified publisher snapshot -->
## Latest and historical source checks

Checks use the archived responses for this release. For calculated series, the source-value column reconstructs the formula from publisher observations. Fiscal comparisons use the WEO workbook’s three-decimal cells, with a tolerance of 0.00051 percentage points. Other comparisons allow 0.00000001 in native units. Fiscal series also include the latest actual.

| Series | Date | Dashboard value | Source value | Source URL | Match | Checked UTC |
|---|---|---:|---:|---|---|---|
| cpi_core_yoy | 2015-01-01 | 5.19727983 | 5.19727983 | [Publisher](<https://api.mospi.gov.in/api/cpi/getCPIData?base_year=2012&level=Group&state_code=99&sector_code=3&series=Current&subgroup_code=0.99%2C1.99%2C5.99&limit=100&page=4>) | Yes | 2026-12-09T15:25:38+00:00 |
| cpi_core_yoy | 2026-10-01 | 4.50864878 | 4.50864878 | [Publisher](<https://api.mospi.gov.in/api/cpi/getCPIData?base_year=2024&series=Current&state_code=1&sector_code=3&division_code=0&limit=100&page=1>) | Yes | 2026-12-09T15:25:38+00:00 |
| cpi_headline_yoy | 2012-01-01 | 6.26000000 | 6.26000000 | [Publisher](<https://api.mospi.gov.in/api/cpi/getCPIData?base_year=2012&level=Group&state_code=99&sector_code=3&series=Back&subgroup_code=0.99&limit=100&page=1>) | Yes | 2026-12-09T15:25:38+00:00 |
| cpi_headline_yoy | 2026-10-01 | 6.09000000 | 6.09000000 | [Publisher](<https://api.mospi.gov.in/api/cpi/getCPIData?base_year=2024&series=Current&state_code=1&sector_code=3&division_code=0&limit=100&page=1>) | Yes | 2026-12-09T15:25:38+00:00 |
| india_cpi_linked | 2012-01-01 | 50.08917000 | 50.08917000 | [Publisher](<https://esankhyiki.mospi.gov.in/macroindicators?product=cpi&tab=api>) | Yes | 2026-12-09T15:25:38+00:00 |
| india_cpi_linked | 2026-10-01 | 110.05000000 | 110.05000000 | [Publisher](<https://esankhyiki.mospi.gov.in/macroindicators?product=cpi&tab=api>) | Yes | 2026-12-09T15:25:38+00:00 |
| oil_inr | 2012-01-01 | 5671.35336376 | 5671.35336376 | [Publisher](<https://ppac.gov.in/prices/international-prices-of-crude-oil>) · [RBI FX](<https://www.rbi.org.in/Scripts/ReferenceRateArchive.aspx>) | Yes | 2026-12-09T15:25:38+00:00 |
| oil_inr | 2026-11-01 | 8735.69949305 | 8735.69949305 | [Publisher](<https://ppac.gov.in/prices/international-prices-of-crude-oil>) · [RBI FX](<https://www.rbi.org.in/Scripts/ReferenceRateArchive.aspx>) | Yes | 2026-12-09T15:25:38+00:00 |
| real_policy | 2012-01-31 | 2.24000000 | 2.24000000 | [Publisher](<https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=64116>) · [India CPI](<https://esankhyiki.mospi.gov.in/macroindicators?product=cpi&tab=api>) | Yes | 2026-12-09T15:25:38+00:00 |
| real_policy | 2026-10-31 | -0.59000000 | -0.59000000 | [Publisher](<https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=64116>) · [India CPI](<https://esankhyiki.mospi.gov.in/macroindicators?product=cpi&tab=api>) | Yes | 2026-12-09T15:25:38+00:00 |
| repo_month_end | 2012-01-31 | 8.50000000 | 8.50000000 | [Publisher](<https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=64116>) | Yes | 2026-12-09T15:25:38+00:00 |
| repo_month_end | 2026-11-30 | 5.50000000 | 5.50000000 | [Publisher](<https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=64116>) | Yes | 2026-12-09T15:25:38+00:00 |
| rer | 2012-01-01 | 105.03630970 | 105.03630970 | [Publisher](<https://www.rbi.org.in/Scripts/ReferenceRateArchive.aspx>) · [India CPI](<https://esankhyiki.mospi.gov.in/macroindicators?product=cpi&tab=api>) · [US CPI](<https://api.bls.gov/publicAPI/v2/timeseries/data/CUUR0000SA0>) | Yes | 2026-12-09T15:25:38+00:00 |
| rer | 2026-10-01 | 83.31038465 | 83.31038465 | [Publisher](<https://www.rbi.org.in/Scripts/ReferenceRateArchive.aspx>) · [India CPI](<https://esankhyiki.mospi.gov.in/macroindicators?product=cpi&tab=api>) · [US CPI](<https://api.bls.gov/publicAPI/v2/timeseries/data/CUUR0000SA0>) | Yes | 2026-12-09T15:25:38+00:00 |
| yield_ratio | 2012-01-31 | 1.06341746 | 1.06341746 | [Publisher](<https://data.rbi.org.in/DBIE/#/dbie/home>) · [US Treasury](<https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value=2012>) | Yes | 2026-12-09T15:25:38+00:00 |
| yield_ratio | 2026-11-30 | 1.02296579 | 1.02296579 | [Publisher](<https://data.rbi.org.in/DBIE/#/dbie/home>) · [US Treasury](<https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value=2026>) | Yes | 2026-12-09T15:25:38+00:00 |
| yield_spread | 2012-01-31 | 6.45780000 | 6.45780000 | [Publisher](<https://data.rbi.org.in/DBIE/#/dbie/home>) · [US Treasury](<https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value=2012>) | Yes | 2026-12-09T15:25:38+00:00 |
| yield_spread | 2026-11-30 | 2.40980000 | 2.40980000 | [Publisher](<https://data.rbi.org.in/DBIE/#/dbie/home>) · [US Treasury](<https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value=2026>) | Yes | 2026-12-09T15:25:38+00:00 |
| inr_per_usd | 2012-01-01 | 51.33920000 | 51.33920000 | [Publisher](<https://www.rbi.org.in/scripts/PublicationsView.aspx?id=17341>) | Yes | 2026-12-09T15:25:38+00:00 |
| inr_per_usd | 2026-11-01 | 93.65029474 | 93.65029474 | [Publisher](<https://www.rbi.org.in/Scripts/ReferenceRateArchive.aspx>) | Yes | 2026-12-09T15:25:38+00:00 |
| gdp_yoy | 2012-04-01 | 4.86769935 | 4.86769935 | [Publisher](<https://api.mospi.gov.in/api/nas/getNASData?series=Current&frequency_code=2&indicator_code=5&base_year=2011-12&limit=100&page=1>) | Yes | 2026-12-09T15:25:38+00:00 |
| gdp_yoy | 2026-07-01 | 7.92078722 | 7.92078722 | [Publisher](<https://api.mospi.gov.in/api/nas/getNASData?series=Current&frequency_code=2&indicator_code=5&base_year=2022-23&limit=100&page=1>) | Yes | 2026-12-09T15:25:38+00:00 |
| india_10y | 2012-01-31 | 8.28780000 | 8.28780000 | [Publisher](<https://www.rbi.org.in/scripts/PublicationsView.aspx?id=15977>) | Yes | 2026-12-09T15:25:38+00:00 |
| india_10y | 2026-11-30 | 7.33980000 | 7.33980000 | [Publisher](<https://data.rbi.org.in/DBIE/#/dbie/home>) | Yes | 2026-12-09T15:25:38+00:00 |
| indian_basket_usd | 2012-01-01 | 110.46828474 | 110.46828474 | [Publisher](<https://ppac.gov.in/prices/international-prices-of-crude-oil>) | Yes | 2026-12-09T15:25:38+00:00 |
| indian_basket_usd | 2026-11-01 | 93.28000000 | 93.28000000 | [Publisher](<https://ppac.gov.in/download.php?file=reports/1796794999_Crude_PP_1_a_InternationalPrice(C)_09.12.2026.xlsx>) | Yes | 2026-12-09T15:25:38+00:00 |
| rbi_repo | 2012-04-17 | 8.00000000 | 8.00000000 | [Publisher](<https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=23865>) | Yes | 2026-12-09T15:25:38+00:00 |
| rbi_repo | 2026-12-04 | 6.00000000 | 6.00000000 | [Publisher](<https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=64116>) | Yes | 2026-12-09T15:25:38+00:00 |
| trade_balance | 2012-01-01 | -17.57342000 | -17.57342000 | [Publisher](<https://tradestat.commerce.gov.in/ftpa/export_commodity_group_new>) · [Imports](<https://tradestat.commerce.gov.in/ftpa/import_commodity_group_new>) | Yes | 2026-12-09T15:25:38+00:00 |
| trade_balance | 2026-10-01 | -39.87372000 | -39.87372000 | [Publisher](<https://tradestat.commerce.gov.in/ftpa/export_commodity_group_new>) · [Imports](<https://tradestat.commerce.gov.in/ftpa/import_commodity_group_new>) | Yes | 2026-12-09T15:25:38+00:00 |
| trade_balance_12m | 2012-01-01 | -14.03904500 | -14.03904500 | [Publisher](<https://tradestat.commerce.gov.in/ftpa/export_commodity_group_new>) · [Imports](<https://tradestat.commerce.gov.in/ftpa/import_commodity_group_new>) | Yes | 2026-12-09T15:25:38+00:00 |
| trade_balance_12m | 2026-10-01 | -29.42883000 | -29.42883000 | [Publisher](<https://tradestat.commerce.gov.in/ftpa/export_commodity_group_new>) · [Imports](<https://tradestat.commerce.gov.in/ftpa/import_commodity_group_new>) | Yes | 2026-12-09T15:25:38+00:00 |
| trade_export | 2012-01-01 | 25.37905000 | 25.37905000 | [Publisher](<https://tradestat.commerce.gov.in/ftpa/export_commodity_group_new>) | Yes | 2026-12-09T15:25:38+00:00 |
| trade_export | 2026-10-01 | 49.41875000 | 49.41875000 | [Publisher](<https://tradestat.commerce.gov.in/ftpa/export_commodity_group_new>) | Yes | 2026-12-09T15:25:38+00:00 |
| trade_export_12m | 2012-01-01 | 25.46600917 | 25.46600917 | [Publisher](<https://tradestat.commerce.gov.in/ftpa/export_commodity_group_new>) | Yes | 2026-12-09T15:25:38+00:00 |
| trade_export_12m | 2026-10-01 | 41.40159000 | 41.40159000 | [Publisher](<https://tradestat.commerce.gov.in/ftpa/export_commodity_group_new>) | Yes | 2026-12-09T15:25:38+00:00 |
| trade_import | 2012-01-01 | 42.95247000 | 42.95247000 | [Publisher](<https://tradestat.commerce.gov.in/ftpa/import_commodity_group_new>) | Yes | 2026-12-09T15:25:38+00:00 |
| trade_import | 2026-10-01 | 89.29247000 | 89.29247000 | [Publisher](<https://tradestat.commerce.gov.in/ftpa/import_commodity_group_new>) | Yes | 2026-12-09T15:25:38+00:00 |
| trade_import_12m | 2012-01-01 | 39.50505417 | 39.50505417 | [Publisher](<https://tradestat.commerce.gov.in/ftpa/import_commodity_group_new>) | Yes | 2026-12-09T15:25:38+00:00 |
| trade_import_12m | 2026-10-01 | 70.83042000 | 70.83042000 | [Publisher](<https://tradestat.commerce.gov.in/ftpa/import_commodity_group_new>) | Yes | 2026-12-09T15:25:38+00:00 |
| us_10y | 2012-01-31 | 1.83000000 | 1.83000000 | [Publisher](<https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value=2012>) | Yes | 2026-12-09T15:25:38+00:00 |
| us_10y | 2026-11-30 | 4.93000000 | 4.93000000 | [Publisher](<https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value=2026>) | Yes | 2026-12-09T15:25:38+00:00 |
| us_cpi_u | 2012-01-01 | 226.66500000 | 226.66500000 | [Publisher](<https://api.bls.gov/publicAPI/v2/timeseries/data/CUUR0000SA0?startyear=2012&endyear=2021>) | Yes | 2026-12-09T15:25:38+00:00 |
| us_cpi_u | 2026-10-01 | 337.51100000 | 337.51100000 | [Publisher](<https://api.bls.gov/publicAPI/v2/timeseries/data/CUUR0000SA0?startyear=2022&endyear=2026>) | Yes | 2026-12-09T15:25:38+00:00 |
| fiscal_balance | 2012-04-01 | -7.31679200 | -7.31700000 | [IMF workbook](<https://data.imf.org/-/media/iData/External-Storage/Documents/0FA3DC49A04D446E9D69DBEB29979E1C/en/WEOOct2026all.xlsx>) | Yes | 2026-12-09T15:25:38+00:00 |
| fiscal_balance | 2024-04-01 | -7.87460600 | -7.87500000 | [IMF workbook](<https://data.imf.org/-/media/iData/External-Storage/Documents/0FA3DC49A04D446E9D69DBEB29979E1C/en/WEOOct2026all.xlsx>) | Yes | 2026-12-09T15:25:38+00:00 |
| fiscal_balance | 2031-04-01 | -6.68147900 | -6.68100000 | [IMF workbook](<https://data.imf.org/-/media/iData/External-Storage/Documents/0FA3DC49A04D446E9D69DBEB29979E1C/en/WEOOct2026all.xlsx>) | Yes | 2026-12-09T15:25:38+00:00 |
| govt_debt | 2012-04-01 | 68.13210800 | 68.13200000 | [IMF workbook](<https://data.imf.org/-/media/iData/External-Storage/Documents/0FA3DC49A04D446E9D69DBEB29979E1C/en/WEOOct2026all.xlsx>) | Yes | 2026-12-09T15:25:38+00:00 |
| govt_debt | 2024-04-01 | 84.80520500 | 84.80500000 | [IMF workbook](<https://data.imf.org/-/media/iData/External-Storage/Documents/0FA3DC49A04D446E9D69DBEB29979E1C/en/WEOOct2026all.xlsx>) | Yes | 2026-12-09T15:25:38+00:00 |
| govt_debt | 2031-04-01 | 75.05709700 | 75.05700000 | [IMF workbook](<https://data.imf.org/-/media/iData/External-Storage/Documents/0FA3DC49A04D446E9D69DBEB29979E1C/en/WEOOct2026all.xlsx>) | Yes | 2026-12-09T15:25:38+00:00 |
