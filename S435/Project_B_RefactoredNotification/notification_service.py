import asyncio
import time
import uuid
import json
from queue_engines.inmemory_queue import InMemoryQueue
from message_router import MessageRouter
from deduplicator import Deduplicator
from workers.worker import Worker

class NotificationService:
    def __init__(self, broker=None, router=None, deduper=None, num_workers=4):
        self.broker = broker or InMemoryQueue()
        self.router = router or MessageRouter()
        self.deduper = deduper or Deduplicator()
        self.num_workers = num_workers
        self.workers = []

    async def start(self):
        # start workers
        for _ in range(self.num_workers):
            w = Worker(self.broker, self.router, self.deduper)
            await w.start()
            self.workers.append(w)

    async def shutdown(self):
        # stop workers
        for w in self.workers:
            await w.stop()
        # Save metrics
        try:
            import json, os
            os.makedirs('results', exist_ok=True)
            m = getattr(self.broker, 'metrics', [])
            info = self.broker.info()
            # drain dlq
            dlq_items = []
            if hasattr(self.broker, 'dlq'):
                try:
                    while True:
                        dlq_items.append(self.broker.dlq.get_nowait())
                except Exception:
                    pass
            with open('results/results_post.json', 'w') as f:
                json.dump({'metrics': m, 'info': info, 'dlq_items': dlq_items}, f, indent=2)
        except Exception:
            pass
        await asyncio.sleep(0.1)

    async def enqueue(self, message: dict):
        # validate
        if 'user_id' not in message or 'channel' not in message or 'payload' not in message:
            raise ValueError('Missing required fields')
        notification_id = message.get('notification_id') or f"n_{uuid.uuid4().hex[:8]}"
        message['_meta'] = {
            'notification_id': notification_id,
            'queued_at': time.time(),
            'retries': 0,
            'max_retries': 3
        }
        await self.broker.publish(message)
        return {'status': 'queued', 'notification_id': notification_id}

    async def status(self):
        return {'queues': self.broker.info()}
