# India Macro Monitor

An eight-indicator dashboard for Kellogg FINC-470 International Finance. The Streamlit entry point is `app.py`. The dashboard reads observations from committed files. Data collection runs separately.

[Open India Macro Monitor on Streamlit Cloud](https://country-macro-dashboard.streamlit.app/)

## Local development on macOS

Run from the repository root.

```sh
brew install python@3.12
"$(brew --prefix python@3.12)/bin/python3.12" -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export PLAYWRIGHT_BROWSERS_PATH=0
python -m playwright install chromium
python -m pip check
python -m pytest -q
python -m streamlit run app.py
```

Playwright stores Chromium inside the virtual environment with this setting. Set the same variable when running browser checks in a new shell.

## Dashboard sections

| Question | Measures |
| --- | --- |
| Is the economy healthy? | Real GDP growth, headline and core CPI inflation |
| Is monetary policy credible? | RBI repo rate, India 10-year yield, real policy rate |
| Can India pay its way with the rest of the world? | Real exchange rate, goods exports, imports and trade balance |
| Is the government solvent? | General government debt and fiscal balance |
| What do markets think? | India–US 10-year spread and yield ratio |
| Swing factor: What could knock India off course? | Indian basket crude in USD and INR per barrel |

## Repository layout

`dashboard/` holds presentation code. `pipeline/` holds ingestion, transformations and validation. `data/` holds source files, reference inputs and published series. `verify/` and `tests/` hold verification tools and regression tests. `docs/` holds the methodology, verification evidence and deployment instructions.

GitHub Actions tests Python 3.12 on pushes and pull requests. The 02:30 and 14:30 UTC refreshes and manual dispatch use the same release job. See the [deployment guide](docs/DEPLOY.md), [two hosted refreshes](docs/refresh_demo/README.md), and [source comparisons](docs/verification.md).

## Refreshing and validating data locally

From the project virtual environment, run an adapter by name, for example `python -m pipeline.refresh treasury`. Supported source names are `cpi`, `repo`, `india_10y`, `trade`, `oil`, `fx`, `us_cpi`, `treasury`, `weo` and `gdp`. After updating inputs, run `python -m pipeline.refresh derived`, then `python -m pipeline.validate --write` and `python -m dashboard.readings --write`. The validator checks the input file hashes, schema, observation ranges and coverage. Review dates, gaps and unusual changes in `data/metadata.json` before committing the release. Use `--as-of YYYY-MM-DD` to reproduce a prior freshness check.
