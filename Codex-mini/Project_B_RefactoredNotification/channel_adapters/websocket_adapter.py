from typing import Dict

from .base import BaseAsyncChannelAdapter, ChannelDeliveryError


class WebSocketAsyncAdapter(BaseAsyncChannelAdapter):
    async def send(
        self,
        notification_id: str,
        payload: Dict[str, Dict],
        metadata: Dict[str, Dict],
        simulation: Dict[str, Dict] = None,
    ) -> None:
        if "text" not in payload and "html" not in payload:
            raise ChannelDeliveryError(
                f"WebSocket payload missing body for {notification_id}"
            )
        await super().send(notification_id, payload, metadata, simulation or {})
