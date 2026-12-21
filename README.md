# open-modular-platform

A fictional digital library with synthetic data. Nx orchestrates a Gradle Kotlin DSL
build and three independent Flyway projects. pnpm discovers packages under
`frontend/*` and `backend/*`. There are no applications yet.

## Workspace

Use Node.js 24, pnpm 11.25.0, JDK 21, Make and Docker Compose v2 in a POSIX shell.
No cloud account or environment file is required.

```sh
make install
pnpm exec nx show projects
make check
```

## Local database

```sh
make db-up       # Start PostgreSQL on 127.0.0.1:5432
make migrate     # Apply all migrations
make validate    # Verify Flyway histories and checksums
make db-test     # Migrate and test permissions in a rolled-back transaction
docker compose down
```

The `library` database persists in a named volume. PostgreSQL runs
[infrastructure/local/init.sql](infrastructure/local/init.sql) only on first initialization.
All credentials are public development defaults for local use only.

| Nx project | Owned schemas | External read available to runtime |
| --- | --- | --- |
| db-catalog | ingestion, catalog | None |
| db-collections | collections | catalog.book_v1 |
| db-insights | insights | collections.collection_v1 |

Each module's `<module>_migration` role owns its schemas and a separate
`flyway_schema_history` in the module's namesake schema. The `<module>_runtime`
role can modify its own data and read granted views. It cannot create objects.
Cross-module IDs are plain references without foreign keys.

Run one project with `pnpm exec nx run db-catalog:migrate` or
`pnpm exec nx run db-catalog:validate`. Each command starts a disposable Flyway container.
Replace `db-catalog` with either of the other project names as needed.

See the [project rules](AGENTS.md) and [progress](PROGRESS.md).
