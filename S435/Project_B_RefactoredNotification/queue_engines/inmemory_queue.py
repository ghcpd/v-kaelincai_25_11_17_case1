import asyncio
import time

class InMemoryQueue:
    def __init__(self):
        self.queue = asyncio.Queue()
        self.dlq = asyncio.Queue()
        self.metrics = []

    async def publish(self, message: dict):
        message['_meta']['queued_at'] = time.time()
        await self.queue.put(message)

    async def pop(self):
        msg = await self.queue.get()
        return msg

    async def ack(self, message: dict):
        # For in-memory queue, ack is implicit
        pass

    async def to_dlq(self, message: dict):
        await self.dlq.put(message)

    def info(self):
        return {
            'depth': self.queue.qsize(),
            'dlq_depth': self.dlq.qsize()
        }
