import asyncio
import time

class Worker:
    def __init__(self, broker, router, deduper, name=None, polling=0.001):
        self.broker = broker
        self.router = router
        self.deduper = deduper
        self.task = None
        self.running = False
        self.name = name or f"worker_{id(self)}"
        self.polling = polling

    async def start(self):
        self.running = True
        self.task = asyncio.create_task(self._run())

    async def stop(self):
        self.running = False
        if self.task:
            await self.task

    async def _run(self):
        while self.running:
            try:
                msg = await self.broker.pop()
            except Exception:
                await asyncio.sleep(self.polling)
                continue
            await self._process(msg)

    async def _process(self, msg: dict):
        meta = msg.get('_meta', {})
        nid = meta.get('notification_id')
        if not nid:
            # malformed
            meta['error'] = 'missing_notification_id'
            await self.broker.to_dlq(msg)
            return

        if self.deduper.is_duplicate(nid):
            # idempotent: skip
            return

        try:
            meta['processing_started'] = time.time()
            await self.router.route(msg)
            meta['delivered_at'] = time.time()
            # record metrics
            if hasattr(self.broker, 'metrics'):
                self.broker.metrics.append({
                    'notification_id': nid,
                    'queued_at': meta.get('queued_at'),
                    'processing_started': meta.get('processing_started'),
                    'delivered_at': meta.get('delivered_at'),
                    'retries': meta.get('retries', 0)
                })
        except Exception as e:
            # retry logic
            retries = meta.get('retries', 0) + 1
            meta['retries'] = retries
            meta['last_error'] = str(e)
            if retries > meta.get('max_retries', 3):
                await self.broker.to_dlq(msg)
            else:
                # exponential backoff
                backoff = min(0.05 * (2 ** retries), 1.0)
                await asyncio.sleep(backoff)
                await self.broker.publish(msg)
