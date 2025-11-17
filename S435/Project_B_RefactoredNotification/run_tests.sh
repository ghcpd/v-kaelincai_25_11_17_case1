#!/usr/bin/env bash
set -e
# start server in background
uvicorn app:app --host 127.0.0.1 --port 8001 > logs/server.log 2>&1 &
PID=$!
sleep 1
# run tests (unit + integration)
pytest -q --disable-warnings --maxfail=1 tests/ | tee results/test_results.txt
# run performance integration script
python -u tests/test_integration.py | tee results/load_results.txt
# copy server log
cp logs/server.log logs/log_post.txt || true
# shutdown server
kill $PID
