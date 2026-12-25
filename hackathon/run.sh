#!/bin/bash
# Run the gate evaluation from a clean checkout. Needs the backend virtual environment (backend/.venv).
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PYTHONPATH="$ROOT/backend:$ROOT/hackathon" "$ROOT/backend/.venv/bin/python" -m gate_eval "$@"
