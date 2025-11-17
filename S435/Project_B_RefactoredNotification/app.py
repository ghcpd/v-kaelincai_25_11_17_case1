from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from notification_service import NotificationService

app = FastAPI()
service = NotificationService()

class SendRequest(BaseModel):
    action: str
    user_id: str
    channel: str
    payload: dict
    notification_id: str = None

@app.post('/send')
async def send_notification(req: SendRequest):
    if req.action != 'send_notification':
        raise HTTPException(status_code=400, detail='Invalid action')
    try:
        result = await service.enqueue(req.dict())
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.on_event('startup')
async def on_startup():
    await service.start()

@app.on_event('shutdown')
async def on_shutdown():
    await service.shutdown()
