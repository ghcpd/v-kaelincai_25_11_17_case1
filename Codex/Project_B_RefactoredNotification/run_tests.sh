#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

./setup.sh
source .venv/bin/activate

echo "[Refactored] Running unit tests..."
pytest -q

echo "[Refactored] Running scenario harness..."
python tests/run_tests.py

echo "[Refactored] Logs saved to logs/log_post.txt"
echo "[Refactored] Results saved to results/results_post.json"
