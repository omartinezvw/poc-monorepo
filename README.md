# Open Modular Platform

A fictional digital library demonstrates independent releases in one Nx
workspace. Everything runs locally with synthetic data. No cloud account
is required.

| Module | UI | API | Owned PostgreSQL schemas | Reads from other modules |
| --- | --- | --- | --- | --- |
| Catalog | React | Kotlin, jOOQ · 8181 | catalog, ingestion | — |
| Collections | React | Kotlin, JPA · 8182 | collections | catalog.book_v1 |
| Insights | React | Kotlin, JPA · 8183 | insights | collections.collection_v1 |
| Reviews | Angular | TypeScript, Express, Prisma · 8184 | reviews | catalog.book_v1 |
| Book Finder | React widget | Kotlin, jOOQ · 8185 | book_finder | catalog.book_v1 |

## Run the acceptance suite

Use Linux, Bash, Make, Git, Docker Compose v2, Node 24, pnpm 11.25.0,
JDK 21, Python 3.10+ and Chrome or Chromium. Allow space for Spark and
five API images. Use a Python virtual environment for browser tests.

```sh
python3 -m pip install playwright==1.56.0
make acceptance 2>&1 | tee acceptance.log
```

The suite tests **committed HEAD** in a temporary clone with a new Compose
project, volumes and image tags. It uses ports 35432, 39092, 38090 and
38181–38185. Run one suite at a time. It removes test resources on exit.
GitHub Actions also runs it on manual CI dispatch and changes to the suite.
See [results and limitations](PROGRESS.md) and [project rules](AGENTS.md).

## Develop locally

```sh
make install
make migrate validate db-test
make contracts-generate contracts-validate
make produce ingest
pnpm exec nx run-many -t build --projects='frontend-*'
make dev-up
```

Start the desired APIs in separate terminals. For Spring Boot use
`./gradlew :backend:catalog:bootRun` with the module name from the table
in lowercase and hyphenated. For Reviews use the local runtime account.

```sh
export DATABASE_URL='postgresql://reviews_runtime:local_reviews_runtime@127.0.0.1:5432/library?schema=reviews'
pnpm exec nx run backend-reviews:build
pnpm --dir backend/reviews start
```

Open [the shell](http://localhost:8090). Nginx serves versioned bundles
and proxies `/api/<module>/`. The shell discovers pages in
[modules.json](frontend/runtime/modules.json). In Collections and Reviews,
**Find a book** opens the same [v1 widget](contracts/book-finder/v1/index.d.ts).
Each open resolves the current URL. The widget owns search and cleanup.
Only load trusted code on this origin.

## Data and contracts

Flyway migrates the `library` database separately from API startup.
Each module has its own history, owner and non-DDL runtime login.
Use `pnpm exec nx run db-catalog:migrate` for one module. Book Finder
has no business tables. All passwords are public local test defaults.

PostgreSQL drives [JSON and PySpark contracts](contracts/database/v1/)
and local Kotlin generation. Run `make contracts-compatibility` before
regeneration and `make contracts-test` for negative cases. Refresh Reviews
with `pnpm exec nx run backend-reviews:introspect` after Flyway changes.

After the daily snapshot is published, `make ingest` reads all retained
Kafka events for author, book and book-metadata. PySpark validates and
upserts each topic independently. Replays retain one row per key. No offsets
are saved and absent records are retained. The demo producer appends samples.

## Releases

`make ci BASE=<commit>` tests and builds affected projects using Nx.
Database checks use disposable PostgreSQL on 15432 and Kafka on 19092
when needed. API calls and runtime widget discovery create no consumer
build edges. Changing a shared contract can select multiple projects.

For a fresh PROD-SIM, complete the DEV steps and build the APIs below.
The [initial versions](infrastructure/release/versions.json) must match
the local bundles and images.

```sh
pnpm exec nx run-many -t build --projects='backend-*' --parallel=1
for module in catalog collections insights reviews; do
  docker build -t backend-$module:1.0.0 backend/$module
done
docker build -t backend-book-finder:1.0.1 backend/book-finder
make publish
make prod-up
make prod-status
```

PROD-SIM persists on [28090](http://localhost:28090) with PostgreSQL
on 25432 and APIs on 28181–28185. `make integration` checks the same
releases in an ephemeral stack on 18090. Keep the local Docker images,
`.releases/` and `.deploy/library-prod/manifest.json` for rollback.

Run `make cd BASE=<deployed-commit>` once, then `make cd` from clean commits.
CD repeats CI, publishes immutable versions and applies migrations first.
Flyway validation and live schema checks gate dependent deployments.
For a single prepared artifact use `make publish PROJECT=frontend-book-finder
VERSION=1.0.2`, then `make deploy` with the same arguments. Use
`make rollback PROJECT=frontend-book-finder VERSION=1.0.1` for a retained
UI or substitute a backend project. Database fixes move forward.

Public PRs run only on disposable hosted runners. CD is manual on protected
main. Restrict the dedicated prod-sim runner group to the exact CD workflow
on main and require deployment approval. Leave it disconnected if those
restrictions are unavailable. Never run untrusted code on the deployment host.
