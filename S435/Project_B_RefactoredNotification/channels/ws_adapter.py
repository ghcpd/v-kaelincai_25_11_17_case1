import asyncio

class WSAdapter:
    def __init__(self, latency_range=(0.001, 0.003), fail_rate=0.001):
        self.latency_range = latency_range
        self.fail_rate = fail_rate

    async def send(self, message: dict):
        payload = message.get('payload')
        if not isinstance(payload, dict):
            raise ValueError('Invalid websocket payload')
        await asyncio.sleep(0.001)
        return True
