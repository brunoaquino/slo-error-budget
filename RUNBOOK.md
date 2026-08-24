# Runbook — error-budget burn

**You were paged. Start here. Do not open a dashboard first.**

This page is the operating contract. The Prometheus rules exist so this page
gets used, not so a graph looks green.

Lab service in this repo: `checkout`. Availability SLO: **99.9% / 30 days**.
Error budget: **0.1%** of requests (about 43 minutes of total unavailability
in a 30-day window, if the service is either up or down). Substitute your
service name; do not copy the target without a product conversation.

---

## 1. What fired?

| Alert | Windows | Burn | Budget spent in the long window | You have |
|---|---|---|---|---|
| `SLOErrorBudgetBurnPageFast` | 1h **and** 5m | 14.4× | ~2% | minutes |
| `SLOErrorBudgetBurnPageSlow` | 6h **and** 30m | 6× | ~5% | hours |
| `SLOErrorBudgetBurnTicket` | 3d **and** 6h | 1× | ~10% | this week |
| `SLOErrorBudgetExhausted` | 30d | — | ≥100% | stop spending unreliability |

A raw `5xx` spike that does **not** appear here is not a page. It is noise,
or it is a graph for the people already in the incident.

Both windows must be true. That is why a two-minute blip does not wake you,
and why the page clears minutes after the burn stops instead of an hour later.

---

## 2. Is the budget already gone?

Query (empty series is expected until you have ~30 days of samples):

```promql
slo:availability:error_budget_remaining:ratio{service="checkout"}
```

| Remaining | Shipping policy |
|---|---|
| no data | 30-day window is not full. Treat the page as user pain anyway. |
| `> 0.2` | Budget exists. Fix the burn. Keep shipping. |
| `0` to `0.2` | Last stretch. Freeze risky deploys and experiments. |
| `< 0` | Overspent. Reliability work wins. Feature work waits. |

**This table is the point of the SLO.** A target without a shipping policy is
a vanity number on a slide.

---

## 3. Confirm the SLI, not the symptom

```promql
sli:http_error_ratio:rate5m{service="checkout"}
sli:http_error_ratio:rate1h{service="checkout"}
sli:http_availability:ratio_rate5m{service="checkout"}
```

Then open the request counter that feeds those rules:

```promql
sum by (code) (rate(http_requests_total{service="checkout"}[5m]))
```

Decide:

1. **Is traffic real?** A scrape gap or a missing `code` label looks like a
   burn. Check `up` and the last scrape timestamp before you roll back prod.
2. **Which codes?** This SLI treats `5xx` as bad and everything else as good.
   A flood of `401`/`404` will not page. If that is wrong for your API, change
   the SLI — do not add a second alert on `4xx` rate.
3. **Which path / instance?** The recording rules aggregate `by (service)`.
   Split by `instance`, `method`, or handler only after the service-level
   ratio confirms a burn. Do not debug a replica until the SLO says it matters.

Latency (optional second SLI in this repo) is **not** this page. If
`SLOLatencyBudgetBurnPageFast` fired, jump to [Latency](#latency-sli).

---

## 4. Mitigate (in order)

1. **Stop the spend.** Rollback, shed load, disable the feature flag, take
   the bad canary out of service. The budget does not care that the change
   was "small".
2. **Do not "fix forward" on a fast burn** unless you can prove the forward
   fix reduces `sli:http_error_ratio:rate5m` in the next few minutes.
3. **Protect the remaining budget.** If remaining is below 0.2, you are done
   shipping for this window except for the mitigation itself.
4. **Write the cause in the ticket before you close the page.** A page with
   no cause is how vanity SLOs come back.

Silence is allowed for a **known** burn you have already accepted (load test,
planned failover). Silence is not allowed because the page is annoying.

---

## 5. After the page

- Fast / slow page: blameless note. What burned, how much budget, what you
  would refuse next time.
- Ticket burn: this is drift. Schedule the work. A ticket you ignore is how
  the next page becomes a 14.4× surprise.
- Exhausted: the next change that can fail does not ship until remaining
  recovers or product explicitly spends more budget. That decision is written
  down, not implied by a green graph the following Monday.

---

## Latency SLI

Same burn-rate math, different good event: a request is good when it finishes
at or under **300 ms** (`le="0.3"` on `http_request_duration_seconds`).

```promql
sli:http_latency_error_ratio:rate5m{service="checkout"}
```

If this series is empty, the histogram is missing or the `0.3` bucket does
not exist. That is a instrumentation bug, not an SLO miss. Fix the buckets
before you page on latency.

---

## What this runbook refuses

- Paging on absolute `5xx` counts. Traffic growth is not an incident.
- Paging because a single replica is sad while the service SLI is inside budget.
- Changing the SLO target during an incident to make the page stop.
- Inventing a remaining-budget percentage when the 30-day series is empty.

---

## Links

- [SLI / SLO definition](docs/sli.md)
- [Why we page on burn rate](docs/adr-0001-page-on-budget-burn.md)
- [PromQL for panels](grafana/queries.md)
- Alerting on SLOs — *Site Reliability Workbook*, ch. 5:
  https://sre.google/workbook/alerting-on-slos/
