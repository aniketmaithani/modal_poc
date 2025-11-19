"""
Configuration Module
Handles all environment variables and application settings
"""

import os
from typing import List
from dotenv import load_dotenv
from pydantic import BaseModel

# Load environment variables
load_dotenv()


class APIConfig(BaseModel):
    """API Configuration Settings"""

    title: str = os.getenv("API_TITLE", "Modal Inference API")
    version: str = os.getenv("API_VERSION", "1.0.0")
    environment: str = os.getenv("ENVIRONMENT", "development")


class JWTConfig(BaseModel):
    """JWT Authentication Configuration"""

    secret_key: str = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-this")
    algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    access_token_expire_minutes: int = int(
        os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "60")
    )


class ModalConfig(BaseModel):
    """Modal.com Configuration"""

    gpu_type: str = os.getenv("MODAL_GPU_TYPE", "T4")
    max_containers_per_model: int = int(
        os.getenv("MODAL_MAX_CONTAINERS_PER_MODEL", "1")
    )
    idle_timeout: int = int(os.getenv("MODAL_IDLE_TIMEOUT", "600"))
    worker_timeout: int = int(os.getenv("MODAL_WORKER_TIMEOUT", "7200"))


class ModelsConfig(BaseModel):
    """Supported Models Configuration"""

    supported_models: List[str] = (
        os.getenv("SUPPORTED_MODELS", "llama3.2,phi3,mistral").split(",")
    )


class LogConfig(BaseModel):
    """Logging Configuration"""

    level: str = os.getenv("LOG_LEVEL", "INFO")
    format: str = os.getenv("LOG_FORMAT", "json")
    file: str = os.getenv("LOG_FILE", "logs/api.log")


class SecurityConfig(BaseModel):
    """Security Configuration"""

    cors_origins: List[str] = os.getenv("CORS_ORIGINS", "*").split(",")
    cors_allow_credentials: bool = (
        os.getenv("CORS_ALLOW_CREDENTIALS", "true").lower() == "true"
    )
    cors_allow_methods: List[str] = os.getenv(
        "CORS_ALLOW_METHODS", "GET,POST,PUT,DELETE,OPTIONS"
    ).split(",")
    cors_allow_headers: List[str] = os.getenv("CORS_ALLOW_HEADERS", "*").split(",")
    authorized_api_keys: List[str] = (
        os.getenv("AUTHORIZED_API_KEYS", "").split(",")
        if os.getenv("AUTHORIZED_API_KEYS")
        else []
    )


class RateLimitConfig(BaseModel):
    """Rate Limiting Configuration"""

    enabled: bool = os.getenv("RATE_LIMIT_ENABLED", "true").lower() == "true"
    per_minute: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "30"))
    per_hour: int = int(os.getenv("RATE_LIMIT_PER_HOUR", "500"))


class QueueConfig(BaseModel):
    """Queue Configuration"""

    max_size: int = int(os.getenv("QUEUE_MAX_SIZE", "10000"))
    timeout: int = int(os.getenv("QUEUE_TIMEOUT", "30"))


class AdminConfig(BaseModel):
    """Admin Configuration"""

    username: str = os.getenv("ADMIN_USERNAME", "admin")
    password: str = os.getenv("ADMIN_PASSWORD", "changeme123")


class Settings:
    """Main Settings Class - Aggregates all configurations"""

    def __init__(self):
        self.api = APIConfig()
        self.jwt = JWTConfig()
        self.modal = ModalConfig()
        self.models = ModelsConfig()
        self.log = LogConfig()
        self.security = SecurityConfig()
        self.rate_limit = RateLimitConfig()
        self.queue = QueueConfig()
        self.admin = AdminConfig()

    def validate(self) -> bool:
        """Validate critical settings"""
        if self.jwt.secret_key == "your-secret-key-change-this":
            raise ValueError(
                "JWT_SECRET_KEY not set! Please update your .env file with a secure secret key."
            )
        return True


# Global settings instance
settings = Settings()
