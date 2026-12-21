# Project progress

## Completed phases

| Phase | Result and decision |
| --- | --- |
| 0–1 | Public project rules and a technology-first Nx workspace with pnpm and Gradle Kotlin DSL |
| 2–3 | One PostgreSQL database with module ownership, Flyway histories, granted public views and contracts generated from migrated columns |
| 4 | Kafka snapshots and transactional PySpark upserts with full replay |
| 5–6 | Independent Spring APIs and React pages discovered at runtime by an Nginx-served shell |
| 7–8 | Isolated Compose projects, immutable local releases, migration gates and selective CI/CD |
| 9 | Express, Prisma and Angular Reviews integrated without shell changes |
| 10 | Book Finder v1 contract consumed by React and Angular via runtime imports |
| 11 | Repository review and repeatable acceptance suite |

## Acceptance

**23 of 23 passed** on commit `6cfee39` in hosted CI run 7. The
[log excerpts](acceptance.log) preserve timestamps, build results, artifact
versions, digests and the first occurrence of each container identity.
Terminal coloring, repeated snapshots and runner metadata are omitted.

The search API went from `c3e908a4376d` to `f40c5b5db3ce` and back to the
original image in `76b1a626745c`. Shell 1.0.0, Collections 1.1.0 and
Reviews 1.1.0 each loaded once as the widget changed from 1.0.1 to
0.1797893784582784877.1 and back. Consumer build and release timestamps
and file identities matched. The test network and both volumes were removed.

Run `make acceptance` from a committed checkout with the tools in the
[README](README.md). All schema mutations occur in a disposable Compose
project or a schema-only database copy. Test versions have a run-specific
numeric component. The deployment manifest and container snapshots are
printed in the log.

The initial suite passed on `3bcb87b`. A clean run on `f2eb0a8` stopped
at Kotlin plugin resolution before completing acceptance. Added the official
Gradle Plugin Portal as a fallback without changing the pinned version.

| Checks | Observed result |
| --- | --- |
| 1–3 | Kafka supplied two events per topic on both reads. PostgreSQL retained one author, book and metadata row per key. The joined view returned The Moon Archive, Mira Quill, 120 pages and 9.50. |
| 4–7 | Verified all six schema owners, positive view reads, denied cross-module writes and denied runtime DDL. Each of five Flyway histories migrated and validated. |
| 8–9 | Generated jOOQ Kotlin and PySpark definitions from migrated PostgreSQL. Checked generated files and accepted a nullable addition. |
| 10–12 | Added nullable subtitle via Catalog V2. Existing Catalog, Collections, Reviews and search APIs returned the same book. The isolated contract test detected drift, removals, type changes, tighter nullability and required additions. |
| 13 | Catalog V3 failed with division by zero. The dependent Collections deployment failed at the migration gate. Manifest and container snapshots matched. Redeploying V2 cleared the block. |
| 14–17 | Nx selected only the changed widget or API for its build and tests. UI and database changes preserved all running containers. Replacing the search API preserved all unrelated IDs and start times. |
| 18–19 | Published Angular Reviews into the running shell. Built and deployed the Node API with the Gradle wrapper disabled. |
| 20–23 | Both hosts selected the same book in Chromium. They switched widget versions without reload, then reverted. Blocked widget requests produced local errors and Catalog still worked. Backend rollback restored the prior tag and the manifest matched. |

## Review

Shared Gradle configuration replaces four copies of the Spring dependency and
test settings. Removed irrelevant JPA properties from the jOOQ APIs, generated
Prisma commentary and obsolete deployment evidence. The Gradle wrapper JAR
matched the published 8.14.3 SHA-256. A local Gradle check and Book Finder
integration test passed with the shared settings.

Reviewed the tracked tree for personal and internal references, private
addresses, key material and tokens. Removed the account-specific links and
host IP. No private credentials were identified. Local role passwords are
deliberately public fixtures. The review covers the current tree. Earlier
commits and external account settings are outside its scope.

## Limits

- This is a local demonstration. Public development passwords provide no
  production security. CI uses hosted runners. Persistent CD needs separate
  access controls and was not exercised by the acceptance suite.
- A batch must fit in Spark driver memory. Missing records are not deleted.
  Deployment is serialized and an API replacement can interrupt requests.
  Rollback depends on retained artifacts. Applied database migrations are
  never reversed automatically.
- Hosted CI reported that its pinned checkout and Node setup actions target
  the deprecated Node 20 runtime. The runner executed them on Node 24.
- The local verification host had insufficient disk for a second full stack.
  The acceptance run uses a disposable hosted runner. Browser and container
  versions can differ between hosts.
