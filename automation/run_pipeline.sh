#!/usr/bin/env bash
set -euo pipefail

PLAYERS="${PLAYERS:-800}"
DAYS="${DAYS:-90}"
SEED="${SEED:-42}"
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$PROJECT_ROOT"
python -m venv .venv
./.venv/bin/python -m pip install --upgrade pip
./.venv/bin/python -m pip install -e .
./.venv/bin/python -m gameops_analytics run --players "$PLAYERS" --days "$DAYS" --seed "$SEED"
