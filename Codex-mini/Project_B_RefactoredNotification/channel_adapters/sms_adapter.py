from typing import Dict

from .base import BaseAsyncChannelAdapter, ChannelDeliveryError


class SMSAsyncAdapter(BaseAsyncChannelAdapter):
    async def send(
        self,
        notification_id: str,
        payload: Dict[str, Dict],
        metadata: Dict[str, Dict],
        simulation: Dict[str, Dict] = None,
    ) -> None:
        if "text" not in payload:
            raise ChannelDeliveryError(
                f"SMS payload missing text for {notification_id}"
            )
        await super().send(notification_id, payload, metadata, simulation or {})
