from fastapi import FastAPI, HTTPException

from .services.notification_service import NotificationService

app = FastAPI()
notification_service = NotificationService()


@app.on_event("startup")
async def startup_event():
    await notification_service.start()


@app.on_event("shutdown")
async def shutdown_event():
    await notification_service.stop()


@app.post("/notify")
async def notify(payload: dict):
    try:
        return await notification_service.send_notification(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:  # pragma: no cover
        raise HTTPException(status_code=500, detail=str(exc))
