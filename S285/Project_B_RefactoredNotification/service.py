import asyncio
import time
from collections import defaultdict
from .adapters import EmailAdapter, SMSAdapter, WSAdapter

class NotificationService:
    def __init__(self, consumer_count=4, retry_limit=3):
        self.queue = asyncio.Queue()
        self.dlq = []
        self.dedup_set = set()
        self.adapters = {
            'email': EmailAdapter(),
            'sms': SMSAdapter(),
            'websocket': WSAdapter()
        }
        self.retry_limit = retry_limit
        self.consumer_count = consumer_count

    async def enqueue(self, message):
        # dedup
        nid = message.get('notification_id')
        if nid in self.dedup_set:
            return False
        self.dedup_set.add(nid)
        await self.queue.put({'msg': message, 'retries': 0})
        return True

    async def start_consumers(self):
        tasks = [asyncio.create_task(self.consumer_loop(i)) for i in range(self.consumer_count)]
        await asyncio.gather(*tasks)

    async def consumer_loop(self, idx):
        while True:
            item = await self.queue.get()
            msg = item['msg']
            try:
                await self.route_and_send(msg)
            except Exception as e:
                retries = item['retries'] + 1
                if retries > self.retry_limit:
                    self.dlq.append((msg, str(e)))
                else:
                    # exponential backoff
                    await asyncio.sleep(0.01 * (2 ** retries))
                    await self.queue.put({'msg': msg, 'retries': retries})
            finally:
                self.queue.task_done()

    async def route_and_send(self, msg):
        ch = msg.get('channel')
        adapter = self.adapters.get(ch)
        if not adapter:
            raise ValueError('Unknown channel')
        await adapter.send(msg['user_id'], msg['payload'])
