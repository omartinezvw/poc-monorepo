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

## Database contracts

Run `make migrate` first. The migrated PostgreSQL schemas are the source of truth.
Use Python 3.10+ and the workspace tools above. Python calls psql in the Compose
container. Generating definitions requires no local PySpark installation.

| Make command | Nx target on `database-contracts` | Purpose |
| --- | --- | --- |
| `make contracts-compatibility` | `compatibility` | Compare live columns with the saved contract before regeneration |
| `make contracts-validate` | `validate` | Fail on any column drift or stale Spark definitions |
| `make contracts-generate` | `generate` | Refresh compatible JSON, PySpark and Catalog Kotlin outputs |
| `make contracts-test` | `test` | Exercise changes in a disposable schema-only database copy |

[Version 1](contracts/database/v1/) contains the JSON manifest and PySpark
`schemas` dictionary keyed by qualified relation name. Review their diffs after
generation. jOOQ writes local, Git-ignored sources to `contracts/database/v1/kotlin/`.
Run `./gradlew generateCatalog` for Kotlin alone.

A nullable addition passes compatibility but triggers drift until regenerated.
Generation refuses to overwrite v1 for removals, type changes, tightened nullability
or new required columns without a default or identity on existing relations.
Preserve v1 and introduce a new version for breaking changes.

## Daily Catalog import

After `make install` and `make migrate`, run:

```sh
make produce        # Create missing topics and publish the fictional dataset
make ingest         # Read all available events and upsert in one transaction
make pipeline-test  # Publish duplicates and import the same data twice
```

These run the uncached Nx targets `catalog-pipeline:produce`, `catalog-pipeline:ingest`
and `catalog-pipeline:test`. Compose starts a local KRaft broker and a disposable
PySpark job. For one topic, run
`docker compose run --rm --build pyspark /pipeline/ingest.py --topic book`
after loading its authors.

The upstream publisher clears and republishes each complete daily dataset.
Start ingestion after publication finishes. The demo producer appends samples
to allow replay testing. It leaves existing messages in place.

Spark reads each topic in batch from the beginning of retained data. It casts
JSON fields using the generated v1 StructTypes and checks required fields.
There are no stored consumer positions or checkpoints. The job processes
`author`, `book` and `book-metadata` separately in foreign-key order, writing
to `ingestion.author`, `ingestion.book` and `ingestion.book_metadata`.
Missing keys remain in PostgreSQL. Each topic must fit in driver memory.
