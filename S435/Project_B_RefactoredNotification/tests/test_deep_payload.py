import pytest
import asyncio
from queue_engines.inmemory_queue import InMemoryQueue
from message_router import MessageRouter
from deduplicator import Deduplicator
from workers.worker import Worker

@pytest.mark.asyncio
async def test_deep_nested_payload():
    broker = InMemoryQueue()
    router = MessageRouter()
    deduper = Deduplicator()
    w = Worker(broker, router, deduper)
    await w.start()

    deep_payload = {"a": {"b": {"c": {"d": {"e": {"f": "deep"}}}}}}
    msg = {'action':'send_notification','user_id':'u1','channel':'email','payload':{'subject':'deep','text':str(deep_payload)},'_meta':{'notification_id':'n_deep','queued_at':0,'retries':0,'max_retries':2}}
    await broker.publish(msg)
    await asyncio.sleep(0.5)
    assert len(broker.metrics) >= 1
    await w.stop()
