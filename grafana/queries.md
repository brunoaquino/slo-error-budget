# Grafana / PromQL

These are the panels I would actually put on a service page. They read
recording rules. They do not ship a dashboard JSON with painted numbers.

If a series is empty, the graph is empty. That is the correct state when
you have no traffic, no histogram, or not enough retention for 30 days.

## 1. Availability SLI (5m / 1h)

```promql
sli:http_availability:ratio_rate5m{service="checkout"}
sli:http_availability:ratio_rate1h{service="checkout"}
```

Overlay the target — a rule, not a hardcoded 0.999 in the panel:

```promql
slo:availability:target{service="checkout"}
```

## 2. Error-budget remaining (30d)

```promql
slo:availability:error_budget_remaining:ratio{service="checkout"}
```

Expect **no data** until Prometheus (or Mimir/Thanos) has ~30 days of the
underlying counter. Do not fill the panel with `or vector(1)`.

Thresholds I would draw as lines, not as "current value" text:

- `0.2` — freeze risky deploys
- `0` — budget gone

## 3. Burn rate

```promql
slo:availability:burn_rate5m{service="checkout"}
slo:availability:burn_rate1h{service="checkout"}
slo:availability:burn_rate6h{service="checkout"}
```

Lines at `1`, `6`, and `14.4` match the alert table. A burn of `1` is not
an incident; it is "we will spend the month exactly".

## 4. Time to exhaust (diagnostic)

If the current 1h burn stayed constant — not a prediction, a unit conversion:

```promql
(30 * 24)
/
clamp_min(slo:availability:burn_rate1h{service="checkout"}, 0.001)
```

Hours of budget left **at this burn**. Hide the panel when burn is ~0 so
nobody quotes "720 hours remaining" as a forecast.

## 5. Request mix (why it burned)

```promql
sum by (code) (rate(http_requests_total{service="checkout"}[5m]))
```

This is the first split after the runbook. It is not an SLO.

## 6. Latency SLI

```promql
sli:http_latency:ratio_rate5m{service="checkout"}
slo:latency:target{service="checkout"}
```

If empty: the `le="0.3"` bucket is missing. Fix instrumentation. Do not
change `le` in the panel to a bucket you happen to have.

## Alerting from Grafana?

No. Alerts live in `prometheus/burn-rate-alerts.yaml` so `promtool` can
test them and so the pager and the runbook share one definition. Grafana
contact points for these rules are a second path that will drift.
