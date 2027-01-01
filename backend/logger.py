
"""Central logging system for Conflict Lab."""

import logging
from logging.handlers import RotatingFileHandler

from backend.config import settings


def setup_logger() -> logging.Logger:
    """Configure console and file logging."""

    # Ensure the log directory exists
    settings.log_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Create application logger
    logger = logging.getLogger("conflictlab")
    logger.setLevel(settings.log_level.upper())
    logger.propagate = False

    # Prevent duplicate log handlers
    if logger.handlers:
        return logger

    # Define log message format
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # Rotating file handler
    file_handler = RotatingFileHandler(
        filename=settings.log_file,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )

    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


# Shared application logger
logger = setup_logger()
