#!/bin/bash
# Start every Mingos microservice. Ctrl-C stops them all.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"

# Detect python executable
if [ -n "${PY:-}" ] && [ -x "$PY" ]; then
  :
elif [ -f "$ROOT/../venv/bin/python" ]; then
  PY="$ROOT/../venv/bin/python"
elif [ -f "$ROOT/../../venv/bin/python" ]; then
  PY="$ROOT/../../venv/bin/python"
elif [ -f "$ROOT/venv/bin/python" ]; then
  PY="$ROOT/venv/bin/python"
elif [ -n "${VIRTUAL_ENV:-}" ] && [ -f "$VIRTUAL_ENV/bin/python" ]; then
  PY="$VIRTUAL_ENV/bin/python"
else
  PY="$(which python3)"
fi
LOG_DIR="$ROOT/.logs"
mkdir -p "$LOG_DIR"

if ! "$PY" - <<'PY'
import MySQLdb
MySQLdb.connect(host='127.0.0.1', user='root', passwd='VAri@1234', port=3306).close()
PY
then
  echo "MySQL is not reachable on 127.0.0.1:3306. Start it with: brew services start mysql"
  exit 1
fi

"$PY" - <<'PY'
import MySQLdb
conn = MySQLdb.connect(host='127.0.0.1', user='root', passwd='VAri@1234', port=3306)
cur = conn.cursor()
for name in ('mingos_menu', 'mingos_inventory', 'mingos_recipe', 'mingos_orders'):
    cur.execute(
        f"CREATE DATABASE IF NOT EXISTS {name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
    )
conn.commit()
conn.close()
PY

migrate() {
  local dir="$1"
  echo "migrate $dir"
  (cd "$ROOT/$dir" && "$PY" manage.py migrate --noinput)
}

migrate menu-service
migrate inventory-service
migrate recipe-service
migrate order-service

echo "seed"
"$PY" "$ROOT/seed_from_monolith.py"

PIDS=()
start() {
  local dir="$1"
  local port="$2"
  echo "start $dir on :$port"
  (cd "$ROOT/$dir" && "$PY" manage.py runserver "127.0.0.1:$port" --noreload) \
    >"$LOG_DIR/$dir.log" 2>&1 &
  PIDS+=($!)
}

cleanup() {
  echo
  echo "stopping services"
  for pid in "${PIDS[@]:-}"; do
    kill "$pid" 2>/dev/null || true
  done
}
trap cleanup EXIT INT TERM

start menu-service 8010
start inventory-service 8011
start recipe-service 8012
start order-service 8013
start analytics-service 8014
start frontend-gateway 8000

echo
echo "Mingos is up at http://127.0.0.1:8000"
echo "Logs: $LOG_DIR"
wait
