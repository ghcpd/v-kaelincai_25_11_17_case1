import time
import uuid
from channels.email_adapter import send_email
from channels.sms_adapter import send_sms
from channels.ws_adapter import send_ws

# Simple in-memory DB
DB = []


def send_notification(message: dict):
    # Validation
    if 'action' not in message or message['action'] != 'send_notification':
        raise ValueError('Invalid action')
    if 'user_id' not in message or 'channel' not in message or 'payload' not in message:
        raise ValueError('Missing required fields')

    notification_id = message.get('notification_id') or f"n_{uuid.uuid4().hex[:8]}"
    message_record = {
        'notification_id': notification_id,
        'user_id': message['user_id'],
        'channel': message['channel'],
        'payload': message['payload'],
        'state': 'processing',
        'created_at': time.time()
    }
    DB.append(message_record)

    # Inline channel sending (blocking)
    try:
        if message['channel'] == 'email':
            send_email(message['payload'])
        elif message['channel'] == 'sms':
            send_sms(message['payload'])
        elif message['channel'] == 'websocket' or message['channel'] == 'ws':
            send_ws(message['user_id'], message['payload'])
        else:
            raise ValueError('Unknown channel')
        message_record['state'] = 'delivered'
        message_record['delivered_at'] = time.time()
    except Exception as e:
        message_record['state'] = 'failed'
        message_record['error'] = str(e)
    return {'status': 'delivered' if message_record['state'] == 'delivered' else 'failed', 'notification_id': notification_id}
