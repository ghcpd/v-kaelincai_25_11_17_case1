#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

./setup.sh
source .venv/bin/activate

echo "[Baseline] Running unit tests..."
pytest -q

echo "[Baseline] Running scenario harness..."
python tests/run_tests.py

echo "[Baseline] Logs saved to logs/log_pre.txt"
echo "[Baseline] Results saved to results/results_pre.json"
