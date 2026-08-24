# ADR 0001 — Page on error-budget burn, not on raw error rate

- Status: accepted
- Date: 2026-08-24
- Decider: Bruno Carvalho de Aquino

## Context

A 99.9% availability target is cheap to write and expensive to operate. The
failure mode I keep seeing: a Prometheus rule on `rate(http_requests_total{code=~"5.."}[5m]) > N`,
a dashboard titled "SLO", and a pager that fires on traffic spikes, single
replica flaps, or a one-minute deploy blip. Nobody can say what happens when
the target is missed, so nothing happens. That is a vanity SLO.

We needed a paging policy that:

1. Wakes a human only when the *agreement* is being spent fast.
2. Clears when the spend stops, instead of an hour later.
3. Still catches a slow leak that would empty the month.

## Decision

Page on **multi-window, multi-burn-rate** of the error budget, as in the
Site Reliability Workbook, chapter 5.

For a 30-day, 99.9% SLO:

| Severity | Long window | Short window | Burn | Budget in the long window |
|---|---|---|---|---|
| page | 1 hour | 5 minutes | 14.4× | ~2% |
| page | 6 hours | 30 minutes | 6× | ~5% |
| ticket | 3 days | 6 hours | 1× | ~10% |

Both windows must exceed the threshold. The long window carries meaning
("this spend is real"). The short window carries freshness (fast reset).

The SLO target is a Prometheus recording rule (`slo:availability:target`),
not a comment and not a Grafana hardcoded `0.999`.

When the 30-day remaining budget crosses zero, fire a **ticket**, not a
page. The page is user pain. The ticket is the shipping freeze.

## Alternatives considered

**Threshold on 5xx per second.** Simple. Pages when traffic grows, when a
scrape duplicates, when a health check is mislabeled. No connection to the
SLO. Rejected.

**Single-window burn (`rate[1h] > 14.4 × budget`).** Detects real spend.
Resets only after the whole hour ages out, so the pager stays red while the
service is already healthy. Rejected for pages. Fine as a graph.

**Page on any SLO miss over 5 minutes.** For 99.9%, five minutes of 100%
downtime is already ~0.01% of a 30-day budget — noticeable, not an emergency
by itself. This policy trains people to ignore the pager. Rejected.

**SLO tools (Sloth, Pyrra, Nobl9).** Good when you have many services and a
platform team to own the generator. This repo is the contract in plain
Prometheus so the math is reviewable in one PR. I would generate rules from
these files if the catalog grew past a handful of SLOs — I would not start
there.

## Consequences

- Recording rules must exist for every window the alerts name. That is
  operational cost. It is cheaper than a pager people mute.
- A 30-day remaining-budget series needs long retention or a long-term store.
  Until then the series is **empty**. We do not substitute a fake percentage.
- Product must accept the freeze table in [RUNBOOK.md](../RUNBOOK.md). If
  they will not, do not publish a 99.9% SLO. Pick a target they will defend.
- Brief outages inside budget do not page. That is the feature. Write it in
  the onboarding doc so the next SEV call does not "fix" it by lowering
  thresholds.
