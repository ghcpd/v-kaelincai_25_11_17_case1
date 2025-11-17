import asyncio
import time
import json
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from .service import NotificationService

app = FastAPI()
service = NotificationService()

class Notification(BaseModel):
    action: str
    notification_id: str = None
    user_id: str
    channel: str
    payload: dict

@app.on_event('startup')
async def startup_event():
    # start background consumers
    asyncio.create_task(service.start_consumers())

@app.post('/notify')
async def notify(notification: Notification):
    if notification.action != 'send_notification':
        raise HTTPException(status_code=400, detail='Invalid action')
    # assign id if missing
    if not notification.notification_id:
        notification.notification_id = f"n_{int(time.time() * 1000)}"
    enqueued = await service.enqueue(notification.dict())
    return {'status': 'queued', 'notification_id': notification.notification_id}
