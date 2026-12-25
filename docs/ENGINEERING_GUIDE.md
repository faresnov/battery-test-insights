# Battery Test Insights: engineering guide

Time-series telemetry summaries with signed and direction-specific integration, excluded interval audit and offline HTML reports.

## 1. Generate and inspect telemetry

Python 3.10+; no third-party dependencies.

```sh
python battery.py generate sample.csv
python battery.py summarize sample.csv --gap-s 10 --output summary.json --report report.html
python -m unittest discover -s tests
```

The included fictional data has three run IDs; SIM-02 includes a deliberate timestamp gap. Open report.html for coverage and signed Ah/Wh. Look at `excluded_intervals` for exact time ranges that were not integrated.

## 2. CSV schema

run_id (text), elapsed_s (nonnegative seconds), voltage_v, current_a, temperature_c (finite numbers). Rows are sorted by elapsed time per run. First valid duplicate timestamp is retained. The interval threshold must be finite and positive; intervals longer than it are excluded. The threshold is an analysis convention, not a battery safety limit.

## 3. Formulas

For samples a and b separated by Δt seconds, signed Ah = (Ia + Ib) × Δt / 7200; signed Wh = (Va×Ia + Vb×Ib) × Δt / 7200. Positive and negative magnitudes use piecewise-linear interpolation of endpoint current/power, split at zero. Signed = positive minus negative before rounding. Coverage = summed accepted interval time / first-to-last elapsed time; a single sample has no duration and null coverage. Extrema include all valid sampled values even if a gap neighbors them. No conclusion about state of health, safety, reliability or acceptance follows.

## 4. Verification exercise

For 4 V, 2 A from 0 to 5 s, expect 0.002778 Ah and 0.011111 Wh. A 15 s interval is excluded at a 10 s gap threshold. Change the threshold to see the effect on integration and coverage. Use only authorized data and keep reports local.

## Contribution and privacy

Use only authorized input. Keep real personal, employer and participant records out of issues, pull requests and sample datasets. Reproduce bugs using invented data, include the release version and exact command, and verify changes with the supplied tests. This tool is not certified to make product-release, safety or financial decisions.
