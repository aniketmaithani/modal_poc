# API Documentation

Complete API reference for the Modal Inference API.

## Base URL

```
https://your-app-name.modal.run
```

## Authentication

All protected endpoints require JWT authentication using Bearer tokens.

### Getting a Token

**Endpoint:** `POST /token`

**Request:**

```json
{
  "username": "admin",
  "password": "your-password"
}
```

**Response:**

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 3600,
  "username": "admin"
}
```

**Usage:**

```bash
curl -H "Authorization: Bearer YOUR_TOKEN" https://api-url/endpoint
```

## Endpoints

### 1. Root

Get API information.

```
GET /
```

**Response:**

```json
{
  "service": "Modal Inference API",
  "version": "1.0.0",
  "environment": "production",
  "status": "operational",
  "endpoints": {...},
  "authentication": "JWT Bearer Token required for protected endpoints"
}
```

### 2. Health Check

Check API health status.

```
GET /health
```

**Response:**

```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2024-11-19T10:30:00.000Z",
  "models": ["llama3.2", "phi3", "mistral"],
  "gpu_config": {
    "type": "T4",
    "max_containers_per_model": 1,
    "idle_timeout": 600
  }
}
```

### 3. Submit Inference Job

Submit prompts for batch inference.

```
POST /submit
```

**Authentication:** Required (JWT)

**Request Body:**

```json
{
  "prompts": [
    {
      "prompt": "What is artificial intelligence?",
      "model": "llama3.2"
    },
    {
      "prompt": "Explain quantum computing",
      "model": "phi3"
    },
    {
      "prompt": "Write a haiku about technology",
      "model": "mistral"
    }
  ]
}
```

**Validation Rules:**
- `prompts`: Required array, 1-10,000 items
- `prompt`: Required string, 1-10,000 characters, non-empty
- `model`: Required string, must be supported model

**Response:**

```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "processing",
  "queued": {
    "llama3.2": 1,
    "phi3": 1,
    "mistral": 1
  },
  "total_prompts": 3,
  "message": "Processing 3 prompts across 3 models",
  "submitted_at": "2024-11-19T10:30:00.000Z"
}
```

**Status Codes:**
- `200`: Success
- `400`: Invalid request (unsupported model, invalid format)
- `401`: Unauthorized (invalid/missing token)
- `422`: Validation error

**Example:**

```bash
curl -X POST https://your-app.modal.run/submit \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "prompts": [
      {"prompt": "Explain AI", "model": "llama3.2"}
    ]
  }'
```

### 4. Get Results

Retrieve inference results for a job.

```
GET /results/{job_id}
```

**Authentication:** Required (JWT)

**Path Parameters:**
- `job_id`: UUID of the job (from /submit response)

**Response:**

```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "total_prompts": 3,
  "completed_prompts": 3,
  "failed_prompts": 0,
  "submitted_at": "2024-11-19T10:30:00.000Z",
  "completed_at": "2024-11-19T10:31:30.000Z",
  "results": [
    {
      "prompt_id": "550e8400-e29b-41d4-a716-446655440000_llama3.2_0",
      "prompt": "What is artificial intelligence?",
      "model": "llama3.2",
      "output": "Artificial intelligence (AI) refers to...",
      "status": "completed",
      "error": null,
      "timestamp": "2024-11-19T10:31:00.000Z"
    }
  ]
}
```

**Status Values:**
- `processing`: Job is still running
- `partial`: Some results available
- `completed`: All prompts completed
- `failed`: Job failed

**Result Status Values:**
- `completed`: Inference successful
- `error`: Inference failed

**Status Codes:**
- `200`: Success
- `401`: Unauthorized
- `404`: Job not found

**Example:**

```bash
curl -X GET https://your-app.modal.run/results/JOB_ID \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 5. List Models

Get list of supported models and configuration.

```
GET /models
```

**Authentication:** Required (JWT)

**Response:**

```json
{
  "supported_models": ["llama3.2", "phi3", "mistral"],
  "gpu_config": {
    "type": "T4",
    "max_containers_per_model": 1,
    "idle_timeout": 600
  },
  "total_models": 3
}
```

**Example:**

```bash
curl -X GET https://your-app.modal.run/models \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Error Responses

All errors follow this format:

```json
{
  "error": "Error Type",
  "message": "Human readable error message",
  "detail": "Detailed error information (dev only)",
  "timestamp": "2024-11-19T10:30:00.000Z"
}
```

### Common Errors

**401 Unauthorized:**

```json
{
  "error": "HTTP Error",
  "message": "Invalid token",
  "timestamp": "2024-11-19T10:30:00.000Z"
}
```

**400 Bad Request:**

```json
{
  "error": "HTTP Error",
  "message": "Unsupported model: gpt4. Supported models: llama3.2, phi3, mistral",
  "timestamp": "2024-11-19T10:30:00.000Z"
}
```

**404 Not Found:**

```json
{
  "error": "HTTP Error",
  "message": "Job not found",
  "timestamp": "2024-11-19T10:30:00.000Z"
}
```

**422 Validation Error:**

```json
{
  "detail": [
    {
      "loc": ["body", "prompts", 0, "prompt"],
      "msg": "ensure this value has at least 1 characters",
      "type": "value_error.any_str.min_length"
    }
  ]
}
```

**500 Internal Server Error:**

```json
{
  "error": "Internal Server Error",
  "message": "An unexpected error occurred",
  "timestamp": "2024-11-19T10:30:00.000Z"
}
```

## Rate Limits

Default rate limits (configurable):
- 30 requests per minute
- 500 requests per hour

When rate limit is exceeded:

```json
{
  "error": "Rate Limit Exceeded",
  "message": "Too many requests. Please try again later.",
  "retry_after": 60
}
```

## Best Practices

### 1. Batch Requests

Submit multiple prompts in one request:

```json
{
  "prompts": [
    {"prompt": "Prompt 1", "model": "llama3.2"},
    {"prompt": "Prompt 2", "model": "llama3.2"},
    {"prompt": "Prompt 3", "model": "phi3"}
  ]
}
```

### 2. Token Management

- Store tokens securely
- Refresh tokens before expiration
- Use environment variables for tokens
- Never commit tokens to version control

### 3. Error Handling

```python
import requests

try:
    response = requests.post(
        f"{API_URL}/submit",
        headers={"Authorization": f"Bearer {token}"},
        json={"prompts": prompts}
    )
    response.raise_for_status()
    result = response.json()
except requests.exceptions.HTTPError as e:
    if e.response.status_code == 401:
        # Refresh token
        pass
    elif e.response.status_code == 429:
        # Wait and retry
        pass
    else:
        # Handle other errors
        pass
```

### 4. Polling Results

```python
import time

def wait_for_results(job_id, timeout=300):
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        response = requests.get(
            f"{API_URL}/results/{job_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        result = response.json()
        
        if result["status"] in ["completed", "failed"]:
            return result
        
        time.sleep(5)  # Poll every 5 seconds
    
    raise TimeoutError("Job did not complete in time")
```

### 5. Concurrent Requests

Use async/await for concurrent submissions:

```python
import asyncio
import httpx

async def submit_job(prompts):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_URL}/submit",
            headers={"Authorization": f"Bearer {token}"},
            json={"prompts": prompts}
        )
        return response.json()

# Submit multiple jobs concurrently
results = await asyncio.gather(
    submit_job(prompts1),
    submit_job(prompts2),
    submit_job(prompts3)
)
```

## Code Examples

### Python

```python
import requests

API_URL = "https://your-app.modal.run"

# Get token
def get_token(username, password):
    response = requests.post(
        f"{API_URL}/token",
        json={"username": username, "password": password}
    )
    return response.json()["access_token"]

# Submit job
def submit_job(token, prompts):
    response = requests.post(
        f"{API_URL}/submit",
        headers={"Authorization": f"Bearer {token}"},
        json={"prompts": prompts}
    )
    return response.json()

# Get results
def get_results(token, job_id):
    response = requests.get(
        f"{API_URL}/results/{job_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    return response.json()

# Usage
token = get_token("admin", "password")
job = submit_job(token, [
    {"prompt": "What is AI?", "model": "llama3.2"}
])
results = get_results(token, job["job_id"])
```

### JavaScript/Node.js

```javascript
const axios = require('axios');

const API_URL = 'https://your-app.modal.run';

// Get token
async function getToken(username, password) {
  const response = await axios.post(`${API_URL}/token`, {
    username,
    password
  });
  return response.data.access_token;
}

// Submit job
async function submitJob(token, prompts) {
  const response = await axios.post(
    `${API_URL}/submit`,
    { prompts },
    {
      headers: { Authorization: `Bearer ${token}` }
    }
  );
  return response.data;
}

// Get results
async function getResults(token, jobId) {
  const response = await axios.get(
    `${API_URL}/results/${jobId}`,
    {
      headers: { Authorization: `Bearer ${token}` }
    }
  );
  return response.data;
}

// Usage
(async () => {
  const token = await getToken('admin', 'password');
  const job = await submitJob(token, [
    { prompt: 'What is AI?', model: 'llama3.2' }
  ]);
  const results = await getResults(token, job.job_id);
})();
```

### cURL

```bash
# Get token
curl -X POST https://your-app.modal.run/token \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"password"}'

# Submit job
curl -X POST https://your-app.modal.run/submit \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "prompts": [
      {"prompt": "What is AI?", "model": "llama3.2"}
    ]
  }'

# Get results
curl -X GET https://your-app.modal.run/results/JOB_ID \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Webhooks (Future)

Coming soon: Webhook support for job completion notifications.

## Interactive Documentation

Visit `/docs` for interactive Swagger UI documentation when the API is running.

Visit `/redoc` for ReDoc documentation.
