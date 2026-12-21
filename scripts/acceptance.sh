#!/usr/bin/env bash
set -euo pipefail

work=$(mktemp -d)
export ACCEPTANCE_ID=$(date +%s%N)
export COMPOSE_PROJECT_NAME=library-test-$ACCEPTANCE_ID PREFIX=3 DB_PORT=35432 BROKER_PORT=39092
export SPRING_DATASOURCE_URL=jdbc:postgresql://127.0.0.1:35432/library
export DATABASE_URL=postgresql://reviews_runtime:local_reviews_runtime@127.0.0.1:35432/library?schema=reviews
unset COMPOSE_FILE PROJECT VERSION BUNDLE_VERSION
version=0.$ACCEPTANCE_ID.0
next=0.$ACCEPTANCE_ID.1
images=()
cleanup() {
  set +e
  docker compose -f compose.release.yaml --profile '*' down -v --remove-orphans
  docker compose --profile '*' down -v --rmi local
  if (("${#images[@]}")); then docker image rm "${images[@]}"; fi
  rm -rf "$work"
}
git clone --quiet --local . "$work"
cd "$work"
trap cleanup EXIT
echo "Testing $(git rev-parse HEAD) in $COMPOSE_PROJECT_NAME"
make install
sed -i 's/:5432\//:35432\//' contracts/database/jooq.xml
make db-test validate contracts-test contracts-generate pipeline-test
git diff --exit-code contracts/database/v1
test -n "$(find contracts/database/v1/kotlin -name '*.kt' -print -quit)"
echo 'PASS 01-09 11-12 ingestion, replay, SQL, privileges, migrations, generation, compatibility and drift'

nx() { pnpm exec nx "$@" --output-style=static; }
build_image() {
  local tag=backend-$1:$2
  docker build -t "$tag" backend/"$1"
  images+=("$tag")
}
nx run-many -t test build --parallel=1 --projects=backend-catalog,backend-collections,backend-insights,backend-book-finder,frontend-shell,frontend-catalog,frontend-insights,frontend-collections,frontend-book-finder
for module in catalog collections insights book-finder; do build_image "$module" "$version"; done
docker compose --profile '*' down
versions=infrastructure/release/versions.json
python3 - "$versions" "$version" <<'PY'
import json, sys
from pathlib import Path
path = Path(sys.argv[1])
versions = json.loads(path.read_text())
for key in versions:
    if key.startswith("backend-"):
        versions[key] = sys.argv[2]
Path("all.json").write_text(json.dumps(versions))
del versions["backend-reviews"], versions["frontend-reviews"]
path.write_text(json.dumps(versions))
PY
make publish prod-up
mv all.json "$versions"
export COMPOSE_FILE=compose.release.yaml
manifest=.deploy/$COMPOSE_PROJECT_NAME/manifest.json
snapshot() {
  docker inspect --format '{{.Name}} {{.Id}} {{.State.StartedAt}} {{.Config.Image}}' $(docker compose ps -q) | sort
}
snapshot | tee original
stat -c '%i %y %n' dist/frontend/shell/*/entry.js > shell.stat
test ! -d dist/frontend/reviews
mv gradlew gradlew.disabled
nx run-many -t build test --projects=backend-reviews,frontend-reviews --parallel=1
build_image reviews "$version"
for project in backend-reviews frontend-reviews; do
  make publish deploy PROJECT=$project
done
mv gradlew.disabled gradlew
stat -c '%i %y %n' dist/frontend/shell/*/entry.js | diff shell.stat -
snapshot | grep -v backend-reviews | diff original -
cat "$manifest"
echo 'PASS 18-19 Angular and Node onboarding without a shell build or Gradle wrapper'

snapshot | tee baseline
sql() { docker compose exec -T postgres psql -XAt -U postgres -d library -v ON_ERROR_STOP=1 -c "$1"; }
api=http://127.0.0.1:38090/api
consumers() {
  curl -fsS "$api/catalog/books" | grep 'The Moon Archive'
  curl -fsS "$api/book-finder/books/search?q=moon" | grep 'The Moon Archive'
  curl -fsS "$api/collections/collections" | grep 'The Moon Archive'
  curl -fsS "$api/reviews/ratings" | grep 'The Moon Archive'
}
curl -fsS -H 'Content-Type: application/json' -d '{"id":12,"bookId":201,"name":"Moon Shelf"}' "$api/collections/collections"
curl -fsS -H 'Content-Type: application/json' -d '{"book_id":201,"score":4}' "$api/reviews/ratings"
consumers
echo 'ALTER TABLE ingestion.book ADD COLUMN subtitle text;' >database/catalog/sql/V2__subtitle.sql
sql "$(cat database/catalog/sql/V2__subtitle.sql)"
python3 contracts/database/contracts.py generate
sql 'ALTER TABLE ingestion.book DROP COLUMN subtitle'
make publish deploy PROJECT=database-catalog VERSION=$version
python3 contracts/database/contracts.py validate
consumers
snapshot | diff baseline -
echo 'PASS 10 17 nullable migration with unchanged running consumers'

echo 'SELECT 1 / 0;' >database/catalog/sql/V3__failure.sql
make publish PROJECT=database-catalog VERSION=$next
cp "$manifest" before.json
if make deploy PROJECT=database-catalog VERSION=$next >failed.log 2>&1; then exit 1; fi
grep 'division by zero' failed.log
if make deploy PROJECT=backend-collections >blocked.log 2>&1; then exit 1; fi
grep 'failed migration' blocked.log
cmp "$manifest" before.json
snapshot | diff baseline -
make deploy PROJECT=database-catalog VERSION=$version
echo 'PASS 13 failed migration blocked dependent deployment'

stat -c '%i %y %n' {dist,.releases}/frontend/{collections,reviews,shell}/*/entry.js > hosts.stat
sed -i 's/Search by book title/Find a library book/' frontend/book-finder/entry.jsx
file=frontend/book-finder/entry.jsx
test "$(pnpm exec nx show projects --affected --files=$file --json)" = '["frontend-book-finder"]'
nx affected -t build test --files=$file
make publish PROJECT=frontend-book-finder VERSION=$next BUNDLE_VERSION=1.0.1
python3 scripts/browser_acceptance.py "$next"
stat -c '%i %y %n' {dist,.releases}/frontend/{collections,reviews,shell}/*/entry.js | diff hosts.stat -
snapshot | diff baseline -
echo 'PASS 14-15 20-23 selective widget update, both hosts, rollback and error isolation'

sed -i 's/LIMIT 25/LIMIT 24/' backend/book-finder/src/main/kotlin/Application.kt
nx affected -t build test --files=backend/book-finder/src/main/kotlin/Application.kt --parallel=1
build_image book-finder "$next"
make publish deploy PROJECT=backend-book-finder VERSION=$next
for tag in "$next" "$version"; do
  if [[ $tag == "$version" ]]; then make rollback PROJECT=backend-book-finder VERSION=$tag; fi
  snapshot | tee current
  grep "backend-book-finder:$tag$" current
  diff <(grep -v backend-book-finder baseline) <(grep -v backend-book-finder current)
  consumers
done
cmp "$manifest" before.json
cat "$manifest"
echo 'PASS 16 22 independent backend deployment and rollback'
