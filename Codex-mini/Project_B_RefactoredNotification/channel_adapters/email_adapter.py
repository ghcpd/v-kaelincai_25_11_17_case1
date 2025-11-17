from typing import Any, Dict

from .base import BaseAsyncChannelAdapter, ChannelDeliveryError


class EmailAsyncAdapter(BaseAsyncChannelAdapter):
    async def send(
        self,
        notification_id: str,
        payload: Dict[str, Any],
        metadata: Dict[str, Any],
        simulation: Dict[str, Any] = None,
    ) -> None:
        if "subject" not in payload:
            raise ChannelDeliveryError(
                f"Email payload missing subject for {notification_id}"
            )
        if "text" not in payload:
            raise ChannelDeliveryError(
                f"Email payload missing text body for {notification_id}"
            )
        await super().send(notification_id, payload, metadata, simulation or {})
