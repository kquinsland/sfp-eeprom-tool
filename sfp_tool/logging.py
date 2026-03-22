from __future__ import annotations

import logging
from typing import Final

import structlog

DEFAULT_LOG_LEVEL: Final[str] = "INFO"
VALID_LOG_LEVELS: Final[tuple[str, ...]] = (
    "CRITICAL",
    "ERROR",
    "WARNING",
    "INFO",
    "DEBUG",
)


def normalize_log_level(value: str) -> str:
    level_name = value.strip().upper()
    if level_name not in VALID_LOG_LEVELS:
        raise ValueError(f"Unsupported log level: {value}")
    return level_name


def configure_logging(level: str = DEFAULT_LOG_LEVEL) -> None:
    level_name = normalize_log_level(level)
    resolved_level = logging.getLevelName(level_name)

    logging.basicConfig(level=resolved_level, format="%(message)s", force=True)
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.dev.ConsoleRenderer(),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger() -> structlog.stdlib.BoundLogger:
    return structlog.get_logger()
