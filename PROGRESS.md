# Project progress

## Phase 0 — Documentation complete

Established permanent project rules and documented the planned architecture.
All implementation remains pending.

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
