"""
Centralized logging configuration for the backend.

- Structured, concise console logs
- Respect DEBUG/ENV log level
- Suppress noisy third‑party libraries (pdfminer/pdfplumber)
"""
from __future__ import annotations

import logging
import os
from typing import Optional


def configure_logging(level: Optional[str] = None) -> None:
    """Configure root logging for the API process.

    Args:
        level: Optional log level name (e.g., "DEBUG", "INFO"). If not provided,
               derive from env (DEBUG/ENVIRONMENT) with default INFO.
    """
    # Decide level
    if level:
        log_level = getattr(logging, level.upper(), logging.INFO)
    else:
        debug_env = os.getenv("DEBUG", "False").lower() in {"1", "true", "yes"}
        log_level = logging.DEBUG if debug_env else logging.INFO

    # Root logger
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(log_level)

    # Console handler with simple format
    console = logging.StreamHandler()
    console.setLevel(log_level)
    fmt = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    datefmt = "%H:%M:%S"
    console.setFormatter(logging.Formatter(fmt=fmt, datefmt=datefmt))
    root.addHandler(console)

    # Quiet noisy deps
    for noisy in [
        "pdfminer",
        "pdfplumber",
        "PIL.PngImagePlugin",
        "urllib3",
    ]:
        logging.getLogger(noisy).setLevel(logging.ERROR)

    # Also align uvicorn loggers when running under uvicorn
    for uv_logger in ["uvicorn", "uvicorn.error", "uvicorn.access"]:
        logging.getLogger(uv_logger).setLevel(log_level)


