#!/usr/bin/env bash
# Usage: ./run.sh --demo   |   ./run.sh orders.csv --notify
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"
export PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}"
exec "$PYTHON" -m client_workflow "$@"
