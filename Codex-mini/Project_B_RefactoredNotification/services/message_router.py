from typing import Any

try:
    from channel_adapters.email_adapter import EmailAsyncAdapter
    from channel_adapters.sms_adapter import SMSAsyncAdapter
    from channel_adapters.websocket_adapter import WebSocketAsyncAdapter
except ImportError:
    from Project_B_RefactoredNotification.channel_adapters.email_adapter import (
        EmailAsyncAdapter,
    )
    from Project_B_RefactoredNotification.channel_adapters.sms_adapter import (
        SMSAsyncAdapter,
    )
    from Project_B_RefactoredNotification.channel_adapters.websocket_adapter import (
        WebSocketAsyncAdapter,
    )


class MessageRouter:
    def __init__(self, logger=None):
        self.logger = logger or (lambda entry: None)
        self.adapters = {
            "email": EmailAsyncAdapter("email", logger=self.logger),
            "sms": SMSAsyncAdapter("sms", logger=self.logger),
            "websocket": WebSocketAsyncAdapter("websocket", logger=self.logger),
        }

    async def route(self, message: Any) -> None:
        adapter = self.adapters.get(message.channel)
        if not adapter:
            self.logger(f"router:no-adapter:{message.channel}")
            raise ValueError(f"No adapter registered for channel {message.channel}")
        await adapter.send(
            message.notification_id,
            message.payload,
            message.metadata,
            message.simulation,
        )
