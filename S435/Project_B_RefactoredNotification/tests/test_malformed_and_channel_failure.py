import pytest
import asyncio
from queue_engines.inmemory_queue import InMemoryQueue
from message_router import MessageRouter
from deduplicator import Deduplicator
from workers.worker import Worker

@pytest.mark.asyncio
async def test_malformed_missing_channel():
    broker = InMemoryQueue()
    router = MessageRouter()
    deduper = Deduplicator()
    w = Worker(broker, router, deduper)
    await w.start()

    # missing channel
    msg = {'action':'send_notification','user_id':'u1','payload':{'text':'no channel'},'_meta':{'notification_id':'n_bad','queued_at':0,'retries':0,'max_retries':1}}
    await broker.publish(msg)
    await asyncio.sleep(0.2)
    # check DLQ
    assert broker.dlq.qsize() == 1
    await w.stop()

@pytest.mark.asyncio
async def test_channel_failure_and_retry():
    broker = InMemoryQueue()
    # inject an adapter that will always fail
    class AlwaysFailAdapter:
        async def send(self, message):
            raise RuntimeError('always fail')
    router = MessageRouter()
    router.channel_map['email'] = AlwaysFailAdapter()
    deduper = Deduplicator()
    w = Worker(broker, router, deduper)
    await w.start()

    msg = {'action':'send_notification','user_id':'u1','channel':'email','payload':{'subject':'x'},'_meta':{'notification_id':'n_fail','queued_at':0,'retries':0,'max_retries':2}}
    await broker.publish(msg)
    await asyncio.sleep(1.5)
    # After retries, should be in DLQ
    assert broker.dlq.qsize() == 1
    await w.stop()
