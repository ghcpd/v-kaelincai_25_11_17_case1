import asyncio
import pytest
from ..service import NotificationService
import time
import json

@pytest.mark.asyncio
async def test_dedup_and_retry():
    svc = NotificationService(consumer_count=1, retry_limit=2)
    # Start consumer
    task = asyncio.create_task(svc.start_consumers())

    # Enqueue duplicate
    m = {'notification_id': 'n1', 'user_id': 'u1', 'channel': 'email', 'payload': {'text': 'hello'}}
    await svc.enqueue(m)
    # duplicate attempt
    dup = await svc.enqueue(m)
    assert dup is False

    # Wait for processing
    await asyncio.sleep(0.1)
    assert len(svc.dlq) == 0
    # Clean up
    task.cancel()

@pytest.mark.asyncio
async def test_dlq_on_failure(monkeypatch):
    svc = NotificationService(consumer_count=1, retry_limit=1)

    async def failing_send(user_id, payload):
        raise RuntimeError('fail')
    # Patch adapter
    svc.adapters['email'].send = failing_send
    task = asyncio.create_task(svc.start_consumers())
    await svc.enqueue({'notification_id': 'n2', 'user_id': 'u2', 'channel': 'email', 'payload': {}})
    await asyncio.sleep(0.2)
    assert len(svc.dlq) == 1
    task.cancel()

@pytest.mark.asyncio
async def test_perf_async_load(tmp_path):
    svc = NotificationService(consumer_count=4)
    task = asyncio.create_task(svc.start_consumers())

    start = time.time()
    total = 500
    for i in range(total):
        await svc.enqueue({'notification_id': f'p{i}', 'user_id': f'u{i%10}', 'channel': 'email', 'payload': {'text': 'x'}})
    await svc.queue.join()
    elapsed = time.time() - start
    out = {'total': total, 'elapsed': elapsed}
    open(tmp_path/'results_post.json','w').write(json.dumps(out))
    assert elapsed < 5.0
    task.cancel()
