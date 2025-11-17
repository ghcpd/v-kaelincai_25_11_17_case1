#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"
echo "Installing dependencies for refactored project..."
./setup.sh
echo "Running refactored unit tests..."
pytest tests/unit_tests.py
echo "Running refactored integration harness..."
python tests/integration.py
