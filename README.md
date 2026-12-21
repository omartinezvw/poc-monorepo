# open-modular-platform

A polyglot monorepo for a fictional digital library using synthetic data.
Only the workspace foundation is implemented.

## Verify the workspace

Use Node.js 24, pnpm 11.25.0, JDK 21 and Make in a POSIX shell.
The first run downloads dependencies and Gradle 8.14.3. No cloud account or environment file is required.

```sh
make install
pnpm exec nx show projects
make check
```

Nx lists one project, `open-modular-platform`. Its `check` target calls
`./gradlew check` using the root Kotlin DSL build. There are no application tests yet.

pnpm discovers packages under `frontend/*` and `backend/*`.
The other directories reserve space for database changes, data pipelines,
contracts, local infrastructure, scripts and workflows.

See the [project rules](AGENTS.md) and [architecture and progress](PROGRESS.md).
