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

The original release is stored in `tests/fixtures/mospi_gdp_q2_fy2026_27.pdf` (SHA-256 `38d4f22a494648a076ece7a494f6eb0b647a0ac1b86ccaf007c0256eb7ac2e89`). Run `python -m pytest -q tests/test_mospi_pdf.py` to reproduce the comparison. This checks extraction for that release layout. Verification of dashboard observations begins after ingestion.
