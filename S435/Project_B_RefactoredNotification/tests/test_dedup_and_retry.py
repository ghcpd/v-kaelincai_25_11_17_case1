import pytest
import asyncio
from deduplicator import Deduplicator
from queue_engines.inmemory_queue import InMemoryQueue
from message_router import MessageRouter
from workers.worker import Worker

class FailingAdapter:
    def __init__(self, fail_times=2):
        self.counter = 0
        self.fail_times = fail_times

    async def send(self, message):
        self.counter += 1
        if self.counter <= self.fail_times:
            raise RuntimeError('simulated fail')
        return True

@pytest.mark.asyncio
async def test_deduplicator():
    d = Deduplicator()
    assert not d.is_duplicate('a')
    assert d.is_duplicate('a')

@pytest.mark.asyncio
async def test_retry_and_dlq(tmp_path):
    broker = InMemoryQueue()
    # inject failing adapter into router
    router = MessageRouter()
    router.channel_map['email'] = FailingAdapter(fail_times=2)
    deduper = Deduplicator()
    w = Worker(broker, router, deduper)
    await w.start()

    msg = {'action':'send_notification','user_id':'u1','channel':'email','payload':{'subject':'hi'}, '_meta':{'notification_id':'n1','queued_at':0,'retries':0,'max_retries':3}}
    await broker.publish(msg)
    # wait until processed
    await asyncio.sleep(1)
    # message should be delivered after retries
    assert broker.dlq.qsize() == 0
    # Now create a message that fails beyond retries
    router.channel_map['email'] = FailingAdapter(fail_times=10)
    msg2 = {'action':'send_notification','user_id':'u1','channel':'email','payload':{'subject':'hi'}, '_meta':{'notification_id':'n2','queued_at':0,'retries':0,'max_retries':2}}
    await broker.publish(msg2)
    await asyncio.sleep(2)
    # message should end up in DLQ
    assert broker.dlq.qsize() == 1

    await w.stop()
