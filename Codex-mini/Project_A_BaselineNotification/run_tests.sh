#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"
echo "Installing dependencies for baseline project..."
./setup.sh
echo "Running baseline unit tests..."
pytest tests/unit_tests.py
echo "Running baseline integration test harness..."
python tests/integration.py
