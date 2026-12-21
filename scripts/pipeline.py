import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, "contracts/database")
from contracts import incompatible, inspect


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def run(*args, **env):
    subprocess.run(args, check=True, env={**os.environ, **env})


cd = sys.argv[1] == "cd"
revision = Path(".deploy/library-prod/revision")
base = os.getenv("BASE") or (revision.read_text() if cd and revision.exists() else "HEAD^")
files = set(output("git", "diff", "--name-only", "--no-renames", base).splitlines())
files.update(output("git", "ls-files", "--others", "--exclude-standard").splitlines())
nx = ["pnpm", "exec", "nx"]


def affected(paths):
    if not paths:
        return set()
    result = output(*nx, "show", "projects", "--affected", "--files=" + ",".join(sorted(paths)), "--json")
    projects = set(json.loads(result)) - {"open-modular-platform"}
    if paths & {"build.gradle.kts", "settings.gradle.kts", "gradlew"} or any(f.startswith("gradle/") for f in paths):
        projects.update("backend-" + p.parent.name for p in Path("backend").glob("*/project.json"))
    if "contracts/database/jooq.xml" in paths:
        projects.add("backend-catalog")
    shared = paths & {"frontend/build.mjs", "frontend/test.mjs", "package.json", "pnpm-lock.yaml"}
    if shared or "frontend/screen.jsx" in paths:
        projects.update("frontend-" + p.parent.name for p in Path("frontend").glob("*/package.json")
                        if shared or p.parent.name != "shell")
    if any(f.startswith("frontend/runtime/") for f in paths):
        projects.add("frontend-shell")
    if "infrastructure/release/ingestion.Dockerfile" in paths:
        projects.add("catalog-pipeline")
    return projects


projects = affected(files)
needs_db = any(not p.startswith("frontend-") for p in projects) or bool(
    files & {"compose.yaml", "database/test.sql", "infrastructure/local/init.sql"})
inputs = {f for f in files if "/src/test/" not in f and not f.endswith(
    ("project.json", "test.mjs", "test_ingest.py", "test_contracts.py", ".md"))}
deployable = projects.copy() if inputs == files else affected(inputs)
deployable.discard("database-contracts")
if not any(f.startswith("data-pipelines/") for f in inputs) and not inputs & {
        "contracts/database/v1/schemas.py", "infrastructure/release/ingestion.Dockerfile"}:
    deployable.discard("catalog-pipeline")
candidates = [p.replace("db-", "database-").replace("catalog-pipeline", "ingestion-catalog")
              for p in sorted(deployable)]
print("Affected:", sorted(projects), "Deployment candidates:", candidates, flush=True)


def check():
    if needs_db:
        os.environ.update(COMPOSE_PROJECT_NAME="library-check", DB_PORT="15432", BROKER_PORT="19092",
                          SPRING_DATASOURCE_URL="jdbc:postgresql://127.0.0.1:15432/library")
        run("make", "db-test", "validate")
        old = json.loads(output("git", "show", base + ":contracts/database/v1/contract.json"))
        errors = list(incompatible(old, inspect("library")))
        if errors:
            raise SystemExit("\n".join(errors))
        for action in ("validate", "generate"):
            run("python3", "contracts/database/contracts.py", action)
        config = Path("build/jooq-ci.xml")
        config.parent.mkdir(exist_ok=True)
        config.write_text(Path("contracts/database/jooq.xml").read_text().replace(":5432/", ":15432/"))
        os.environ["JOOQ_CONFIG"] = str(config.resolve())
    if projects:
        run(*nx, "run-many", "-t", "test", "build", "--parallel=1", "--output-style=static",
            "--projects=" + ",".join(sorted(projects)))


try:
    check()
finally:
    if needs_db:
        run("docker", "compose", "--profile", "*", "down", "-v")


def release():
    if not (revision.parent / "manifest.json").exists():
        raise SystemExit("Initialize PROD-SIM with make prod-up first")
    head = output("git", "rev-parse", "HEAD")
    dirty = output("git", "status", "--porcelain")
    version = os.getenv("VERSION") or f"0.0.{int(head[:13], 16)}"
    if dirty and not os.getenv("VERSION"):
        raise SystemExit("Commit changes or supply an explicit VERSION for a local trial")
    if not all(part.isdecimal() for part in version.split(".")) or version.count(".") != 2:
        raise SystemExit("Expected a numeric major.minor.patch version")
    for key in candidates:
        kind, module = key.split("-")
        env = dict(PROJECT=key, VERSION=version)
        if kind == "frontend":
            env["BUNDLE_VERSION"] = json.loads(Path(f"frontend/{module}/package.json").read_text())["version"]
        if kind in ("backend", "ingestion"):
            tag = f"{key}:{version}"
            if not Path(f".releases/{kind}/{module}/{version}").exists():
                if output("docker", "image", "ls", "-q", tag):
                    raise SystemExit(f"Refusing to overwrite {tag}")
                if kind == "backend":
                    run("docker", "build", "-t", tag, f"backend/{module}")
                else:
                    run("docker", "build", "-t", "library-spark:4.0.1", "data-pipelines/catalog")
                    run("docker", "build", "-t", tag, "-f", "infrastructure/release/ingestion.Dockerfile", ".")
        run("make", "publish", **env)
    for key in sorted(candidates, key=lambda k: not k.startswith("database-")):
        run("make", "deploy", PROJECT=key, VERSION=version)
    if not dirty:
        revision.write_text(head)


if cd:
    release()
