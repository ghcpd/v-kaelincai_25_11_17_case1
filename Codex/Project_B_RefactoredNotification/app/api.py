"""ASGI entrypoint for the refactored notification system."""
from .notification_service import create_app

app = create_app()
