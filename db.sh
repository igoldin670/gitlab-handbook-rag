#!/usr/bin/env bash
# Start or stop the project's own Postgres: ./db.sh start | stop | status
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$PWD/.venv/bin:$PATH"

case "${1:-}" in
  start)
    # No password: initdb makes .pg readable only by you, and there is no network port.
    [ -d .pg ] || initdb -D .pg -U rag -A trust >/dev/null
    pg_ctl -D .pg status >/dev/null ||
      pg_ctl -D .pg -w -l .pg/server.log -o "-k '$PWD/.pg' -c listen_addresses=''" start
    psql -q -h "$PWD/.pg" -U rag -d postgres -c "SET client_min_messages = warning; CREATE EXTENSION IF NOT EXISTS vector"
    ;;
  stop) pg_ctl -D .pg stop ;;
  status) pg_ctl -D .pg status ;;
  *) echo "usage: ./db.sh start | stop | status" >&2; exit 1 ;;
esac
