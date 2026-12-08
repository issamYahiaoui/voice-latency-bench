.PHONY: dev install lint typecheck test test-e2e bench history stats stats-check demo walkthrough playground web obs

UV ?= uv

install:
	$(UV) sync --all-extras
	cd web && pnpm install --frozen-lockfile

dev: install playground
	$(UV) run vbench run --config examples/fake.yaml
	cd web && pnpm dev

lint:
	$(UV) run ruff check .
	$(UV) run ruff format --check .
	cd web && pnpm lint

typecheck:
	$(UV) run pyright
	cd web && pnpm typecheck

test:
	$(UV) run pytest --cov=vbench --cov-report=term --cov-report=json:.coverage.json
	cd web && pnpm test

## Headline benchmark: every harness against fixed-delay fakes on the monotonic clock.
BENCH_OUT ?= results/latest
bench:
	$(UV) run vbench run --config bench/overhead.yaml --output $(BENCH_OUT).json
	$(UV) run vbench report --input $(BENCH_OUT).json --output $(BENCH_OUT).md

## Appends results/latest.json to results/history.json as release VERSION (e.g. 0.7.0).
history:
	$(UV) run vbench history --version $(VERSION) --input $(BENCH_OUT).json --output results/history.json

## Regenerates the "By the numbers" table in README.md from measured data.
stats:
	$(UV) run python scripts/stats.py --write

stats-check:
	$(UV) run python scripts/stats.py --check

demo:
	vhs demo/demo.tape

walkthrough:
	node demo/walkthrough.mjs

## Bundles Pyodide and the vbench wheel into web/public for the browser playground.
playground:
	python3 scripts/build_playground.py

web: playground
	cd web && pnpm build

## Playwright tests of the playground against the static export (run `make web` first).
test-e2e:
	cd web && pnpm test:e2e

obs:
	docker compose --profile obs up
