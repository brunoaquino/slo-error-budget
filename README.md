# slo-error-budget

**On-call: open [RUNBOOK.md](RUNBOOK.md) first.** That is page one. This README is the why.

An SLO without an error budget is a vanity target. This repository is the
smallest Prometheus contract I will put in front of a pager: an SLI, a
target, a burn-rate alert that pages only when the budget is on fire, and a
runbook that says what shipping looks like when the budget is gone.

Bruno Carvalho de Aquino — SRE / platform.

## Problem

Most "SLOs" I inherit are a Grafana panel and a rule on `rate(5xx[5m]) > N`.

That pages on traffic growth, on a single sad replica, on a one-minute
deploy blip. It does not say what happens when the month is spent. Product
keeps shipping. The target stays on the slide. Nobody is lying; nobody is
operating a reliability agreement either.

The missing piece is the **error budget**: how much unreliability we agreed
to spend, and the policy for when it is burning or gone.

## Constraints

- Prometheus recording + alerting rules. No vendor SLO product required.
- One lab service (`checkout`). 99.9% availability over 30 days is the
  example target, not a measured number from production.
- Pager fires on **budget burn**, not on a raw error count.
- The runbook is in the repo, linked from the alert, and is the first click.
- No invented live metrics. Empty series stay empty. Unit-test fixtures are
  labeled as fixtures.
- This is not the observability stack. Metrics, logs, and traces elsewhere
  explain a burn. They do not replace it.

## How the budget changes paging

Availability SLI: `good / total`, where good is any request whose `code`
does not match `5xx`. SLO: 99.9% / 30d. Budget: **0.1%** of requests.

Burn rate = `error_ratio / 0.001`. A burn of `1` spends the month exactly.
A burn of `14.4` spends ~2% of the month in one hour.

Alerts follow the Site Reliability Workbook (ch. 5) multi-window table:

| Severity | Long | Short | Burn | Budget in the long window |
|---|---|---|---|---|
| page | 1h | 5m | 14.4× | ~2% |
| page | 6h | 30m | 6× | ~5% |
| ticket | 3d | 6h | 1× | ~10% |

Both windows must trip. The long window is "this spend is real". The short
window is "it is still happening" — the page resets in minutes, not after
the whole hour ages out.

When remaining budget is below 0.2, risky deploys freeze. When it is
negative, reliability work wins. That table lives in the runbook, not in a
hallway conversation after the incident.

```
requests → http_requests_total{service,code}
        → recording rules (SLI, burn, remaining)
        → page | ticket | silence
        → RUNBOOK.md (shipping policy)
```

## What is in here

| Path | Role |
|---|---|
| [RUNBOOK.md](RUNBOOK.md) | First page on a page |
| [docs/sli.md](docs/sli.md) | SLI/SLO contract |
| [docs/adr-0001-page-on-budget-burn.md](docs/adr-0001-page-on-budget-burn.md) | Why burn rate, not `5xx > N` |
| [prometheus/slo-targets.yaml](prometheus/slo-targets.yaml) | Targets as rules (`vector(0.999)`), not comments |
| [prometheus/recording-rules.yaml](prometheus/recording-rules.yaml) | SLI + burn + remaining budget |
| [prometheus/burn-rate-alerts.yaml](prometheus/burn-rate-alerts.yaml) | Multi-window pages and tickets |
| [prometheus/tests/burn-rate.test.yml](prometheus/tests/burn-rate.test.yml) | `promtool` fixtures locking the math |
| [grafana/queries.md](grafana/queries.md) | PromQL for panels — no painted dashboard |
| [examples/app](examples/app) | Tiny emitter. Counters move when you hit `/work` |

A second SLI (latency ≤ 300 ms, 99% / 30d) is in the same files so the
pattern is visible. Availability is what pages first.

## Load the rules

```bash
make test
```

That runs `promtool check rules` and the unit tests in Docker
(`prom/prometheus:v2.55.1`). CI does the same.

```bash
# Scrape the lab app, evaluate rules. No traffic → empty SLI. That is correct.
docker compose up --build

# Optional: generate requests. Still not a historical dataset.
docker compose --profile demo up --build

# Optional: spend budget on purpose (lab only).
FAIL_RATE=0.05 docker compose --profile demo up --build
```

Prometheus: http://localhost:9090  
App metrics: http://localhost:8080/metrics

Point your own Prometheus at `prometheus/*.yaml`. Required metric:
`http_requests_total` with labels `service` and `code`. Latency rules need
`http_request_duration_seconds` with a `le="0.3"` bucket. Details in
[docs/sli.md](docs/sli.md).

## What this is not

- **Not a full observability stack.** No Loki, no Jaeger, no Grafana install,
  no Alertmanager routing tree. Those belong in a platform repo.
- **Not Sloth / Pyrra / Nobl9.** Fine tools once you have many SLOs. The
  math here is meant to be read, not generated.
- **Not a promise that a production checkout API is at 99.9%.** There is no
  production series in this repository.
- **Not a dashboard with a green 99.97%.** If you need a panel, use
  [grafana/queries.md](grafana/queries.md) against *your* Prometheus.

## What I would not do

- Copy 99.9% from this repo onto a service whose product owners will not
  freeze deploys when the budget hits zero. Pick a target they will defend.
- Page on saturation or on one replica. Those are explanations.
- Fill remaining-budget with `or vector(1)` so the panel is never empty.
- Lower the SLO during an incident to clear the page.

## License

Apache-2.0. Copyright 2026 Bruno Carvalho de Aquino.
