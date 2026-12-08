# Hosted refresh evidence

Two consecutive manual dispatches exercised the same job used by the 02:30 UTC daily schedule. The complete per-series observations, source URLs and outcomes are in the [refresh log](../../data/refresh_log.jsonl).

| GitHub Actions run | Started UTC | Finished UTC | Data result | Series checked | Series changed |
|---|---|---|---|---:|---:|
| [Run 48182147390](https://github.com/maverick120393/country-macro-dashboard/actions/runs/48182147390) | 2026-12-08T23:01:03+00:00 | 2026-12-08T23:02:52+00:00 | success | 24 | 2 |
| [Run 48189301293](https://github.com/maverick120393/country-macro-dashboard/actions/runs/48189301293) | 2026-12-08T23:44:28+00:00 | 2026-12-08T23:46:10+00:00 | success | 24 | 0 |

The first hosted acquisition produced small floating-point differences from the previous local release. The second run checked all publishers again. Neither run used a mirror. The initial runner setup attempt on Ubuntu 26.04 stopped before acquisition. Both tabulated runs used Ubuntu 24.04.
