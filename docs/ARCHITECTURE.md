# System Architecture & Data Flow

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLIENT LAYER                             │
│  (Python, JavaScript, cURL, Any HTTP Client)                    │
└──────────────────────────┬──────────────────────────────────────┘
                           │ HTTPS + JWT Token
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FASTAPI APPLICATION                           │
│  ┌────────────────────────────────────────────────────────┐    │
│  │  Middleware Layer                                       │    │
│  │  - CORS Handler                                         │    │
│  │  - Request Logger (with timing)                        │    │
│  │  - Exception Handler                                    │    │
│  └────────────────────────────────────────────────────────┘    │
│  ┌────────────────────────────────────────────────────────┐    │
│  │  Authentication Layer (JWT)                             │    │
│  │  - Token Validation                                     │    │
│  │  - User Extraction                                      │    │
│  │  - Role Verification                                    │    │
│  └────────────────────────────────────────────────────────┘    │
│  ┌────────────────────────────────────────────────────────┐    │
│  │  API Endpoints                                          │    │
│  │  / (root)           → API Info                         │    │
│  │  /health           → Health Check                      │    │
│  │  /token            → JWT Token Generation              │    │
│  │  /submit (JWT)     → Job Submission                    │    │
│  │  /results/{id}(JWT)→ Result Retrieval                 │    │
│  │  /models (JWT)     → List Models                       │    │
│  └────────────────────────────────────────────────────────┘    │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                     MODAL INFRASTRUCTURE                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │  Queue       │  │  Queue       │  │  Queue       │         │
│  │  llama3.2    │  │  phi3        │  │  mistral     │         │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘         │
│         │                  │                  │                  │
│         ▼                  ▼                  ▼                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │  Worker      │  │  Worker      │  │  Worker      │         │
│  │  Process     │  │  Process     │  │  Process     │         │
│  │  (Auto-scale)│  │  (Auto-scale)│  │  (Auto-scale)│         │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘         │
│         │                  │                  │                  │
│         ▼                  ▼                  ▼                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │  Service     │  │  Service     │  │  Service     │         │
│  │  llama3.2    │  │  phi3        │  │  mistral     │         │
│  │  + Ollama    │  │  + Ollama    │  │  + Ollama    │         │
│  │  + GPU       │  │  + GPU       │  │  + GPU       │         │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘         │
│         │                  │                  │                  │
│         └──────────────────┴──────────────────┘                 │
│                           │                                      │
│                           ▼                                      │
│  ┌─────────────────────────────────────────────────────┐       │
│  │         Results Volume (Persistent Storage)          │       │
│  │  - job_metadata.json                                 │       │
│  │  - {job_id}_{model}_results.json                    │       │
│  └─────────────────────────────────────────────────────┘       │
└─────────────────────────────────────────────────────────────────┘
```

## Request Flow

### 1. Authentication Flow

```
Client
  │
  └──→ POST /token
       {username, password}
            │
            ▼
       AuthHandler
            │
            ├──→ Verify Password (bcrypt)
            │
            ├──→ Create JWT Token
            │     - Add user info (sub, role, permissions)
            │     - Add expiration (exp)
            │     - Sign with secret key
            │
            └──→ Return Token
                  {access_token, expires_in}
                       │
                       ▼
                   Client stores token
```

### 2. Job Submission Flow

```
Client
  │
  └──→ POST /submit + JWT Token
       {prompts: [{prompt, model}]}
            │
            ▼
       JWT Validation
            │
            ├──→ Decode Token
            ├──→ Verify Signature
            ├──→ Check Expiration
            └──→ Extract User
                  │
                  ▼
       Request Validation (Pydantic)
            │
            ├──→ Validate prompt format
            ├──→ Check model support
            └──→ Validate constraints
                  │
                  ▼
       Job Processing
            │
            ├──→ Generate Job ID (UUID)
            │
            ├──→ Group prompts by model
            │
            ├──→ Queue prompts
            │     ├─→ llama_queue.put(job_id, prompt_id, prompt)
            │     ├─→ phi_queue.put(job_id, prompt_id, prompt)
            │     └─→ mistral_queue.put(job_id, prompt_id, prompt)
            │
            ├──→ Spawn workers (async)
            │     ├─→ process_llama_queue.spawn(job_id)
            │     ├─→ process_phi_queue.spawn(job_id)
            │     └─→ process_mistral_queue.spawn(job_id)
            │
            ├──→ Save metadata
            │     └─→ /results/{job_id}_metadata.json
            │
            └──→ Return Response
                  {job_id, status, queued}
```

### 3. Worker Processing Flow

```
Queue Worker (per model)
  │
  ├──→ Initialize Service
  │     ├─→ Start Ollama server
  │     ├─→ Pull model
  │     └─→ Ready for inference
  │
  ├──→ Process Queue Loop
  │     │
  │     └──→ While queue not empty:
  │           │
  │           ├──→ Get next prompt
  │           │     └─→ queue.get(block=False)
  │           │
  │           ├──→ Verify job_id matches
  │           │
  │           ├──→ Run Inference
  │           │     ├─→ service.infer.remote(prompt)
  │           │     ├─→ Log start/end
  │           │     └─→ Handle errors
  │           │
  │           └──→ Store result
  │                 └─→ results.append({
  │                       prompt_id, prompt, model,
  │                       output, status, timestamp
  │                     })
  │
  └──→ Save Results
        ├─→ Write to /results/{job_id}_{model}_results.json
        ├─→ Commit volume
        └─→ Log completion
```

### 4. Result Retrieval Flow

```
Client
  │
  └──→ GET /results/{job_id} + JWT Token
            │
            ▼
       JWT Validation
            │
            └──→ User authorized
                  │
                  ▼
       Check Job Exists
            │
            ├──→ Read metadata.json
            │
            ├──→ Collect results from all models
            │     ├─→ {job_id}_llama3.2_results.json
            │     ├─→ {job_id}_phi3_results.json
            │     └─→ {job_id}_mistral_results.json
            │
            ├──→ Calculate status
            │     ├─→ processing: 0 completed
            │     ├─→ partial: some completed
            │     └─→ completed: all completed
            │
            └──→ Return Response
                  {
                    job_id, status,
                    total_prompts, completed_prompts,
                    results: [...]
                  }
```

## Component Interaction

### Configuration Flow

```
.env file
    │
    ├──→ python-dotenv loads
    │
    └──→ config.py parses into:
          ├─→ APIConfig
          ├─→ JWTConfig
          ├─→ ModalConfig
          ├─→ ModelsConfig
          ├─→ LogConfig
          ├─→ SecurityConfig
          ├─→ RateLimitConfig
          └─→ Settings (global instance)
               │
               └──→ Used by all modules
```

### Logging Flow

```
Application Event
    │
    ├──→ logger.info/warning/error()
    │
    ├──→ LoggerSetup formats
    │     ├─→ JSON formatter
    │     │    └─→ {timestamp, level, message, ...extras}
    │     │
    │     └─→ Text formatter (optional)
    │
    ├──→ Output destinations
    │     ├─→ Console (stdout)
    │     └─→ File (logs/api.log)
    │           ├─→ Rotation: 100 MB
    │           ├─→ Retention: 30 days
    │           └─→ Compression: zip
    │
    └──→ Structured data captured
          ├─→ Request logs (endpoint, method, user, duration)
          ├─→ Inference logs (job_id, model, status)
          ├─→ Security logs (auth events, violations)
          └─→ Error logs (type, message, context)
```

## Security Layers

```
Request
  │
  ├──→ Layer 1: HTTPS (Modal default)
  │     └─→ Encrypted transport
  │
  ├──→ Layer 2: CORS
  │     ├─→ Check origin
  │     ├─→ Validate methods
  │     └─→ Allow/deny
  │
  ├──→ Layer 3: JWT Authentication
  │     ├─→ Extract token from header
  │     ├─→ Verify signature
  │     ├─→ Check expiration
  │     └─→ Extract user data
  │
  ├──→ Layer 4: API Key (optional)
  │     └─→ Additional validation
  │
  ├──→ Layer 5: Rate Limiting
  │     ├─→ Track requests per user
  │     ├─→ Enforce limits
  │     └─→ Return 429 if exceeded
  │
  ├──→ Layer 6: Input Validation
  │     ├─→ Pydantic models
  │     ├─→ Type checking
  │     └─→ Constraint validation
  │
  └──→ Layer 7: Audit Logging
        └─→ Log all security events
```

## Data Models

### Authentication

```python
User {
  username: str
  password: str (hashed)
  role: str
  permissions: List[str]
}

Token {
  access_token: str (JWT)
  token_type: "bearer"
  expires_in: int
  username: str
}

JWT Payload {
  sub: str (username)
  role: str
  permissions: List[str]
  exp: int (timestamp)
  iat: int (timestamp)
  type: "access"
}
```

### Inference

```python
PromptRequest {
  prompt: str (1-10000 chars)
  model: str (llama3.2|phi3|mistral)
}

InferenceJob {
  prompts: List[PromptRequest] (1-10000)
}

JobSubmitResponse {
  job_id: str (UUID)
  status: str
  queued: Dict[model, count]
  total_prompts: int
  message: str
  submitted_at: str (ISO)
}

InferenceResult {
  prompt_id: str
  prompt: str
  model: str
  output: str | None
  status: str (completed|error)
  error: str | None
  timestamp: str (ISO)
}

JobResultsResponse {
  job_id: str
  status: str (processing|partial|completed)
  total_prompts: int
  completed_prompts: int
  failed_prompts: int
  results: List[InferenceResult]
  submitted_at: str | None
  completed_at: str | None
}
```

## Modal Resources

### Queues (3)
```
llama3-2-queue  → For llama3.2 prompts
phi3-queue      → For phi3 prompts
mistral-queue   → For mistral prompts

Properties:
- FIFO ordering
- Distributed
- Persistent
- Auto-scaling trigger
```

### Volumes (1)
```
inference-results
  ├── {job_id}_metadata.json
  ├── {job_id}_llama3.2_results.json
  ├── {job_id}_phi3_results.json
  └── {job_id}_mistral_results.json

Properties:
- Persistent storage
- Shared across containers
- Committed writes
- Volume reloading
```

### Service Classes (3)
```
LlamaService
PhiService
MistralService

Each with:
- GPU allocation
- Ollama server
- Model loaded
- Inference method
- Lifecycle management
```

## Scaling Behavior

### Horizontal Scaling

```
Incoming Load Increase
  │
  ├──→ More prompts queued
  │
  ├──→ Modal detects queue length
  │
  ├──→ Spins up new containers
  │     (up to MODAL_MAX_CONTAINERS_PER_MODEL)
  │
  ├──→ Each container:
  │     ├─→ Gets GPU
  │     ├─→ Starts Ollama
  │     ├─→ Pulls model
  │     └─→ Processes queue
  │
  └──→ Auto-scales down when idle
        (after MODAL_IDLE_TIMEOUT)
```

## Error Handling

```
Error Occurs
  │
  ├──→ Catch at appropriate level
  │
  ├──→ Log with context
  │     └─→ log_error(type, msg, **context)
  │
  ├──→ Return appropriate HTTP status
  │     ├─→ 400: Bad Request
  │     ├─→ 401: Unauthorized
  │     ├─→ 403: Forbidden
  │     ├─→ 404: Not Found
  │     ├─→ 429: Too Many Requests
  │     └─→ 500: Internal Server Error
  │
  └──→ Format error response
        {
          error: str,
          message: str,
          detail: str | None,
          timestamp: str
        }
```

## Performance Characteristics

### Throughput
- **Batch size**: 1-10,000 prompts per request
- **Concurrent jobs**: Unlimited (queue-based)
- **Workers per model**: Configurable (1-N containers)
- **GPU utilization**: Auto-optimized by Modal

### Latency
- **Authentication**: ~10ms (JWT validation)
- **Job submission**: ~100ms (queuing)
- **Inference**: Model-dependent
  - llama3.2: ~2-5s per prompt
  - phi3: ~1-3s per prompt
  - mistral: ~2-4s per prompt
- **Result retrieval**: ~50ms (file read)

### Storage
- **Logs**: ~1MB per 1000 requests
- **Results**: ~1KB per inference result
- **Metadata**: ~500 bytes per job

## Monitoring Points

```
System Health
  │
  ├──→ API Level
  │     ├─→ Request count
  │     ├─→ Response times
  │     ├─→ Error rates
  │     └─→ Status codes
  │
  ├──→ Auth Level
  │     ├─→ Token generation rate
  │     ├─→ Failed auth attempts
  │     └─→ Active users
  │
  ├──→ Queue Level
  │     ├─→ Queue lengths
  │     ├─→ Processing rate
  │     └─→ Wait times
  │
  ├──→ Worker Level
  │     ├─→ Container count
  │     ├─→ GPU utilization
  │     ├─→ Inference times
  │     └─→ Success/failure rates
  │
  └──→ Storage Level
        ├─→ Volume usage
        ├─→ Log file sizes
        └─→ Result counts
```

This architecture provides:
- ✅ Scalability (horizontal and vertical)
- ✅ Security (multiple layers)
- ✅ Reliability (error handling, persistence)
- ✅ Observability (comprehensive logging)
- ✅ Performance (queue-based, GPU-accelerated)
- ✅ Maintainability (modular, documented)
