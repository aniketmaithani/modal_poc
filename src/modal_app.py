"""
Modal Inference API - Main Application
Production-ready scalable inference API with JWT authentication, logging, and security
"""

import json
import uuid
import os
from datetime import datetime
from typing import Dict, Any

import modal
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import time

# Import configuration and utilities
import sys

# Check if being imported from a package context  
if '.' in __name__:
    from .config import settings
    from .logger import (
        get_logger,
        log_api_request,
        log_api_response,
        log_inference_start,
        log_error,
        log_security_event,
    )
    from .auth import (
        AuthHandler,
        verify_token,
        get_current_user,
    )
    from .models import (
        InferenceJob,
        JobSubmitResponse,
        JobResultsResponse,
        HealthResponse,
        ModelsListResponse,
        ErrorResponse,
        TokenRequest,
        TokenResponse,
    )
    from .services import create_service_class
    from .workers import create_queue_worker
else:
    from config import settings
    from logger import (
        get_logger,
        log_api_request,
        log_api_response,
        log_inference_start,
        log_error,
        log_security_event,
    )
    from auth import (
        AuthHandler,
        verify_token,
        get_current_user,
    )
    from models import (
        InferenceJob,
        JobSubmitResponse,
        JobResultsResponse,
        HealthResponse,
        ModelsListResponse,
        ErrorResponse,
        TokenRequest,
        TokenResponse,
    )
    from services import create_service_class
    from workers import create_queue_worker

# Validate settings - but don't log during module import
try:
    settings.validate()
except ValueError as e:
    # Can't log during module import
    # get_logger().error(f"Configuration error: {str(e)}")
    raise

# Initialize Modal App
app = modal.App("prompt-inference-api")

# ============================================================================
# MODAL INFRASTRUCTURE SETUP
# ============================================================================

# Create Modal image with all dependencies
ollama_image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("curl")
    .run_commands(
        "curl -fsSL https://ollama.com/install.sh | sh",
        "mkdir -p /root/.ollama",
    )
    .pip_install(
        "fastapi",
        "pydantic",
        "ollama",
        "python-dotenv",
        "pyjwt",
        "loguru",
        "python-json-logger",
        "passlib",
        "bcrypt",
        "python-multipart",
    )
)

# Create Modal resources
results_volume = modal.Volume.from_name("inference-results", create_if_missing=True)

# Create model-specific queues dynamically
MODEL_QUEUE_NAMES: Dict[str, str] = {}
MODEL_SERVICES: Dict[str, Any] = {}
QUEUE_WORKERS: Dict[str, Any] = {}

# Don't log during module import - causes serialization issues
# get_logger().info("Initializing Modal resources for models", models=settings.models.supported_models)

for model_name in settings.models.supported_models:
    # Store queue name only
    queue_name = f"{model_name.replace('.', '-')}-queue"
    MODEL_QUEUE_NAMES[model_name] = queue_name
    
    # Ensure queue exists
    modal.Queue.from_name(queue_name, create_if_missing=True)

    # Create service class (keep for potential future use)
    MODEL_SERVICES[model_name] = create_service_class(model_name, app, ollama_image)

    # Create queue worker - don't pass service_class
    QUEUE_WORKERS[model_name] = create_queue_worker(
        model_name,
        app,
        ollama_image,
        queue_name,
        results_volume,
    )

# Don't log during module import
# get_logger().info("Modal resources initialized successfully")

# ============================================================================
# FASTAPI APPLICATION
# ============================================================================

web_app = FastAPI(
    title=settings.api.title,
    version=settings.api.version,
    description="Scalable ML inference API with JWT authentication",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Add CORS middleware
web_app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.security.cors_origins,
    allow_credentials=settings.security.cors_allow_credentials,
    allow_methods=settings.security.cors_allow_methods,
    allow_headers=settings.security.cors_allow_headers,
)


# ============================================================================
# MIDDLEWARE
# ============================================================================


@web_app.middleware("http")
async def log_requests(request: Request, call_next):
    """Middleware to log all API requests and responses"""
    start_time = time.time()

    # Extract user info if available
    user = "anonymous"
    auth_header = request.headers.get("authorization")
    if auth_header and auth_header.startswith("Bearer "):
        try:
            token = auth_header.split(" ")[1]
            payload = AuthHandler.decode_token(token)
            user = payload.get("sub", "anonymous")
        except:
            pass

    # Log request
    log_api_request(
        endpoint=str(request.url.path),
        method=request.method,
        user=user,
        client_ip=request.client.host if request.client else "unknown",
    )

    # Process request
    response = await call_next(request)

    # Calculate duration
    duration_ms = (time.time() - start_time) * 1000

    # Log response
    log_api_response(
        endpoint=str(request.url.path),
        status_code=response.status_code,
        duration_ms=duration_ms,
        user=user,
    )

    return response


# ============================================================================
# EXCEPTION HANDLERS
# ============================================================================


@web_app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions"""
    log_error(
        error_type="http_error",
        error_msg=exc.detail,
        status_code=exc.status_code,
        endpoint=str(request.url.path),
    )

    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error="HTTP Error",
            message=exc.detail,
            timestamp=datetime.utcnow().isoformat(),
        ).dict(),
    )


@web_app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions"""
    log_error(
        error_type="internal_error",
        error_msg=str(exc),
        endpoint=str(request.url.path),
    )

    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="Internal Server Error",
            message="An unexpected error occurred",
            detail=str(exc) if settings.api.environment == "development" else None,
            timestamp=datetime.utcnow().isoformat(),
        ).dict(),
    )


# ============================================================================
# API ENDPOINTS
# ============================================================================


@web_app.get("/")
def root():
    """Root endpoint - API information"""
    return {
        "service": settings.api.title,
        "version": settings.api.version,
        "environment": settings.api.environment,
        "status": "operational",
        "endpoints": {
            "health": "GET /health",
            "token": "POST /token",
            "submit": "POST /submit (requires JWT)",
            "results": "GET /results/{job_id} (requires JWT)",
            "models": "GET /models (requires JWT)",
            "docs": "GET /docs",
        },
        "authentication": "JWT Bearer Token required for protected endpoints",
    }


@web_app.get("/health", response_model=HealthResponse)
def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy",
        version=settings.api.version,
        timestamp=datetime.utcnow().isoformat(),
        models=settings.models.supported_models,
        gpu_config={
            "type": settings.modal.gpu_type,
            "max_containers_per_model": settings.modal.max_containers_per_model,
            "idle_timeout": settings.modal.idle_timeout,
        },
    )


@web_app.post("/token", response_model=TokenResponse)
def create_token(credentials: TokenRequest):
    """
    Authenticate and receive JWT token
    
    **Request Body:**
    - username: Your username
    - password: Your password
    
    **Returns:**
    - access_token: JWT token for authenticated requests
    - token_type: "bearer"
    - expires_in: Token expiration in seconds
    """
    # Authenticate user
    user = AuthHandler.authenticate_user(credentials.username, credentials.password)

    if not user:
        log_security_event(
            "failed_authentication",
            f"Failed login attempt for username: {credentials.username}",
        )
        raise HTTPException(status_code=401, detail="Invalid username or password")

    # Create access token
    access_token = AuthHandler.create_access_token(
        data={
            "sub": user["username"],
            "role": user["role"],
            "permissions": user["permissions"],
        }
    )

    get_logger().info(f"Token issued for user: {user['username']}")

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.jwt.access_token_expire_minutes * 60,
        username=user["username"],
    )


@web_app.post("/submit", response_model=JobSubmitResponse)
def submit_job(
    job: InferenceJob,
    current_user: Dict = Depends(get_current_user),
):
    """
    Submit prompts for inference (Protected - requires JWT)
    
    **Request Body:**
    - prompts: List of prompt objects with 'prompt' and 'model' fields
    
    **Returns:**
    - job_id: Unique identifier for tracking results
    - status: Job status
    - queued: Number of prompts queued per model
    """
    job_id = str(uuid.uuid4())
    user = current_user.get("username", "unknown")

    get_logger().info(
        f"Job submitted by {user}",
        job_id=job_id,
        user=user,
        total_prompts=len(job.prompts),
    )

    # Parse and group by model
    model_prompts = {}

    for idx, req in enumerate(job.prompts):
        if req.model not in settings.models.supported_models:
            log_error(
                "unsupported_model",
                f"Unsupported model: {req.model}",
                job_id=job_id,
                user=user,
            )
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported model: {req.model}. Supported models: {', '.join(settings.models.supported_models)}",
            )

        if req.model not in model_prompts:
            model_prompts[req.model] = []

        prompt_id = f"{job_id}_{req.model}_{idx}"
        model_prompts[req.model].append((job_id, prompt_id, req.prompt))

    # Queue prompts by model
    queued_counts = {}
    for model, prompts in model_prompts.items():
        queue_name = MODEL_QUEUE_NAMES[model]
        queue = modal.Queue.from_name(queue_name)
        for item in prompts:
            queue.put(item)
        queued_counts[model] = len(prompts)

        log_inference_start(
            job_id=job_id,
            model=model,
            prompt_count=len(prompts),
            user=user,
        )

    # Spawn workers for each model
    for model in model_prompts.keys():
        worker = QUEUE_WORKERS[model]
        worker.spawn(job_id)

        get_logger().info(
            f"Worker spawned for model",
            job_id=job_id,
            model=model,
            user=user,
        )

    # Save job metadata
    os.makedirs("/results", exist_ok=True)

    metadata = {
        "job_id": job_id,
        "user": user,
        "status": "processing",
        "submitted_at": datetime.utcnow().isoformat(),
        "total_prompts": len(job.prompts),
        "models": queued_counts,
    }

    with open(f"/results/{job_id}_metadata.json", "w") as f:
        json.dump(metadata, f, indent=2)
    results_volume.commit()

    return JobSubmitResponse(
        job_id=job_id,
        status="processing",
        queued=queued_counts,
        total_prompts=len(job.prompts),
        message=f"Processing {len(job.prompts)} prompts across {len(model_prompts)} models",
        submitted_at=metadata["submitted_at"],
    )


@web_app.get("/results/{job_id}", response_model=JobResultsResponse)
def get_results(
    job_id: str,
    current_user: Dict = Depends(get_current_user),
):
    """
    Get results for a job (Protected - requires JWT)
    
    **Path Parameters:**
    - job_id: Job identifier returned from /submit
    
    **Returns:**
    - Job status and completed results
    """
    user = current_user.get("username", "unknown")

    get_logger().info(f"Results requested by {user}", job_id=job_id, user=user)

    # Reload volume to get latest results
    results_volume.reload()

    # Check if job exists
    metadata_file = f"/results/{job_id}_metadata.json"
    if not os.path.exists(metadata_file):
        log_error(
            "job_not_found",
            f"Job {job_id} not found",
            job_id=job_id,
            user=user,
        )
        raise HTTPException(status_code=404, detail="Job not found")

    with open(metadata_file) as f:
        metadata = json.load(f)

    # Collect all results
    all_results = []
    failed_count = 0

    for model in settings.models.supported_models:
        result_file = f"/results/{job_id}_{model}_results.json"
        if os.path.exists(result_file):
            with open(result_file) as f:
                results = json.load(f)
                all_results.extend(results)
                failed_count += sum(1 for r in results if r.get("status") == "error")

    # Determine status
    total = metadata["total_prompts"]
    completed = len(all_results)

    if completed == 0:
        status = "processing"
    elif completed < total:
        status = "partial"
    else:
        status = "completed"

    get_logger().info(
        f"Results retrieved",
        job_id=job_id,
        user=user,
        status=status,
        completed=completed,
        total=total,
    )

    return JobResultsResponse(
        job_id=job_id,
        status=status,
        total_prompts=total,
        completed_prompts=completed,
        failed_prompts=failed_count,
        results=all_results,
        submitted_at=metadata.get("submitted_at"),
        completed_at=datetime.utcnow().isoformat() if status == "completed" else None,
    )


@web_app.get("/models", response_model=ModelsListResponse)
def list_models(current_user: Dict = Depends(get_current_user)):
    """
    List supported models and configuration (Protected - requires JWT)
    
    **Returns:**
    - List of supported models
    - GPU configuration
    """
    return ModelsListResponse(
        supported_models=settings.models.supported_models,
        gpu_config={
            "type": settings.modal.gpu_type,
            "max_containers_per_model": settings.modal.max_containers_per_model,
            "idle_timeout": settings.modal.idle_timeout,
        },
        total_models=len(settings.models.supported_models),
    )


# ============================================================================
# MODAL DEPLOYMENT
# ============================================================================


@app.function(
    image=ollama_image,
    volumes={"/results": results_volume},
)
@modal.asgi_app()
def fastapi_app():
    """Deploy FastAPI app on Modal"""
    # Initialize logger here (not at module level)
    from logger import LoggerSetup
    LoggerSetup.setup()
    
    get_logger().info("FastAPI app initialized")
    return web_app