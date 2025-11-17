import asyncio
import random

class BaseAdapter:
    async def send(self, user_id, payload):
        raise NotImplementedError

class EmailAdapter(BaseAdapter):
    async def send(self, user_id, payload):
        # simulate latency and random transient failure
        await asyncio.sleep(0.01)
        if random.random() < 0.02:
            raise RuntimeError('SMTP timeout')
        return {'status': 'sent', 'channel': 'email'}

class SMSAdapter(BaseAdapter):
    async def send(self, user_id, payload):
        await asyncio.sleep(0.005)
        if random.random() < 0.01:
            raise RuntimeError('SMS provider error')
        return {'status': 'sent', 'channel': 'sms'}

class WSAdapter(BaseAdapter):
    async def send(self, user_id, payload):
        await asyncio.sleep(0.002)
        return {'status': 'sent', 'channel': 'websocket'}
