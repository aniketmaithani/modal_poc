"""
Logging Module
Centralized logging configuration using loguru
"""

import sys
import json
from pathlib import Path
from datetime import datetime
from typing import Any, Dict

import sys

# Check if being imported from a package context
if '.' in __name__:
    from .config import settings
else:
    from config import settings


# Don't create logger at module level - it can't be serialized
logger = None


def get_logger():
    """Get logger instance (lazy initialization)"""
    global logger
    if logger is None:
        from loguru import logger as log
        logger = log
    return logger


class LoggerSetup:
    """Logger setup and configuration"""

    @staticmethod
    def setup():
        """Configure logger based on settings"""
        log = get_logger()
        
        # Remove default logger
        log.remove()

        # Create logs directory if it doesn't exist
        log_dir = Path(settings.log.file).parent
        log_dir.mkdir(parents=True, exist_ok=True)

        # Only add console handler if not in Modal serialization context
        try:
            if settings.log.format == "json":
                log.add(
                    sys.stdout,
                    format="{message}",
                    level=settings.log.level,
                    serialize=True,
                )
            else:
                log.add(
                    sys.stdout,
                    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
                    level=settings.log.level,
                    colorize=True,
                )
        except:
            pass

        # File handler
        try:
            log.add(
                settings.log.file,
                format="{message}",
                level=settings.log.level,
                rotation="100 MB",
                retention="30 days",
                compression="zip",
                serialize=True,
            )
        except:
            pass

        log.info("Logger initialized", environment=settings.api.environment)


def log_api_request(
    endpoint: str, method: str, user: str = "anonymous", **kwargs
) -> None:
    """Log API request with structured data"""
    logger.info(
        f"API Request: {method} {endpoint}",
        endpoint=endpoint,
        method=method,
        user=user,
        **kwargs,
    )


def log_api_response(
    endpoint: str, status_code: int, duration_ms: float, **kwargs
) -> None:
    """Log API response with structured data"""
    logger.info(
        f"API Response: {endpoint} [{status_code}]",
        endpoint=endpoint,
        status_code=status_code,
        duration_ms=duration_ms,
        **kwargs,
    )


def log_inference_start(job_id: str, model: str, prompt_count: int, **kwargs) -> None:
    """Log inference job start"""
    logger.info(
        f"Inference Started: {job_id}",
        job_id=job_id,
        model=model,
        prompt_count=prompt_count,
        **kwargs,
    )


def log_inference_complete(
    job_id: str, model: str, duration_s: float, success: bool, **kwargs
) -> None:
    """Log inference job completion"""
    logger.info(
        f"Inference Complete: {job_id}",
        job_id=job_id,
        model=model,
        duration_s=duration_s,
        success=success,
        **kwargs,
    )


def log_error(error_type: str, error_msg: str, **kwargs) -> None:
    """Log error with structured data"""
    logger.error(f"Error: {error_type}", error_type=error_type, error_msg=error_msg, **kwargs)


def log_security_event(event_type: str, details: str, **kwargs) -> None:
    """Log security-related events"""
    logger.warning(
        f"Security Event: {event_type}",
        event_type=event_type,
        details=details,
        **kwargs,
    )