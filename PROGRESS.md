# Project progress

## Phase 0 — Documentation complete

Established permanent project rules and documented the planned architecture.

### Architectural decisions

- Use Nx to orchestrate a polyglot monorepo. Organize projects by technology under
  `backend/`, `frontend/`, `database/`, `data-pipelines/`, `contracts/` and `infrastructure/`.
- Use a React shell with independently deployable microfrontends that support direct navigation and embedding.
- Share one PostgreSQL database. Each functional module owns its schema and runs its own Flyway migrations.
- Generate database contracts automatically.
- Use Kafka and PySpark for data ingestion.
- Limit CI/CD to affected projects and run local infrastructure with Docker Compose.

### Planned modules

| Module | Frontend | Backend | Data access |
| --- | --- | --- | --- |
| Catalog | React | Kotlin, Spring Boot | jOOQ |
| Collections | React | Kotlin, Spring Boot | JPA |
| Insights | React | Kotlin, Spring Boot | JPA |
| Reviews | Angular | Node.js, Express | Prisma |
| Book Finder | Embeddable React microfrontend | Kotlin, Spring Boot | jOOQ |

### Executed tests

- Verified that the Git index contains exactly the three requested Markdown files.
- Checked relative documentation links and confirmed all five planned modules are listed.
- Ran `git diff --cached --check` for whitespace errors.

### Known limitations

No application, build, migration, ingestion or deployment functionality exists yet.
There are no runtime tests to execute.

## Phase 1 — Monorepo foundation

### Architectural decisions

- Pin pnpm 11.25.0 and Nx 24.1.1. Commit the lockfile and allow only the Nx install script.
- Use one root Nx target to run the Gradle 8.14.3 wrapper with the Kotlin DSL base plugin.
- Disable the Nx daemon because project discovery stalled with it enabled in the verification environment.
- Track empty technology directories with placeholders until each has content.

### Executed tests

- Ran `make install` with the frozen lockfile and verified that `pnpm exec nx show projects` listed only the root project.
- Ran `make check` and confirmed Nx invoked `./gradlew check` successfully.
- Checked staged changes with `git diff --cached --check`.

### Known limitations

Java could not resolve the Gradle distribution host in the verification environment.
The wrapper used the official ZIP downloaded with curl and verified against its SHA-256 checksum.
The check validates build configuration only. No applications, services or CI workflows exist yet.

## Phase 2 — Local PostgreSQL

### Architectural decisions

- Use PostgreSQL 17.6 Alpine and Flyway 11.13.2 Alpine in Docker Compose.
  Initialize roles and schema ownership once on a fresh volume.
- Catalog owns ingestion and catalog. Collections and Insights each own one schema.
  Each migration role manages its own Flyway history. Runtime grants exclude DDL and history tables.
- Grant Collections read access to catalog.book_v1 and Insights read access to
  collections.collection_v1. Keep cross-module IDs independent of migration order.
- Run uncached Nx targets serially in Make to limit local disk usage.

### Known limitations

The verification host's Docker storage driver exhausted disk space with the original
image layers. A temporary Compose override used a single-layer copy of the official
Flyway Alpine filesystem with the same CLI version. The repository uses the original
image. Local passwords are public and unsuitable for shared environments.

### Executed tests

- Passed `docker compose config -q` and started PostgreSQL on a fresh volume.
- Passed `make db-test validate` with the temporary image override. All three Nx
  migration and validation targets succeeded. Each history had one successful V1
  entry installed by the corresponding migration role.
- Verified schema owners, runtime writes to owned tables, both granted reads,
  denied direct reads and cross-module writes, and rejected runtime DDL.
  Confirmed rollback left no synthetic rows in book, collection or snapshot.

## Phase 3 — Database contracts

### Architectural decisions

- Read PostgreSQL column metadata through Compose and psql. Exclude Flyway histories.
  Track v1 JSON and Spark definitions for five tables and two views.
- Generate local Kotlin sources from catalog and ingestion with jOOQ 3.19.24
  using catalog_runtime. Keep generated Kotlin out of Git.
- Separate backward compatibility from strict drift validation. Block incompatible
  overwrites of the saved contract. Run all four Nx targets without caching.

### Executed tests

- Passed Make targets contracts-test, contracts-generate, contracts-compatibility,
  contracts-validate and check. Repeated jOOQ generation changed zero files.
- On a disposable schema-only copy, accepted a nullable addition while reporting
  drift. Detected a removal, type change, tightened nullability and required
  addition without a default. Allowed a defaulted addition. Verified cleanup.
- Imported all seven StructTypes with pyspark-client 4.0.1 and checked decimal
  precision, scale and nullability. Compiled the 14 Kotlin files with Kotlin 2.0.21.

### Known limitations

Drift covers column metadata and Spark definitions. It does not check constraints,
indexes, grants, view bodies or Kotlin files. View nullability follows PostgreSQL
metadata. Unsupported Spark types stop generation. Run checks before refreshing
artifacts and use a database containing only reviewed Flyway changes.

## Phase 4 — Daily Catalog ingestion

### Architectural decisions

- Use Kafka Native 4.0.1 in single-node KRaft mode and PySpark 4.0.1 batch reads.
  Treat each topic as a complete daily publication. Keep no consumption state.
- Cast and validate against the generated v1 schemas. Process independent topics
  in foreign-key order and upsert through catalog_runtime in one transaction.
- Assume the upstream publisher handles daily clearing. The demo appends samples.
  Upserts preserve rows absent from the latest publication.

### Executed tests

- Started Kafka and PostgreSQL in Compose. Published synthetic JSON and verified
  converted values in all three tables and the Catalog view.
- Passed test_ingest.py with duplicate publications and two full reads of the
  same topics. Each table retained one row. Rejected a missing author name.
- Ran ingest.py --topic book and read five messages. Validated Compose configuration,
  inspected Nx targets and dry-ran the three Make commands.

### Known limitations

The Spark image exceeded available disk space. Tests ran PySpark on the host
with the same connector jars. The Docker build and containerized Spark commands
remain unverified. PySpark emitted socket ResourceWarnings during collection.
Each topic must fit in driver memory and remain stable during the import.

## Phase 5 — Independent Kotlin APIs

### Architectural decisions

- Use Kotlin 2.1.21 and Spring Boot 3.5.7 with separate Gradle subprojects,
  executable JARs, runtime settings, Dockerfiles and uncached Nx build/test targets.
  Keep the root check independent of PostgreSQL by selecting the root Gradle task.
- Catalog compiles generated jOOQ sources and reads catalog.book_v1.
  Collections and Insights use Spring Data JPA with schema validation.
  Each API uses its own runtime role and disables Flyway at startup.
- Collections accepts caller-supplied bigint IDs because the table has no ID default.
  Its insert checks the Catalog view. Insights counts snapshots and reports the
  most recent timestamp for each collection visible in collections.collection_v1.

### Executed tests

- Built each executable JAR through Nx. Passed five Spring Boot integration tests
  against PostgreSQL covering runtime roles, health, listing, a book without
  metadata and rejection of an unknown book.
- Started each JAR alone on ports 8181 through 8183 and verified HTTP health.
  Read the imported book, created a collection (201), retried its ID (409),
  checked the joined title and verified a snapshot count and timestamp.
  Removed the temporary collection and snapshot.

### Known limitations

- Catalog compilation needs the migrated database for jOOQ generation.
  Integration tests require the migrated schemas. All three applications
  were exercised as JARs. Docker image builds were not tested.

## Phase 6 — React shell and microfrontends

### Architectural decisions

- Build the shell and three read-only screens independently with React 19.2.4
  and esbuild 0.25.12. Use native ES module imports and a DOM mount/unmount
  contract. Bundling React per module avoids shared dependency negotiation.
- Discover pages and persistent widgets from external JSON. Use one Nginx
  instance for versioned bundles, the runtime files and same-origin API proxies.

### Executed tests

- Passed frozen installation and all four Nx build and test targets. Tested
  navigation, widget exclusion, cleanup and backend rendering with jsdom.
- Exercised all three APIs through Nginx in Chromium. Verified a persistent
  widget with a temporary catalog response at a 390px viewport. Removed test data.
- Built and tested only Catalog 1.0.1, switched the JSON entry and confirmed
  Chromium fetched the new version without restarting Nginx. SHA-256 hashes
  and modification times of all 1.0.0 artifacts stayed unchanged.

### Known limitations

Every bundle includes React. Catalog updates take effect on reload.
The rootless Docker host used API_HOST_IP=10.0.2.2 during verification.
The three screens list data. Collection creation remains an API operation.

## Phase 7 — Isolated local deployments

### Architectural decisions

- Keep DEV on its original Compose project. CI and PROD-SIM share a release
  definition with distinct project names, networks, port ranges and volumes.
  CI removes its resources on exit. PROD-SIM keeps state across starts.
- Publish local snapshots with SHA-256 receipts and record Docker image IDs.
  Deploy prebuilt images only. Keep the active JSON manifest and runtime
  catalog outside application source. Run ingestion separately from deployment.
- Check Flyway histories and PostgreSQL column contracts before dependent
  releases. Remember failed migrations until a successful database redeployment.
  Replace just the selected backend or switch the selected frontend URL.

### Executed tests

- Ran DEV, CI and PROD-SIM simultaneously. Verified separate PostgreSQL ports,
  volumes and networks, all API health and list responses, module entry URLs,
  database permission tests and CI teardown. Repeated prod-up without changing
  the active application containers. Checked all production bind mounts.
- Deployed Catalog, Collections and Insights. Updated Collections UI from
  1.0.0 to 1.0.1 and back without restarting any service. Updated Catalog API
  from 1.0.0 to 1.0.1 and back. Only its container changed, from 8be59bf7f8a8
  to 64fe4e1a3ff5 and then af4bfbbef863. Verified the original image ID returned.
  Compared IDs and start times across all steps. See [deployment evidence](infrastructure/release/evidence.json).
- Rejected changed bytes under an existing frontend version. A deliberately
  failing Catalog migration rolled back and blocked Collections deployment.
  An extra test column blocked Catalog deployment. Removed both probes and
  successfully redeployed the original migration and API.
- Published synthetic Kafka events and ran the packaged Spark job in PROD-SIM.
  Verified one event per topic and read The Moon Archive through Nginx after
  restarting the deployment workflow.

### Known limitations

- Local release storage is required for rollback. Commands are serialized by
  the operator. Backend replacement can interrupt requests to that backend.
  The job runs on demand. CI exercises the APIs and database without Kafka.
- The verification host uses Docker VFS on a small disk. Tests used locally
  assembled single-layer images with the existing JARs, a reduced Java 21
  runtime, PostgreSQL 17.6 without JIT, Flyway 11.13.2, Kafka and Spark 4.0.1.
  The first compact ingestion image lacked jdk.incubator.vector. Version 1.0.1
  corrected it. The standard Dockerfile builds were not verified on this host.

## Phase 8 — Selective CI and CD

- Added `make ci` and `make cd` and two Actions workflows. Nx build dependencies
  are separate from HTTP and SQL runtime access. CI compares the migrated
  database to the base revision as well as current contract files. CD uses
  the existing release store, migration gates, smoke checks and manifest.
  The prebuilt ephemeral stack remains available as `make integration`.
- Ran Catalog-only CI. All three Flyway projects migrated and validated,
  grants passed, jOOQ connected on 15432 and Catalog tests and bootJar passed.
  No frontend was selected. A shared frontend test edit built and tested all
  four frontend projects with zero deployment candidates.
- Injected a failing Insights V2 migration (division by zero). CD stopped
  before publication, preserved the manifest and removed the temporary
  database, volume and network. Removed the test migration.
- Independently published and served Collections and shell 1.0.8, then rolled
  both back to 1.0.0. Verified the original manifest and unchanged start times
  and container IDs for web 3ed791e66d21, PostgreSQL 5f8ebf42c4d6, Kafka
  e3441ffc00ee, Catalog af4bfbbef863, Collections a767bc01a1df and Insights
  830cbac084d6. Parsed both workflows and checked runner and trigger settings.

- [GitHub Actions CI run 1](https://github.com/omartinezvw/poc-monorepo/actions/runs/50910849029)
  passed on push bb8a5a5. Hosted Ubuntu installed the toolchain and Nx
  successfully ran applicable tests and builds for all three backends and
  catalog-pipeline, including the Spark image build and ingestion test.

### Known limitations

- The combined Spark and backend run exhausted local Docker VFS disk space.
  After moving Gradle caches, the targeted runs above passed. Automated backend
  image publication remains unverified in this phase.
- Public PR event handling, runner group restrictions,
  environment approvals and persistent runner execution require GitHub-side
  verification. No deployment runner was provisioned. Releases are local
  and serialized. A later component failure preserves earlier successful
  deployments. Backend recovery uses explicit rollback.

## Phase 9 — Reviews

Recorded the active manifest and full container IDs and start times before
deployment. All existing entries and start times matched afterward.

| Module | Database | Backend | Frontend | Backend container before and after |
| --- | --- | --- | --- | --- |
| Catalog | 1.0.0 | 1.0.0 | 1.0.1 | af4bfbbef863 |
| Collections | 1.0.0 | 1.0.0 | 1.0.0 | a767bc01a1df |
| Insights | 1.0.0 | 1.0.0 | 1.0.0 | 830cbac084d6 |
| Reviews | 1.0.0 | 1.0.0 | 1.0.0 | new 3867a3fdd7cd |

Shell 1.0.0, ingestion 1.0.1, Nginx 3ed791e66d21, PostgreSQL 5f8ebf42c4d6
and Kafka e3441ffc00ee were retained. Nginx reloaded its routes in place.

- Applied and validated Reviews V1 independently on persistent PostgreSQL.
  Verified reviews_migration ownership, separate history, runtime grants,
  forbidden DDL and direct ingestion access. Regenerated and validated contracts.
- Introspected rating with Prisma db pull. Express uses the generated client
  for writes and parameterized reads through catalog.book_v1. No Prisma DDL.
- Nx built and tested only the two Reviews applications locally. Deployment
  ran with Java, Gradle, npm and pnpm blocked on PATH. No guard was invoked.
  The affected plan selected only the three Reviews releases.
- Verified health, 400 for an invalid score and 404 for an unknown book.
  Headless Chromium detected Angular 21.0.6 inside the unchanged React shell,
  rated The Moon Archive 4/5, navigated to Catalog and back and confirmed
  persisted ratings. Two synthetic ratings were saved during verification.

### Known limitations

- The Prisma native engine download returned HTTP 403 here. Local db pull
  used the Prisma JavaScript schema engine with temporary PostgreSQL metadata
  mappings for name and char. Restored the adapter before generating and
  testing the client. Normal introspection requires the Prisma CLI engine.
- Docker VFS disk limits required a single-layer local image with Node
  24.22.3, its runtime libraries and the compiled bundle. The standard
  Node Alpine Dockerfile was not built locally.

## Phase 10 — Book Finder

- Added an independent Kotlin, Spring Boot and jOOQ API on 8185 with bound
  title search through catalog.book_v1. Flyway V1 grants schema usage.
  book_finder contains only its history. Tested read access, denied writes,
  denied DDL and denied ingestion access with database/test.sql.
- Registered the React widget with contract v1. Collections and Reviews
  moved from 1.0.0 to 1.1.0 for the initial integration. The shell stayed
  at 1.0.0 without source changes or a rebuild. A shared loader opens the
  catalog entry on demand. The shell's automatic widget mount is inert.
- Ran Gradle tests and bootJar for both backend versions, Nx builds and
  tests for the three affected frontends, then only frontend-book-finder
  for 1.0.1. Nx selected just the finder for each implementation-only change.
- In Chromium tested close, selection, literal SQL-like text, mixed-case
  matches and creation of Moonlit Shelves. Blocked widget requests on both
  versions and verified both hosts displayed an error and retained navigation.
- In one open browser session both hosts picked up the changed placeholder
  on 1.0.1, reverted to 1.0.0 and returned to 1.0.1. Each consumer script
  loaded once. Build and release file identities and timestamps were unchanged.
  No container changed during frontend deployments.
- Backend IDs changed independently from 13f43e468039 (1.0.0) to 7cb986d7dbd0
  (1.0.1), d3a1b1716d57 (rollback) and 17446d575791 (1.0.1 restored).
  Every version returned The Moon Archive with ID "201". All seven previous
  PROD-SIM containers retained their Phase 9 IDs. Final finder versions are
  database 1.0.0, backend 1.0.1 and frontend 1.0.1.

### Known limitations

- Local Docker VFS space required packaging both JARs with the existing
  compact Java 21 runtime. The standard Dockerfile was not built locally.
  Temporary build dependencies were moved to memory and the three original
  host-side DEV JVMs were restarted with identical JARs. All three returned
  UP. Reinstall dependencies and rebuild after a temporary workspace reset.
- The widget runs trusted same-origin code. Shadow DOM isolates styles.
  Browser deployment checks used a local Chromium session outside CI.
