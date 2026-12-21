import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

sys.path.insert(0, "contracts/database")
from contracts import QUERY, sql

os.umask(0o022)
action = sys.argv[1]
defaults = json.loads(Path("infrastructure/release/versions.json").read_text())
project = os.getenv("PROJECT", "")
version = os.getenv("VERSION") or defaults.get(project)
ci = action == "ci"
name = "library-ci" if ci else "library-prod"
prefix = "1" if ci else "2"
if os.getenv("ACCEPTANCE_ID"):
    name, prefix = "library-test-" + os.environ["ACCEPTANCE_ID"], "3"
os.environ.update(COMPOSE_PROJECT_NAME=name, COMPOSE_FILE="compose.release.yaml", PREFIX=prefix)
store = Path(".releases")
state = Path(".deploy") / name
runtime = state / "runtime"
manifest = state / "manifest.json"
active = json.loads(manifest.read_text()) if manifest.exists() and not ci else {}
ports = {"catalog": 8181, "collections": 8182, "insights": 8183, "reviews": 8184, "book-finder": 8185}
routes = {"catalog": "books", "collections": "collections", "insights": "statistics",
          "reviews": "ratings", "book-finder": "books/search?q=example"}
dependencies = {"catalog": ["catalog"], "collections": ["catalog", "collections"],
                "insights": ["collections", "insights"], "reviews": ["catalog", "reviews"], "book-finder": ["catalog", "book-finder"], "shell": []}


def compose(*args, **kwargs):
    subprocess.run(["docker", "compose", *args], check=True, **kwargs)


def write(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(data)
    tmp.replace(path)


def image_id(tag):
    return subprocess.check_output(["docker", "image", "inspect", "-f", "{{.Id}}", tag], text=True).strip()


def artifact(key, v):
    if key not in defaults or not re.fullmatch(r"\d+\.\d+\.\d+", v or ""):
        raise SystemExit(f"Unknown project or invalid version: {key} {v}")
    kind, module = key.split("-", 1)
    return store / kind / module / v


def digest(path):
    h = hashlib.sha256()
    for f in sorted(path.rglob("*")):
        if f.is_file():
            h.update(str(f.relative_to(path)).encode() + b"\0" + hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


def owned(module):
    return [module, "ingestion"] if module == "catalog" else [module.replace("-", "_")]


def publish(key, v):
    dest = artifact(key, v)
    kind, module = key.split("-", 1)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=store) as tmp:
        folder = Path(tmp)
        if kind == "frontend":
            src = Path("dist/frontend") / module / os.getenv("BUNDLE_VERSION", v)
            shutil.copyfile(src / "entry.js", folder / "entry.js")
            if module in ("reviews", "book-finder"):
                entries = json.loads(Path("frontend/runtime/modules.json").read_text())
                item = next(e for e in entries if e["id"] == module)
                (folder / "module.json").write_text(json.dumps(item))
            if module == "shell":
                shutil.copyfile(src / "entry.css", folder / "entry.css")
                for file in ("index.html", "modules.json"):
                    shutil.copyfile(Path("frontend/runtime") / file, folder / file)
        elif kind == "database":
            src = Path("database") / module
            if (src / "bootstrap.sql").exists():
                shutil.copyfile(src / "bootstrap.sql", folder / "bootstrap.sql")
            shutil.copyfile(src / "flyway.conf", folder / "flyway.conf")
            shutil.copytree(src / "sql", folder / "sql", copy_function=shutil.copyfile)
            tables = json.loads(Path("contracts/database/v1/contract.json").read_text())["tables"]
            contract = {k: c for k, c in tables.items() if k.split(".")[0] in owned(module)}
            (folder / "contract.json").write_text(json.dumps(contract))
        else:
            (folder / "image").write_text(image_id(f"{key}:{v}"))
        checksum = digest(folder)
        receipt = Path(f"{dest}.sha256")
        if dest.exists():
            if checksum != receipt.read_text() or checksum != digest(dest):
                raise SystemExit(f"Immutable release already exists: {key} {v}")
        else:
            folder.chmod(0o755)
            folder.rename(dest)
            receipt.write_text(checksum)
    print("Published", key, v, checksum)


def verify(key, v):
    path = artifact(key, v)
    if not path.is_dir() or digest(path) != Path(f"{path}.sha256").read_text():
        raise SystemExit(f"Missing or modified release: {key} {v}")
    if (path / "image").exists():
        tag = f"{key}:{v}"
        if image_id(tag) != (path / "image").read_text():
            raise SystemExit(f"Image changed: {tag}")
        os.environ[key.upper().replace("-", "_")] = tag
    return path


def database(module, v, migrate=False):
    key = "database-" + module
    path = verify(key, v)
    blocked = state / (key + ".blocked")
    if migrate:
        blocked.touch()
        if (path / "bootstrap.sql").exists():
            sql("library", (path / "bootstrap.sql").read_text())
    elif blocked.exists():
        raise SystemExit(f"Redeploy {key} after its failed migration")
    compose("run", "--rm", "-v", f"{path.resolve()}:/release:ro", "flyway",
            *(["migrate"] if migrate else []), "validate")
    if module == "book-finder":
        check = """SELECT pg_get_userbyid(nspowner) = 'book_finder_migration'
            AND has_schema_privilege('book_finder_runtime', oid, 'USAGE')
            AND has_table_privilege('book_finder_runtime', 'catalog.book_v1', 'SELECT')
            AND NOT EXISTS (SELECT FROM information_schema.tables
                WHERE table_schema = 'book_finder' AND table_name <> 'flyway_schema_history')
            FROM pg_namespace WHERE nspname = 'book_finder'"""
        if sql("library", check).strip() != "t":
            raise SystemExit("Book Finder schema or grants have drifted")
    actual = {}
    for line in sql("library", QUERY).splitlines():
        column = json.loads(line)
        relation = column.pop("relation")
        if relation.split(".")[0] in owned(module):
            actual.setdefault(relation, []).append(column)
    if actual != json.loads((path / "contract.json").read_text()):
        raise SystemExit(f"Schema drift in {module}")
    blocked.unlink(missing_ok=True)


def frontend():
    shell = verify("frontend-shell", active["frontend-shell"])
    entries = json.loads((shell / "modules.json").read_text())
    extensions = ("reviews", "book-finder")
    entries = [item for item in entries if item["id"] not in extensions]
    for module in extensions:
        key = "frontend-" + module
        if key in active:
            folder = verify(key, active[key])
            entries.append(json.loads((folder / "module.json").read_text()))
    for item in entries:
        key = "frontend-" + item["id"]
        v = active[key]
        verify(key, v)
        item["entry"] = f"/artifacts/{item['id']}/{v}/entry.js"
    html = re.sub(r"/artifacts/shell/[^/]+/", f"/artifacts/shell/{shell.name}/",
                  (shell / "index.html").read_text())
    write(runtime / "modules.json", json.dumps(entries, indent=2))
    write(runtime / "index.html", html)


def ready(port, route):
    for _ in range(60):
        try:
            with urlopen(f"http://127.0.0.1:{prefix}{port}/{route}", timeout=3) as response:
                return json.load(response)
        except OSError:
            time.sleep(1)
    raise SystemExit(f"Not ready: {port}/{route}")


def deploy(key, v, initial=False):
    verify(key, v)
    kind, module = key.split("-", 1)
    if kind == "database":
        database(module, v, migrate=True)
    elif not initial:
        for dep in dependencies[module]:
            database(dep, active["database-" + dep])
    if kind == "backend":
        compose("up", "-d", "--no-deps", "--no-build", key)
        if module in ("reviews", "book-finder") and not initial:
            compose("exec", "-T", "web", "nginx", "-s", "reload")
        ready(ports[module], "health" if module == "reviews" else "actuator/health")
        ready(ports[module], routes[module])
    if kind == "ingestion":
        compose("run", "--rm", "--no-deps", key, "-c", "import schemas, pyspark, psycopg2")
    active[key] = v
    if kind == "frontend" and not initial:
        frontend()
        route = f"/artifacts/{module}/{v}/entry.js"
        try:
            if module != "shell" and not any(e["entry"] == route for e in ready(8090, "modules.json")):
                raise SystemExit("Module missing from runtime catalog")
            with urlopen(f"http://127.0.0.1:{prefix}8090" + route, timeout=5) as response:
                if response.read() != (artifact(key, v) / "entry.js").read_bytes():
                    raise SystemExit("Unexpected frontend bundle")
        except (Exception, SystemExit):
            active.update(json.loads(manifest.read_text()))
            frontend()
            raise
    write(manifest, json.dumps(active, indent=2) + "\n")


def up():
    if not (store / "init.sql").is_file():
        raise SystemExit("Run make publish first")
    runtime.mkdir(parents=True, exist_ok=True)
    compose("up", "-d", "--wait", "postgres")
    for module in ports:
        key = "database-" + module
        if key in active:
            database(module, active[key])
        else:
            deploy(key, defaults[key])
    for key, default in defaults.items():
        if key.startswith(("backend-", "frontend-")):
            deploy(key, active.get(key, default), initial=True)
    frontend()
    compose("up", "-d", "--no-deps", "web")
    for module, route in routes.items():
        if "backend-" + module in active:
            ready(8090, f"api/{module}/{route}")
    for entry in ready(8090, "modules.json"):
        with urlopen(f"http://127.0.0.1:{prefix}8090" + entry["entry"], timeout=5) as response:
            if response.headers.get_content_type() != "application/javascript":
                raise SystemExit("Invalid module entry")


if action == "publish":
    store.mkdir(exist_ok=True)
    init = store / "init.sql"
    if not init.exists():
        shutil.copyfile("infrastructure/local/init.sql", init)
    for key, v in ([(project, version)] if project else defaults.items()):
        if project or key != "ingestion-catalog":
            publish(key, v)
elif action == "ci":
    try:
        up()
        with open("database/test.sql") as tests:
            compose("exec", "-T", "postgres", "psql", "-X", "-v", "ON_ERROR_STOP=1",
                    "-U", "postgres", "library", stdin=tests)
    finally:
        compose("--profile", "jobs", "down", "-v")
        if state.exists():
            shutil.rmtree(state)
elif action == "prod-up":
    up()
elif action in ("prod-produce", "prod-ingest"):
    key = "ingestion-catalog"
    if key not in active:
        raise SystemExit("Deploy ingestion-catalog first")
    verify(key, active[key])
    database("catalog", active["database-catalog"])
    compose("up", "-d", "kafka")
    script = "producer" if action == "prod-produce" else "ingest"
    compose("run", "--rm", "--no-deps", key, f"/pipeline/{script}.py")
elif action == "prod-status":
    print(json.dumps(active, indent=2), flush=True)
    compose("ps", "--no-trunc")
elif action in ("deploy", "rollback"):
    if action == "rollback" and (not project.startswith(("frontend-", "backend-")) or not os.getenv("VERSION")):
        raise SystemExit("Rollback requires frontend or backend PROJECT and VERSION")
    if not manifest.exists():
        raise SystemExit("Run make prod-up first")
    deploy(project, version)
