from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
import controllers

app = FastAPI()

class SendRequest(BaseModel):
    action: str
    user_id: str
    channel: str
    payload: dict
    notification_id: str = None

@app.post('/send')
def send_notification(req: SendRequest):
    try:
        res = controllers.send_notification(req.dict())
        return res
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
