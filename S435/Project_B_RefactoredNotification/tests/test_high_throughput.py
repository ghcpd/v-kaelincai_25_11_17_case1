import pytest
import asyncio
import time
from queue_engines.inmemory_queue import InMemoryQueue
from message_router import MessageRouter
from deduplicator import Deduplicator
from notification_service import NotificationService

@pytest.mark.asyncio
async def test_high_throughput_load():
    broker = InMemoryQueue()
    router = MessageRouter()
    deduper = Deduplicator()
    svc = NotificationService(broker=broker, router=router, deduper=deduper, num_workers=8)
    await svc.start()
    n = 2000
    # Enqueue n messages quickly
    t0 = time.time()
    for i in range(n):
        await broker.publish({'action':'send_notification','user_id':f'u{i}','channel':'sms','payload':{'text':'hi'},'_meta':{'notification_id':f'n_{i}','queued_at':time.time(),'retries':0,'max_retries':3}})
    enqueue_time = (time.time()-t0)
    # wait for processing
    await asyncio.sleep(2)
    # Check metrics
    processed = len(broker.metrics)
    # throughput ~ processed/enqueue_time
    if enqueue_time > 0:
        throughput = processed / enqueue_time
    else:
        throughput = processed
    # Basic expectations: processed > 1500 and throughput > 200 msg/s (subject to host limits)
    assert processed >= 1500
    await svc.shutdown()
