# PowerShell script to run tests for Project B
Start-Process uvicorn -ArgumentList 'app:app --host 127.0.0.1 --port 8001' -NoNewWindow -PassThru | Out-Null
Start-Sleep -Seconds 1
pytest -q --disable-warnings --maxfail=1 tests/ | Tee-Object -FilePath results/test_results.txt
python tests/test_integration.py | Tee-Object -FilePath results/load_results.txt
Stop-Process -Name uvicorn -ErrorAction SilentlyContinue
