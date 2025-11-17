from fastapi import FastAPI, HTTPException
from starlette.requests import Request

from .notification_service import BaselineNotificationController, ChannelSendError

app = FastAPI()
controller = BaselineNotificationController()


@app.post("/notify")
async def notify(request: Request):
    payload = await request.json()
    try:
        result = controller.dispatch(payload)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ChannelSendError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
