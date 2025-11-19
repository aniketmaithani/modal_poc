"""
Modal Inference API
Production-ready scalable inference API with security and monitoring
"""

__version__ = "1.0.0"
__author__ = "Aniket"
__description__ = "Scalable ML inference API using Modal.com with JWT authentication"

from .config import settings
from .logger import logger

__all__ = ["settings", "logger"]
