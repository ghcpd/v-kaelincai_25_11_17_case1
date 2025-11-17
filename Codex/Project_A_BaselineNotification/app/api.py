"""FastAPI entrypoint for the baseline system."""
from .notification_system import create_app

app = create_app()
