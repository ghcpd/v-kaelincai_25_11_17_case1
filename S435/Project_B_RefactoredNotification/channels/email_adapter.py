import asyncio
import random

class EmailAdapter:
    def __init__(self, latency_range=(0.01, 0.05), fail_rate=0.01):
        self.latency_range = latency_range
        self.fail_rate = fail_rate

    async def send(self, message: dict):
        payload = message.get('payload')
        if not isinstance(payload, dict) or 'subject' not in payload:
            raise ValueError('Invalid email payload')
        await asyncio.sleep(random.uniform(*self.latency_range))
        if random.random() < self.fail_rate:
            raise RuntimeError('Simulated SMTP error')
        return True
