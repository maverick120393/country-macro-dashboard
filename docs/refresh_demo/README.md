# Hosted refresh evidence

## Primary evidence — scheduled run

[Refresh #6](https://github.com/maverick120393/country-macro-dashboard/actions/runs/48335449493) was triggered by the GitHub Actions **schedule** on December 9, 2026. Acquisition started at 15:23:49 UTC and finished at 15:25:31 UTC. All 24 series succeeded, with zero stale observations and zero retries pending. Only the USD Indian basket crude series recorded a change. The test, validation, source-verification and publish steps also succeeded.

- [Exact log line](scheduled-run.jsonl), copied byte for byte from [line 5 of the committed refresh log](https://github.com/maverick120393/country-macro-dashboard/blob/36f4211/data/refresh_log.jsonl#L5). Run ID `48335449493-1`.
- [Live Streamlit header](live-header.png) with Data vintage open and its [capture record](capture.json). The header reads **9 Dec 2026, 20:55 IST · 09:25 CT** and **Updated · 24/24 current**.

## Supporting evidence — manual runs

Two consecutive manual dispatches exercised the same refresh job.

| GitHub Actions run | Started UTC | Finished UTC | Data result | Series checked | Series changed |
|---|---|---|---|---:|---:|
| [Run 48182147390](https://github.com/maverick120393/country-macro-dashboard/actions/runs/48182147390) | 2026-12-08T23:01:03+00:00 | 2026-12-08T23:02:52+00:00 | success | 24 | 2 |
| [Run 48189301293](https://github.com/maverick120393/country-macro-dashboard/actions/runs/48189301293) | 2026-12-08T23:44:28+00:00 | 2026-12-08T23:46:10+00:00 | success | 24 | 0 |

The first hosted acquisition produced small floating-point differences from the previous local release. The second run checked all publishers again. Neither run used a mirror. The initial runner setup attempt on Ubuntu 26.04 stopped before acquisition. Both tabulated runs used Ubuntu 24.04.

The [unchanged-run record](unchanged-run.json) has `changed: false` for all 24 series in run 48189301293-1. The later [partial-run record](partial-run.json) shows how the dashboard retained the November observations for the India yield, spread and ratio after a DBIE timeout.

Of the four acquisitions up to run 48193684558-1, two recorded a DBIE timeout. The earlier Ubuntu setup failure occurred before acquisition. The workflow is scheduled at 02:30 and 14:30 UTC. DBIE retries wait 5, 10 and 20 seconds.

The [four full-page dashboard examples](../screenshots/) were rendered from application commit [e19f9b0](https://github.com/maverick120393/country-macro-dashboard/commit/e19f9b0) before Refresh #6. The live header above shows the scheduled release.
