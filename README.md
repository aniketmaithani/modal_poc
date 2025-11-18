# Modal Parallel Inference API

Submit JSON with prompts, get parallel inference across 3 models with configurable GPU limits.

## Configuration

Edit `modal_app.py` lines 14-18:

```python
GPU_CONFIG = {
    "type": "T4",                    # GPU: "T4", "A10G", "A100-40GB"
    "max_containers_per_model": 1,   # Max containers per model
    "idle_timeout": 600              # Keep warm 10 min
}

SUPPORTED_MODELS = ["llama3.2", "phi3", "mistral"]
```

**Default: 1 container per model = 3 total GPU containers**

## Setup

```bash
pip install modal requests

modal token new

modal deploy modal_app.py
```

Get URL: `https://username--prompt-inference-api-fastapi-app.modal.run`

Update `client.py` line 6 with your URL.

## JSON Format

**Correct format (wrapped in "prompts" key):**

```json
{
  "prompts": [
    {"prompt": "What is AI?", "model": "llama3.2"},
    {"prompt": "Explain quantum computing", "model": "phi3"},
    {"prompt": "Write a haiku", "model": "mistral"}
  ]
}
```

**Note:** JSON must have `"prompts"` wrapper, not just an array.

## Quick Test (10 Prompts)

```bash
# Create sample
python create_sample_10.py

# Run
python client.py sample_10.json results.json
```

**Output:**
```
============================================================
Modal Inference API Client
============================================================

[1/3] Submitting: sample_10.json
✓ Job submitted: abc-123-def
  Total prompts: {'llama3.2': 4, 'phi3': 3, 'mistral': 3}

[2/3] Waiting for results...
Status: processing | Completed: 0/10
Status: partial | Completed: 3/10
Status: partial | Completed: 7/10
Status: completed | Completed: 10/10

[3/3] Saving results: results.json

============================================================
✓ Complete! Results saved to results.json
============================================================
```

## API Endpoints

### POST /submit

```bash
curl -X POST $API_URL/submit \
  -H "Content-Type: application/json" \
  -d @sample_10.json
```

**Response:**
```json
{
  "job_id": "abc-123-def",
  "status": "processing",
  "queued": {
    "llama3.2": 4,
    "phi3": 3,
    "mistral": 3
  },
  "message": "Processing 10 prompts across 3 models"
}
```

### GET /results/{job_id}

```bash
curl $API_URL/results/abc-123-def
```

**Response:**
```json
{
  "job_id": "abc-123-def",
  "status": "completed",
  "total_prompts": 10,
  "completed_prompts": 10,
  "results": [
    {
      "prompt_id": "abc-123-def_llama3.2_0",
      "prompt": "What is AI?",
      "model": "llama3.2",
      "output": "Artificial intelligence...",
      "status": "completed",
      "timestamp": "2024-11-18T12:00:00"
    }
  ]
}
```

### GET /

View configuration:

```bash
curl $API_URL/
```

**Response:**
```json
{
  "service": "Prompt Inference API",
  "gpu_config": {
    "type": "T4",
    "max_containers_per_model": 1,
    "idle_timeout": 600
  },
  "supported_models": ["llama3.2", "phi3", "mistral"]
}
```

## How It Works

### With 10 Prompts Split 4/3/3

```
Sample JSON (10 prompts)
    ↓
Parse by model
    ↓
llama3.2: 4 prompts → llama_queue → LlamaService (1 container)
phi3: 3 prompts     → phi_queue   → PhiService (1 container)
mistral: 3 prompts  → mistral_queue → MistralService (1 container)
    ↓
All 3 models process in parallel
    ↓
Results saved as completed
```

**Timeline (max_containers_per_model=1):**
- 3 GPU containers spawn (1 per model)
- All 3 models run simultaneously
- llama processes 4 prompts sequentially
- phi processes 3 prompts sequentially
- mistral processes 3 prompts sequentially
- Total time ≈ max(4,3,3) × 3 sec = ~12 seconds

**Scale Up (max_containers_per_model=2):**
- 6 GPU containers total (2 per model)
- llama: 2 containers handle 2 prompts each
- phi: 2 containers handle 1.5 prompts each
- mistral: 2 containers handle 1.5 prompts each
- Total time ≈ 6 seconds (2× faster)

## Configuration Examples

### Testing (1 container per model)
```python
GPU_CONFIG = {
    "type": "T4",
    "max_containers_per_model": 1,
    "idle_timeout": 600
}
```
- Total: 3 GPU containers
- Cost: ~$1.80/hour max

### Production (4 containers per model)
```python
GPU_CONFIG = {
    "type": "T4",
    "max_containers_per_model": 4,
    "idle_timeout": 600
}
```
- Total: 12 GPU containers
- Cost: ~$7.20/hour max

### Large Models (A10G)
```python
GPU_CONFIG = {
    "type": "A10G",
    "max_containers_per_model": 2,
    "idle_timeout": 600
}
```
- Total: 6 A10G containers
- Better for 13B+ models

### CPU Only (No GPU Cost)
```python
GPU_CONFIG = {
    "type": None,
    "max_containers_per_model": 5,
    "idle_timeout": 300
}
```
- No GPU cost
- Slower inference

## Large Scale Test (1000 Prompts)

```bash
# Create 1000 prompts
python create_sample.py

# Run (334 llama, 333 phi, 333 mistral)
python client.py sample_1000.json results.json
```

**With max_containers_per_model=1:**
- Time: ~16-17 minutes
- Cost: ~$0.90

**With max_containers_per_model=4:**
- Time: ~4-5 minutes
- Cost: ~$1.20

## Files

- `modal_app.py` - Main Modal app (configure here)
- `client.py` - API client
- `create_sample_10.py` - Generate 10 test prompts
- `create_sample.py` - Generate 1000 test prompts
- `sample_10.json` - 10 prompts (4/3/3 split)
- `sample_1000.json` - 1000 prompts (334/333/333 split)

## Monitoring

```bash
# View logs
modal app logs prompt-inference-api

# Check active containers
modal container list

# Stop app
modal app stop prompt-inference-api
```

## Troubleshooting

### Job ID not returned

Check `/submit` response - `job_id` is in JSON response:
```json
{"job_id": "abc-123", "status": "processing", ...}
```

### Slow with 1 container

Increase `max_containers_per_model`:
```python
"max_containers_per_model": 4  # 4× faster
```

### GPU OOM

Use smaller models or bigger GPU:
```python
"type": "A10G"  # More memory
```

Or use quantized models:
- `llama3.2:1b` instead of `llama3.2`
- `phi3:mini` instead of `phi3`

## Cost Control

**Per Container Costs:**
- T4: $0.60/hour
- A10G: $1.10/hour
- A100-40GB: $3.00/hour

**With max_containers_per_model=1:**
- Max: 3 containers
- Max rate: 3 × $0.60 = $1.80/hour
- Idle timeout stops after 10min

**Reduce Costs:**
1. Keep `max_containers_per_model=1` for testing
2. Lower `idle_timeout` (stops sooner)
3. Use CPU: `"type": None`
