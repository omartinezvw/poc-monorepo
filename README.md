# open-modular-platform

An architecture proof of concept for a fictional digital library using synthetic data.

## Current state

This repository contains the [project rules](AGENTS.md) and [architecture decisions and progress](PROGRESS.md).
There are no applications, dependencies or infrastructure to run yet.

## Planned architecture

Nx will orchestrate a polyglot monorepo. A React shell will host independently deployable microfrontends.
Each module will own its schema and Flyway migrations in a shared PostgreSQL database.
Docker Compose will provide local infrastructure without a cloud account.
