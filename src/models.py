"""
Data Models Module
Pydantic models for API request/response validation
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, validator


class PromptRequest(BaseModel):
    """Single prompt request with model specification"""

    prompt: str = Field(..., min_length=1, max_length=10000, description="Prompt text")
    model: str = Field(..., description="Model name for inference")

    @validator("prompt")
    def validate_prompt(cls, v):
        if not v.strip():
            raise ValueError("Prompt cannot be empty or whitespace only")
        return v.strip()


class InferenceJob(BaseModel):
    """Batch inference job containing multiple prompts"""

    prompts: List[PromptRequest] = Field(
        ..., min_items=1, max_items=10000, description="List of prompts to process"
    )

    @validator("prompts")
    def validate_prompts_not_empty(cls, v):
        if not v:
            raise ValueError("At least one prompt is required")
        return v


class InferenceResult(BaseModel):
    """Result of a single prompt inference"""

    prompt_id: str = Field(..., description="Unique prompt identifier")
    prompt: str = Field(..., description="Original prompt text")
    model: str = Field(..., description="Model used for inference")
    output: Optional[str] = Field(None, description="Inference output")
    status: str = Field(..., description="Status: completed, error, processing")
    timestamp: str = Field(..., description="ISO timestamp of completion")
    error: Optional[str] = Field(None, description="Error message if failed")


class JobSubmitResponse(BaseModel):
    """Response when submitting a new job"""

    job_id: str = Field(..., description="Unique job identifier")
    status: str = Field(..., description="Initial job status")
    queued: Dict[str, int] = Field(..., description="Number of prompts queued per model")
    total_prompts: int = Field(..., description="Total number of prompts")
    message: str = Field(..., description="Human-readable status message")
    submitted_at: str = Field(..., description="ISO timestamp of submission")


class JobResultsResponse(BaseModel):
    """Response containing job results"""

    job_id: str = Field(..., description="Job identifier")
    status: str = Field(..., description="Job status: processing, partial, completed, failed")
    total_prompts: int = Field(..., description="Total prompts in job")
    completed_prompts: int = Field(..., description="Number of completed prompts")
    failed_prompts: int = Field(default=0, description="Number of failed prompts")
    results: List[InferenceResult] = Field(..., description="List of inference results")
    submitted_at: Optional[str] = Field(None, description="Job submission timestamp")
    completed_at: Optional[str] = Field(None, description="Job completion timestamp")


class TokenRequest(BaseModel):
    """Request for JWT token"""

    username: str = Field(..., min_length=1, description="Username")
    password: str = Field(..., min_length=1, description="Password")


class TokenResponse(BaseModel):
    """JWT token response"""

    access_token: str = Field(..., description="JWT access token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(..., description="Token expiration in seconds")
    username: str = Field(..., description="Authenticated username")


class HealthResponse(BaseModel):
    """Health check response"""

    status: str = Field(..., description="Service status")
    version: str = Field(..., description="API version")
    timestamp: str = Field(..., description="Current server time")
    models: List[str] = Field(..., description="Supported models")
    gpu_config: Dict[str, Any] = Field(..., description="GPU configuration")


class ErrorResponse(BaseModel):
    """Error response"""

    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Detailed error information")
    timestamp: str = Field(..., description="Error timestamp")


class ModelInfo(BaseModel):
    """Information about a supported model"""

    name: str = Field(..., description="Model name")
    description: str = Field(..., description="Model description")
    queue_name: str = Field(..., description="Queue name for this model")


class ModelsListResponse(BaseModel):
    """Response listing all supported models"""

    supported_models: List[str] = Field(..., description="List of supported model names")
    gpu_config: Dict[str, Any] = Field(..., description="GPU configuration")
    total_models: int = Field(..., description="Total number of supported models")
