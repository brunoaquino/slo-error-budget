PROM_IMAGE ?= prom/prometheus:v2.55.1
PROMTOOL = docker run --rm --entrypoint promtool -v "$(CURDIR):/work" -w /work $(PROM_IMAGE)

.PHONY: check test up down

check:
	$(PROMTOOL) check rules \
		prometheus/slo-targets.yaml \
		prometheus/recording-rules.yaml \
		prometheus/burn-rate-alerts.yaml

test: check
	$(PROMTOOL) test rules prometheus/tests/burn-rate.test.yml

up:
	docker compose --profile demo up --build

down:
	docker compose --profile demo down
