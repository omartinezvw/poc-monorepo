# open-modular-platform

A fictional digital library with synthetic data. Nx orchestrates a Gradle Kotlin DSL
build and five independent Flyway projects. pnpm discovers packages under
`frontend/*` and `backend/*`. Four Spring Boot APIs and an Express API share PostgreSQL.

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
| db-reviews | reviews | catalog.book_v1 |
| db-book-finder | book_finder | catalog.book_v1 |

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

## Kotlin APIs

Run `make migrate` before building Catalog or testing and starting any API.
Each backend uses its own runtime account and starts independently. Flyway is
disabled at startup. Hibernate validates the Collections and Insights mappings.
Catalog generates jOOQ sources from the migrated database during compilation.

| Nx project | Port | Routes | Data source |
| --- | --- | --- | --- |
| backend-catalog | 8181 | GET /books | catalog.book_v1 |
| backend-collections | 8182 | GET and POST /collections | collections.collection and catalog.book_v1 |
| backend-insights | 8183 | GET /statistics | insights.snapshot and collections.collection_v1 |

Replace `catalog` with `collections` or `insights` to build, test and run one API.

```sh
pnpm exec nx run backend-catalog:build
pnpm exec nx run backend-catalog:test
java -jar backend/catalog/build/libs/catalog.jar
```

All APIs expose `GET /actuator/health`. Override defaults with `SERVER_PORT`,
`SPRING_DATASOURCE_URL`, `SPRING_DATASOURCE_USERNAME` and `SPRING_DATASOURCE_PASSWORD`.
To run a built JAR in Docker on the default Compose network:

```sh
docker build -t library-catalog backend/catalog
docker run --rm --network open-modular-platform_default -p 127.0.0.1:8181:8181 \
  -e SPRING_DATASOURCE_URL=jdbc:postgresql://postgres:5432/library library-catalog
```

After importing the sample book, create a collection with a caller-supplied ID:

```sh
curl -i localhost:8182/collections -H 'Content-Type: application/json' \
  -d '{"id":301,"name":"Moon Shelf","bookId":201}'
```

Creation returns 201, or 409 for a duplicate ID or unknown book.
Statistics include each collection's snapshot count and latest timestamp.
Collections without snapshots return zero and a null timestamp.

## Reviews

After `make migrate`, use the Reviews runtime account to introspect PostgreSQL.
Flyway owns all DDL. Keep the introspected schema in Git. Repeat the pull
after changing ratings. Client generation only needs the saved schema.

```sh
export DATABASE_URL='postgresql://reviews_runtime:local_reviews_runtime@127.0.0.1:5432/library?schema=reviews'
pnpm exec nx run backend-reviews:introspect
pnpm exec nx run backend-reviews:test
pnpm exec nx run frontend-reviews:test
pnpm --dir backend/reviews start
```

The Express API listens on 8184. Use `GET /health`, `GET /ratings` and
`POST /ratings` with `{"book_id":"201","score":4}` for an existing book.
Scores range from 1 to 5. IDs are returned as strings to preserve bigint
precision. The API reads titles through Catalog's public view.
Angular selects a book through Book Finder and uses `/api/reviews/ratings`.

For an existing PROD-SIM, build only the two Reviews targets above, then
run the following from the root with an unused version.

```sh
export VERSION=1.0.0
docker build -t backend-reviews:$VERSION backend/reviews
for project in database-reviews backend-reviews frontend-reviews; do
  make publish PROJECT=$project && make deploy PROJECT=$project || break
done
```

The database release provisions roles and grants on existing installations.
Nginx reloads its proxy configuration in place. The frontend release carries
its own catalog entry. Reload http://localhost:28090/#/reviews to discover it.

## Book Finder

From Collections or Reviews choose **Find a book**. Search by title, select
a book or close the picker. Collections can create a named collection with
the selection. Reviews can save a score. Each host keeps its own form.

The [v1 contract](contracts/book-finder/v1/index.d.ts) passes a string ID and
title to `onSelect`. The [loader](contracts/book-finder/v1/open.js) reads
`/modules.json` on every open, checks the widget type and contract version,
then imports the versioned URL. The React widget owns search and renders in
a shadow root. Its returned cleanup cancels work and removes the root.
A shell mount without callbacks renders nothing. A missing widget shows a
local error and leaves navigation available.

After `make migrate`, start the API with `./gradlew :backend:book-finder:bootRun`.
Try `GET http://localhost:8185/books/search?q=moon` or `GET /actuator/health`.
jOOQ binds a literal case-insensitive substring and returns up to 25 matches
from `catalog.book_v1`. The schema holds only its Flyway history.

```sh
pnpm exec nx run backend-book-finder:test
pnpm exec nx run frontend-book-finder:test
pnpm exec nx show projects --affected --files=frontend/book-finder/entry.jsx
```

For a compatible update, bump only the widget package version and DEV entry
URL, build the widget and publish it with the matching version. The deployed
catalog updates automatically. Each rollback requires a retained release.

```sh
make publish PROJECT=frontend-book-finder VERSION=1.0.1
make deploy PROJECT=frontend-book-finder VERSION=1.0.1
make rollback PROJECT=frontend-book-finder VERSION=1.0.0
make rollback PROJECT=backend-book-finder VERSION=1.0.0
```

## Frontends

Start the five APIs on the host. From the repository root run:

```sh
make install
pnpm exec nx run-many -t build --projects='frontend-*'
pnpm exec nx run-many -t test --projects='frontend-*'
docker compose up -d web
```

Open http://localhost:8090. One Nginx serves the shell, runtime catalog and
versioned artifacts and proxies API requests to the host. If rootless Docker
cannot reach the host gateway, set `API_HOST_IP` to a host address reachable
from the container before starting web.

The shell fetches [modules.json](frontend/runtime/modules.json) on page load.
Only `page` entries get hash links such as `#/catalog`. A `widget` needs no
route and stays mounted below the active page. Contract version 1 requires
synchronous `mount(element)` and `unmount(element)` exports. Only publish trusted
entries because imported code runs in the shell's origin.

Native dynamic imports keep deployment independent without Module Federation
configuration or a shared runtime. Each bundle includes its own framework. Reviews uses Angular 21.
To publish Catalog locally, bump its package version, run
`pnpm exec nx run frontend-catalog:test` (which builds first), then change only
its entry URL in the runtime catalog. Nginx serves `dist/frontend/<id>/<version>/`
under `/artifacts/`. Reload to discover the change. Restore the previous URL
to roll back while the earlier artifact is available.

## Local environments

| Environment | Compose project | PostgreSQL | APIs | Nginx | Lifetime |
| --- | --- | --- | --- | --- | --- |
| DEV | open-modular-platform | 5432 | 8181–8185 | 8090 | Local development |
| CI | library-ci | 15432 | 18181–18185 | 18090 | One test run |
| PROD-SIM | library-prod | 25432 | 28181–28185 | 28090 | Persistent |

Each project owns its network and data volumes. DEV runs the APIs on the
host as described above. `make dev-up` starts DEV PostgreSQL and Nginx.
The integration stack and PROD-SIM use prebuilt images and read-only release artifacts.
Run one deployment or CI command at a time.

### Prepare releases

With DEV migrated, build and publish once from the repository root.
Use the [version list](infrastructure/release/versions.json) for the initial tags.

```sh
pnpm exec nx run-many -t build --projects='backend-*,frontend-*' --parallel=1
for module in catalog collections insights reviews; do
  docker build -t backend-$module:1.0.0 backend/$module
done
docker build -t backend-book-finder:1.0.1 backend/book-finder
make publish
make integration
make prod-up
make prod-status
```

`make integration` starts a fresh stack, checks health, API and module responses and runs
the database permission tests. It removes its containers, network and
volumes on exit. PROD-SIM serves http://localhost:28090. The first start
applies each database release separately. Later starts reuse
`.deploy/library-prod/manifest.json` and validate existing databases.

### Deploy one component

`make publish` snapshots versioned bundles, migration files and contracts,
and records local Docker image IDs in `.releases/`. Changed content requires
a new version. Keep old images and release files for rollback. To publish
a new build, use `make publish PROJECT=backend-catalog VERSION=1.0.1` after
building that image tag, or specify the frontend package version after building it.

```sh
make deploy PROJECT=backend-catalog
make deploy PROJECT=frontend-collections
make deploy PROJECT=database-catalog
make rollback PROJECT=frontend-collections VERSION=1.0.0
make rollback PROJECT=backend-catalog VERSION=1.0.0
```

An explicit `VERSION` overrides the version list. Frontend deployment switches
the external catalog on reload. Backend deployment targets just one service.
Flyway validation and column checks gate dependent deployments. A failed
migration blocks them until a successful database redeployment. Database
changes require forward fixes. Rollback never runs down migrations.

### Optional Catalog job

Build and publish the job separately. Deployment selects its image without
starting a batch. Kafka starts on demand inside the PROD-SIM network.

```sh
docker build -t library-spark:4.0.1 data-pipelines/catalog
docker build -f infrastructure/release/ingestion.Dockerfile -t ingestion-catalog:1.0.1 .
make publish PROJECT=ingestion-catalog
make deploy PROJECT=ingestion-catalog
make prod-produce
make prod-ingest
```

## Selective CI and CD

After `make install`, run `make ci` or `make ci BASE=origin/main`. The default
range includes the last commit and working tree. Nx computes affected projects
from the changed paths and dependency graph. Run one check at a time.

- **Build** — Catalog generates jOOQ from db-catalog. Spark packages generated
  schemas. Shared Gradle and frontend files select their respective builds.
- **Runtime** — HTTP calls, public views and dynamic discovery create no Nx
  rebuild edges. Changing an API alone leaves its frontend untouched.
- **Contract validation** — Database consumers and migration changes start
  disposable PostgreSQL on 15432. CI migrates all schemas, tests grants,
  validates Flyway, compares live columns with the base commit and checked-in
  contracts, then regenerates them. Pipeline tests also start Kafka on 19092.
- **Deployment** — After the initial `make prod-up`, run `make cd BASE=<deployed-commit>`
  once, then `make cd`. CD repeats CI, excludes test-only changes, publishes
  immutable local releases, applies migrations first and validates each
  component's required histories and live schemas. Smoke checks precede
  manifest updates. A successful clean run saves the Git revision for next time.

Versions default to `0.0.<decimal value of the first 13 commit hex digits>`.
For a local working-tree trial supply a fresh `VERSION=x.y.z`. Trials leave
the saved revision unchanged. Roll back individual components as described above.

### GitHub Actions safety

CI runs on disposable GitHub-hosted Ubuntu runners for pull requests and main
pushes. CD is manual on protected main only. It requires the existing PROD-SIM
checkout, local tools and Docker state on a dedicated runner. Restrict its
**runner group** to `omartinezvw/poc-monorepo/.github/workflows/cd.yml@refs/heads/main`
and protect the `prod-sim` environment with main-only deployments and approval.
Never expose this runner to general repository jobs. If workflow-level runner
restrictions are unavailable, leave the group disconnected and use local CD
from reviewed commits. Never run public PR code on the deployment host.
