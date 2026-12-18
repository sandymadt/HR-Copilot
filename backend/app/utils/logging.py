"""Structured logging setup for HR-Copilot."""

import logging
import sys

from app.config import get_settings


def configure_logging() -> None:
    """Configure root logger format and level."""
    settings = get_settings()
    level = getattr(logging, settings.log_level.upper(), logging.INFO)

    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stdout,
        force=True,
    )
