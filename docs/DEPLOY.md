# Deploy India Macro Monitor

[Live dashboard on Streamlit Community Cloud](https://country-macro-dashboard.streamlit.app/)

## Streamlit Community Cloud

1. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/) with a GitHub account that can administer the repository. Choose **Create app**, then **Yup, I have an app**.
2. Select **maverick120393/country-macro-dashboard**, branch **main**, and main file **app.py**. The app starts from the repository root.
3. In **Advanced settings**, select **Python 3.12**. Leave **Secrets** empty. The dashboard reads committed files, including the PPAC history and the latest verification report.
4. Choose **Deploy**. Check that the app displays the header, eight KPI tiles, six sections and three evidence panels. Check one CSV download and the refresh timestamp against the latest successful run in the log. [Streamlit deployment instructions](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)

## GitHub Actions

Enable Actions for the repository and allow the release workflow to push a data commit to `main`. Under **Settings → Actions → General → Workflow permissions**, enable **Read and write permissions**. The refresh job uses GitHub’s automatic `GITHUB_TOKEN` with `contents: write`. The test workflow needs read permission. Branch protection must permit the release commit. No personal access token, BLS key, PPAC login or Streamlit secret is required by these jobs.

The refresh is scheduled at **02:30 and 14:30 UTC daily**. GitHub may queue scheduled jobs. For a manual run select **Actions → Refresh → Run workflow → main**. The job installs Python 3.12 and the pinned Playwright Chromium on Ubuntu 24.04. Streamlit Cloud serves the committed data and does not launch that browser.

The job stages publisher responses and calculated series, validates their schema, coverage and lineage, reproduces the readings, and compares historical and latest values with publisher records. It runs pytest and commits the release and verification report together. The application picks up new commits on the deployment branch.

## Reading a refresh result

- **Success** means all source adapters returned validated data. An unchanged observation still counts as a successful source check.
- **Partial** means a publisher was unavailable. Its previous observations are retained. Affected series show “Retry pending”. Staleness is evaluated separately from the age of the observation or WEO vintage. The app exposes the result even when GitHub successfully publishes the partial release.
- **Failed** means the candidate was rejected or could not be published. Inspect the first failed Actions step. The application keeps serving the prior committed observations. A validation failure inside ingestion records the failed attempt in the log. A runner setup or Git push failure may have evidence only in Actions.

The app shows the last 30 recorded attempts in IST and US Central time. The complete history, including source URLs, errors and per-series changes, is in [refresh_log.jsonl](../data/refresh_log.jsonl). See [refresh evidence](refresh_demo/README.md).

## Local verification

From a Python 3.12 virtual environment with the pinned requirements installed, run:

```sh
python -m pytest -q
python -m pipeline.validate
python -m dashboard.readings
python -m verify.verify_sources
streamlit run app.py
```

In another terminal, set `PLAYWRIGHT_BROWSERS_PATH=0`, install Chromium with `python -m playwright install chromium`, and run `python verify/screenshots.py`. The four full-page screenshots are saved in `docs/screenshots/`.
