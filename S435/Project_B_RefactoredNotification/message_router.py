from channels.email_adapter import EmailAdapter
from channels.sms_adapter import SMSAdapter
from channels.ws_adapter import WSAdapter

class MessageRouter:
    def __init__(self, channel_map=None):
        self.channel_map = channel_map or {
            'email': EmailAdapter(),
            'sms': SMSAdapter(),
            'websocket': WSAdapter(),
            'ws': WSAdapter(),
        }

    async def route(self, message: dict):
        channel = message.get('channel')
        adapter = self.channel_map.get(channel)
        if not adapter:
            raise ValueError('Unsupported channel')
        return await adapter.send(message)
