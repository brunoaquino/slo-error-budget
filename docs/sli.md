# SLI and SLO definition

This is the contract the recording rules implement. If a number is not here,
it is not an SLO.

The `checkout` service is a **lab example**. The 99.9% target is a typical
user-facing API default, not a measurement of a live system. This repository
does not ship historical metrics.

## Availability (pages)

| Field | Value |
|---|---|
| Service | `checkout` |
| SLI name | availability |
| Event | an HTTP request leaving the service |
| Good event | `http_requests_total` with `code` **not** matching `5..` |
| Bad event | `code` matching `5..` |
| SLI | `good / total` over a time window |
| SLO | **99.9%** good events over a rolling **30 days** |
| Error budget | `1 - 0.999 = 0.001` of requests |
| Required labels | `service`, `code` |
| Required metric | `http_requests_total` |

`4xx` is good for this SLI. A broken client is not unavailability of
`checkout`. If your product treats `429` or `401` as *your* failure, change
this definition and the matcher in `prometheus/recording-rules.yaml` together.

Burn rate for a window:

```
burn = error_ratio / error_budget
     = (1 - availability) / (1 - SLO)
```

A burn of `1` spends the whole 30-day budget in 30 days. A burn of `14.4`
spends it in `30d / 14.4 ≈ 50 hours`.

## Latency (optional second SLI)

| Field | Value |
|---|---|
| Service | `checkout` |
| SLI name | latency |
| Event | an HTTP request with a recorded duration |
| Good event | duration ≤ **300 ms** |
| SLI | `rate(http_request_duration_seconds_bucket{le="0.3"}[w]) / rate(..._count[w])` |
| SLO | **99%** good events over **30 days** |
| Error budget | `0.01` of requests |
| Required metric | `http_request_duration_seconds` histogram |
| Required buckets | must include `0.3` (also ship `0.05`, `0.1`, `0.5`, `1`, `2.5`) |

If the `0.3` bucket is missing, Prometheus silently uses a higher `le` and
the SLI is a lie. Empty series is better than a wrong bucket. Check
`http_request_duration_seconds_bucket{le="0.3"}` exists before you enable
latency pages.

## What is not an SLI here

- Saturation (CPU, memory, queue depth). Those are diagnostic, not the SLO.
- Probe success from a single blackbox target. Use it to *explain* a burn,
  not to replace request-weighted availability.
- "The dashboard looks fine." Dashboards do not page.

## Adding a service

1. Emit `http_requests_total` with `service` and `code`.
2. Add a `slo:availability:target` series in `prometheus/slo-targets.yaml`.
3. Keep the alert names. They match on `service`.
4. Copy [RUNBOOK.md](../RUNBOOK.md) and replace the service name. The first
   page of the new runbook is still the budget table.
