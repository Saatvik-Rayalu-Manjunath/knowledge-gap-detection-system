"""
Entry point for the Knowledge Gap Radar enhanced application.
This module can be used to run the application via `python -m app.enhanced_main`.
"""

import uvicorn
from .enhanced_main import app
from .config import settings

if __name__ == "__main__":
    uvicorn.run(
        "app.enhanced_main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=False,  # Disable reload in production
        log_level=settings.LOG_LEVEL.lower(),
        access_log=True
    )

