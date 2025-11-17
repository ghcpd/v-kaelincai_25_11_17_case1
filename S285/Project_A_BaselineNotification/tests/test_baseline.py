import pytest
from fastapi.testclient import TestClient
from ..app import app
import concurrent.futures
import time
import json

client = TestClient(app)

def test_send_email():
    resp = client.post('/notify', json={
        'action': 'send_notification',
        'user_id': 'u1',
        'channel': 'email',
        'payload': {'subject': 'Hi', 'text': 'World'}
    })
    assert resp.status_code == 200
    j = resp.json()
    assert j['status'] == 'delivered'


def test_bad_action():
    resp = client.post('/notify', json={
        'action': 'noop',
        'user_id': 'u1',
        'channel': 'email',
        'payload': {}
    })
    assert resp.status_code == 400


def test_perf_sync_load(tmp_path):
    # Perform simple concurrency to simulate load and measure enqueue latency
    total = 200
    start = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as ex:
        futures = [ex.submit(client.post, '/notify', json={
            'action': 'send_notification', 'user_id': 'u', 'channel': 'email', 'payload': {'text':'x'}})
                   for _ in range(total)]
        results = [f.result() for f in futures]
    elapsed = time.time() - start
    success = sum(1 for r in results if r.status_code == 200)
    out = {'total': total, 'success': success, 'elapsed': elapsed}
    open(tmp_path/'results_pre.json','w').write(json.dumps(out))
    assert success == total
