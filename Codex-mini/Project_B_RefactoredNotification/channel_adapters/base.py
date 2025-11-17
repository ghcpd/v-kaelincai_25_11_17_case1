import asyncio
from typing import Any, Callable, Dict, Optional


class ChannelDeliveryError(Exception):
    """Raised when an async channel adapter cannot deliver a notification."""


class BaseAsyncChannelAdapter:
    def __init__(self, name: str, logger: Optional[Callable[[str], None]] = None):
        self.name = name
        self.logger = logger or (lambda message: None)

    async def send(
        self,
        notification_id: str,
        payload: Dict[str, Any],
        metadata: Dict[str, Any],
        simulation: Optional[Dict[str, Any]] = None,
    ) -> None:
        simulation = simulation or {}
        delay_ms = simulation.get("delay_ms", 0)
        if delay_ms:
            await asyncio.sleep(delay_ms / 1000.0)
        if simulation.get("fail", False):
            raise ChannelDeliveryError(
                f"{self.name} failed for {notification_id} with {simulation}"
            )
        self.logger(f"{self.name}:{notification_id}:delivered")
