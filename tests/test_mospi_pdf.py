"""Feasibility check for the published GDP row in Statement 2, printed page 10."""

from pathlib import Path

import pdfplumber


def test_published_real_gdp_growth_cells():
    fixture = Path(__file__).parent / "fixtures" / "mospi_gdp_q2_fy2026_27.pdf"
    with pdfplumber.open(fixture) as release:
        page = release.pages[10]
        text = page.extract_tables()[0][1][0]
    statement = text.split("Statement 2:", 1)[1]
    row, = (line.split() for line in statement.splitlines() if line.startswith("GDP "))
    # Printed year-over-year columns in order: Q1 and Q2 of each fiscal year.
    assert row[-4:] == ["6.9", "8.1", "7.8", "7.9"]
