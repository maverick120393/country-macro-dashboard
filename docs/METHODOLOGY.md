# Indicator methodology

## Real GDP growth

Use MoSPI's quarterly year-over-year percentage change in real GDP at constant prices. Label quarters by India's April–March financial year. For example, April–June 2023 is Q1 FY2023-24.

At ingestion, check the coverage of the official 2022-23-base quarterly back series. Use it across the full available history if it covers the earlier quarters. Otherwise take published 2011-12-base growth through Q4 FY2022-23 and published 2022-23-base growth from Q1 FY2023-24. Mark the series break at Q1 FY2023-24. Every growth rate must compare quarters on the same base. [MoSPI quarterly release](https://www.mospi.gov.in/uploads/release_calendar/1796035887893_Press_Note_on_GDP_Estimates_for_Q2_2026-27.pdf)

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

If MoSPI did not publish the 2012 petrol/diesel item indices, use the two published groups for that segment and disclose retained vehicle fuel on the chart and here. Verify the availability of weights and indices before choosing the historical definition. Connect the two segments using their YoY rates and show a dashed marker at January 2026. Compare the computed value with available RBI monthly figures and report the signed difference (computed minus published) in percentage points. [RBI definition and discussion](https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=23800)
