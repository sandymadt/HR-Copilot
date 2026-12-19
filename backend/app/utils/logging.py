"""Structured logging configuration.

Mentor note:
Logs always write to `sys.stderr`, never `sys.stdout`. When running the MCP
server over `stdio`, `stdout` is reserved exclusively for JSON-RPC frames.
"""

import logging
import sys

from app.config import get_settings


def configure_logging() -> None:
    """Configure root logger to write structured lines to stderr."""
    settings = get_settings()
    level = getattr(logging, settings.log_level.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stderr,
        force=True,
    )
