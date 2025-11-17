#!/usr/bin/env bash
set -e
# start server in background
uvicorn app:app --host 127.0.0.1 --port 8000 > logs/server.log 2>&1 &
PID=$!
sleep 1
# run pytest
pytest -q --disable-warnings --maxfail=1 tests/ | tee results/test_results.txt
# run load test
python tests/load_test.py | tee results/load_results.txt
# copy server log
cp logs/server.log logs/log_pre.txt || true
# shutdown server
kill $PID
