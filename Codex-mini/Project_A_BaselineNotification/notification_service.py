import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


class ChannelSendError(Exception):
    """Raised when a channel adapter fails to deliver a notification."""


class BaseChannelAdapter:
    def __init__(self, name: str):
        self.name = name

    def send(
        self,
        payload: Dict[str, Any],
        metadata: Dict[str, Any],
        simulation: Optional[Dict[str, Any]] = None,
    ) -> None:
        delay_ms = simulation.get("delay_ms", 0) if simulation else 0
        failure = simulation.get("fail", False) if simulation else False
        if delay_ms:
            time.sleep(delay_ms / 1000.0)
        if failure:
            raise ChannelSendError(
                f"{self.name} channel failed with simulation payload {simulation}"
            )


class EmailChannelAdapter(BaseChannelAdapter):
    def __init__(self):
        super().__init__("email")


class SMSChannelAdapter(BaseChannelAdapter):
    def __init__(self):
        super().__init__("sms")


class WebSocketChannelAdapter(BaseChannelAdapter):
    def __init__(self):
        super().__init__("websocket")


@dataclass
class NotificationRecord:
    notification_id: str
    action: str
    user_id: str
    channel: str
    payload: Dict[str, Any]
    metadata: Dict[str, Any]
    timestamp: float


class BaselineNotificationController:
    def __init__(self, adapters: Optional[Dict[str, BaseChannelAdapter]] = None):
        self.adapters = adapters or {
            "email": EmailChannelAdapter(),
            "sms": SMSChannelAdapter(),
            "websocket": WebSocketChannelAdapter(),
        }
        self.store: List[NotificationRecord] = []
        self.channel_events: List[str] = []

    def dispatch(self, request: Dict[str, Any]) -> Dict[str, Any]:
        start_time = time.time()
        validated = self._validate_request(request)
        notification_id = validated["notification_id"]
        channel = validated["channel"]
        payload = validated["payload"]
        metadata = validated["metadata"]
        simulation = validated["simulation"]

        record = NotificationRecord(
            notification_id=notification_id,
            action=validated["action"],
            user_id=validated["user_id"],
            channel=channel,
            payload=payload,
            metadata=metadata,
            timestamp=start_time,
        )
        self.store.append(record)

        adapter = self.adapters.get(channel)
        if not adapter:
            raise ValueError(f"Unknown channel {channel}")

        try:
            adapter.send(payload, metadata, simulation)
            self.channel_events.append(
                f"{channel}:{notification_id}:{int((time.time() - start_time) * 1000)}ms"
            )
        except ChannelSendError as exc:
            self.channel_events.append(f"error:{channel}:{exc}")
            raise

        return {"status": "queued", "notification_id": notification_id}

    def _validate_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        instructions = ["action", "user_id", "channel", "payload"]
        for key in instructions:
            if key not in request:
                raise ValueError(f"Missing required key {key}")
        payload = request["payload"]
        if not isinstance(payload, dict):
            raise ValueError("Payload must be an object")

        return {
            "action": request["action"],
            "user_id": request["user_id"],
            "channel": request["channel"],
            "payload": payload,
            "notification_id": request.get("notification_id", f"notification_{int(time.time() * 1000)}"),
            "metadata": request.get("metadata", {}),
            "simulation": request.get("simulation", {}).get(request["channel"]),
        }

    def recent_events(self) -> List[str]:
        return self.channel_events[-50:]
