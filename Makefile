.PHONY: install check

install:
	pnpm install --frozen-lockfile

check:
	pnpm exec nx run open-modular-platform:check

.PHONY: db-up migrate validate db-test

db-up:
	docker compose up -d --wait postgres

migrate validate: db-up
	pnpm exec nx run-many -t $@ --projects='db-*' --parallel=1 --output-style=static

db-test: migrate
	docker compose exec -T postgres psql -X -v ON_ERROR_STOP=1 -U postgres -d library < database/test.sql

.PHONY: contracts-generate contracts-validate contracts-compatibility contracts-test

contracts-generate contracts-validate contracts-compatibility contracts-test: db-up
	pnpm exec nx run database-contracts:$(@:contracts-%=%) --output-style=static

.PHONY: produce ingest pipeline-test

produce ingest:
	pnpm exec nx run catalog-pipeline:$@ --output-style=static

pipeline-test:
	pnpm exec nx run catalog-pipeline:test --output-style=static

.PHONY: dev-up publish prod-up prod-status deploy rollback prod-produce prod-ingest

dev-up: db-up
	docker compose up -d web

publish prod-up prod-status deploy rollback prod-produce prod-ingest:
	python3 scripts/release.py $@

.PHONY: ci cd integration

ci cd:
	python3 -B scripts/pipeline.py $@

integration:
	python3 scripts/release.py ci

.PHONY: acceptance
acceptance:
	bash scripts/acceptance.sh
