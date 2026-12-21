.PHONY: install check

install:
	pnpm install --frozen-lockfile

check:
	pnpm exec nx run open-modular-platform:check
