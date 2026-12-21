import logging
import sys

from app.core.config import settings

_LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
_configured = False


def configure_logging() -> None:
    """Configure application logging once so logs appear in console output."""
    global _configured
    if _configured:
        return
    level = getattr(logging, settings.log_level.upper(), logging.INFO)
    root = logging.getLogger()
    if not root.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter(_LOG_FORMAT))
        root.addHandler(handler)
    root.setLevel(level)
    logging.getLogger("app").setLevel(level)
    _configured = True


def get_logger(name: str) -> logging.Logger:
    """Return a logger configured for the application."""
    configure_logging()
    return logging.getLogger(name)
