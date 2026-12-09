# Hosted refresh evidence

Two consecutive manual dispatches exercised the same job used by the 02:30 UTC daily schedule. The complete per-series observations, source URLs and outcomes are in the [refresh log](../../data/refresh_log.jsonl).

| GitHub Actions run | Started UTC | Finished UTC | Data result | Series checked | Series changed |
|---|---|---|---|---:|---:|
| [Run 48182147390](https://github.com/maverick120393/country-macro-dashboard/actions/runs/48182147390) | 2026-12-08T23:01:03+00:00 | 2026-12-08T23:02:52+00:00 | success | 24 | 2 |
| [Run 48189301293](https://github.com/maverick120393/country-macro-dashboard/actions/runs/48189301293) | 2026-12-08T23:44:28+00:00 | 2026-12-08T23:46:10+00:00 | success | 24 | 0 |

The first hosted acquisition produced small floating-point differences from the previous local release. The second run checked all publishers again. Neither run used a mirror. The initial runner setup attempt on Ubuntu 26.04 stopped before acquisition. Both tabulated runs used Ubuntu 24.04.

## Files

- [unchanged-run.json](unchanged-run.json) contains the complete log record for run 48189301293-1. All 24 series have `changed: false`.
- [partial-run.json](partial-run.json) contains the complete record for run 48193684558-1. The India yield, spread and ratio retained their November observations. All three were within their publication lags.
- [live-header.png](live-header.png) shows the deployed header with Data vintage open.
- [capture.json](capture.json) identifies the screenshot source revision, public URL, capture time, displayed refresh time and published run ID.

Of the four logged acquisitions through run 48193684558-1, two recorded a DBIE timeout. The earlier Ubuntu setup failure never reached DBIE. The workflow now runs at 02:30 and 14:30 UTC. A DBIE timeout starts a new browser attempt after 5, 10 and 20 seconds, up to three retries.

The December 9 captures use application commit [e19f9b0](https://github.com/maverick120393/country-macro-dashboard/commit/e19f9b0f88be8cf843a2970056e477a0cd57fe43) and log record `48193684558-1`. Playwright captured the header directly from Streamlit Cloud. The [four full-page captures](../screenshots/) were rendered locally from the same committed code and data. The live header displayed **9 Dec 2026, 05:43 IST · 8 Dec 2026, 18:13 CT** and **Updated · 21/24 current**. The three remaining series were within lag and awaiting a fetch retry.
