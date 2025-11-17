from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import time
from .db import InMemoryDB
from .channels import send_email, send_sms, send_ws

app = FastAPI()
db = InMemoryDB()

class Notification(BaseModel):
    action: str
    user_id: str
    channel: str
    payload: dict

@app.post('/notify')
def notify(notification: Notification):
    # simple validation
    if notification.action != 'send_notification':
        raise HTTPException(status_code=400, detail='Invalid action')
    nid = f"n_{int(time.time() * 1000)}"
    db.save(nid, notification.dict())

    # Synchronous direct send (blocking)
    if notification.channel == 'email':
        send_email(notification.user_id, notification.payload)
    elif notification.channel == 'sms':
        send_sms(notification.user_id, notification.payload)
    elif notification.channel == 'websocket':
        send_ws(notification.user_id, notification.payload)
    else:
        raise HTTPException(status_code=400, detail='Unknown channel')

    return {'status': 'delivered', 'notification_id': nid}
