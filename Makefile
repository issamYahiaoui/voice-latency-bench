.PHONY: dev install lint typecheck test bench stats stats-check demo walkthrough web obs

UV ?= uv

install:
	$(UV) sync --all-extras
	cd web && pnpm install --frozen-lockfile

dev: install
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

## Regenerates the "By the numbers" table in README.md from measured data.
stats:
	$(UV) run python scripts/stats.py --write

stats-check:
	$(UV) run python scripts/stats.py --check

demo:
	vhs demo/demo.tape

walkthrough:
	$(UV) run python demo/walkthrough.py

web:
	cd web && pnpm build

obs:
	docker compose --profile obs up
