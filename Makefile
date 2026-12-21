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
