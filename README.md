# Modal Parallel Inference API

Submit JSON with prompts, get parallel inference across multiple models with auto-scaling.

## Architecture

```
JSON → Parse by Model → Model-Specific Queues → Parallel GPU Workers → Results
         ↓
    [llama3.2, phi3, mistral]
         ↓
    Queue per Model
         ↓
    GPU Container per Model (max 4 each)
         ↓
    Results returned as completed
```

## Features

✅ **Model-Specific Queues** - Separate queue per model  
✅ **Parallel Processing** - All models run simultaneously  
✅ **Auto-Scaling** - Up to 4 containers per model  
✅ **Streaming Results** - Get results as they complete  
✅ **GPU Limits** - Max 4 containers per model type  

## Setup

```bash
pip install modal requests

modal token new

modal deploy modal_app.py
```

Get URL: `https://username--prompt-inference-api-fastapi-app.modal.run`

Update `client.py` line 6 with your URL.

## JSON Format

```json
[
  {
    "prompt": "What is AI?",
    "model": "llama3.2"
  },
  {
    "prompt": "Explain quantum computing",
    "model": "phi3"
  },
  {
    "prompt": "Write code for sorting",
    "model": "mistral"
  }
]
```

## Supported Models

- `llama3.2` - Meta Llama 3.2 (T4 GPU, max 4 containers)
- `phi3` - Microsoft Phi-3 (T4 GPU, max 4 containers)
- `mistral` - Mistral 7B (T4 GPU, max 4 containers)

## Usage

### 1. Create Sample Data

```bash
python create_sample.py
```

Creates `sample_1000.json` with 1000 prompts (334 llama, 333 phi, 333 mistral).

### 2. Submit Job

```bash
python client.py sample_1000.json results.json
```

**Output:**
```
============================================================
Modal Inference API Client
============================================================

[1/3] Submitting: sample_1000.json
✓ Job submitted: 12345-abcd-...
  Total prompts: {'llama3.2': 334, 'phi3': 333, 'mistral': 333}

[2/3] Waiting for results...
Status: processing | Completed: 0/1000
Status: partial | Completed: 247/1000
Status: partial | Completed: 658/1000
Status: completed | Completed: 1000/1000

[3/3] Saving results: results.json

============================================================
✓ Complete! Results saved to results.json
============================================================
```

## API Endpoints

### POST /submit

Submit prompts for inference.

```bash
curl -X POST $API_URL/submit \
  -H "Content-Type: application/json" \
  -d @sample_1000.json
```

**Request:**
```json
{
  "prompts": [
    {"prompt": "text", "model": "llama3.2"},
    {"prompt": "text", "model": "phi3"}
  ]
}
```

**Response:**
```json
{
  "job_id": "uuid",
  "status": "processing",
  "queued": {
    "llama3.2": 334,
    "phi3": 333,
    "mistral": 333
  },
  "message": "Processing 1000 prompts across 3 models"
}
```

### GET /results/{job_id}

Get results (returns completed prompts, call repeatedly for updates).

```bash
curl $API_URL/results/{job_id}
```

**Response:**
```json
{
  "job_id": "uuid",
  "status": "partial",
  "total_prompts": 1000,
  "completed_prompts": 247,
  "results": [
    {
      "prompt_id": "uuid_llama3.2_0",
      "prompt": "What is AI?",
      "model": "llama3.2",
      "output": "Artificial intelligence is...",
      "status": "completed",
      "timestamp": "2024-11-18T12:00:00"
    }
  ]
}
```

**Status Values:**
- `processing` - No results yet
- `partial` - Some results available
- `completed` - All prompts processed

### GET /models

List supported models.

```bash
curl $API_URL/models
```

## How It Works

### 1. Submit Phase

```python
# Parse JSON and group by model
llama_prompts = [p for p in prompts if p['model'] == 'llama3.2']
phi_prompts = [p for p in prompts if p['model'] == 'phi3']
mistral_prompts = [p for p in prompts if p['model'] == 'mistral']

# Add to model-specific queues
llama_queue.put(llama_prompts)
phi_queue.put(phi_prompts)
mistral_queue.put(mistral_prompts)

# Spawn workers for each model (parallel)
process_llama_queue.spawn(job_id)
process_phi_queue.spawn(job_id)
process_mistral_queue.spawn(job_id)
```

### 2. Processing Phase

Each model has:
- **Dedicated Queue** - Only prompts for that model
- **Dedicated Service** - Ollama container with model loaded
- **GPU Limit** - Max 4 containers per model
- **Parallel Execution** - All models run simultaneously

Example with 1000 prompts (334 llama, 333 phi, 333 mistral):
- 3 queues active simultaneously
- Up to 12 GPU containers total (4×3 models)
- All models process in parallel
- Results saved as completed

### 3. Results Phase

```python
# Results saved per model
/results/{job_id}_llama3.2_results.json
/results/{job_id}_phi3_results.json
/results/{job_id}_mistral_results.json

# API merges all results
GET /results/{job_id}  # Returns all completed
```

## Configuration

Edit `modal_app.py` lines 12-16:

```python
SUPPORTED_MODELS = {
    "llama3.2": {"gpu": "T4", "max_containers": 4},
    "phi3": {"gpu": "T4", "max_containers": 4},
    "mistral": {"gpu": "T4", "max_containers": 4}
}
```

**Add New Model:**

```python
# 1. Add to config
SUPPORTED_MODELS["qwen2.5"] = {"gpu": "T4", "max_containers": 4}

# 2. Create service class
@app.cls(gpu="T4", concurrency_limit=4)
class QwenService:
    @modal.enter()
    def start(self):
        # Start Ollama, pull model
        pass
    
    @modal.method()
    def infer(self, prompt: str) -> str:
        # Run inference
        pass

# 3. Add queue
qwen_queue = modal.Queue.from_name("qwen-queue", create_if_missing=True)
MODEL_QUEUES["qwen2.5"] = qwen_queue

# 4. Add worker function
@app.function()
def process_qwen_queue(job_id: str):
    service = QwenService()
    _process_model_queue(job_id, "qwen2.5", qwen_queue, service)
```

## Performance

**Example: 1000 prompts (334/333/333 split)**

With 4 containers per model:
- Total GPU containers: 12 (4 llama + 4 phi + 4 mistral)
- Inference time: ~3 sec/prompt
- Parallel capacity: 12 containers
- Estimated time: (334/4) × 3 = ~250 seconds = 4 minutes

**Scaling:**
- Increase `max_containers` for faster processing
- Decrease for cost control
- Models scale independently

## Cost Estimate

**GPU Costs (T4):**
- $0.60/hour per container
- Max 12 containers (4 per model)
- Max rate: $7.20/hour

**Example Job (1000 prompts, 4 min):**
- Duration: 4 minutes = 0.067 hours
- Cost: 12 × $0.60 × 0.067 = ~$0.48

## Monitoring

```bash
# View logs
modal app logs prompt-inference-api

# Check containers
modal container list

# App stats
modal app stats prompt-inference-api
```

## Files

- `modal_app.py` - Main Modal application
- `client.py` - Python API client
- `create_sample.py` - Generate test JSON
- `sample_1000.json` - 1000 test prompts

## Example Output

`results.json`:
```json
{
  "job_id": "12345-abcd",
  "status": "completed",
  "total_prompts": 1000,
  "completed_prompts": 1000,
  "results": [
    {
      "prompt_id": "12345_llama3.2_0",
      "prompt": "What is AI?",
      "model": "llama3.2",
      "output": "Artificial intelligence refers to...",
      "status": "completed",
      "timestamp": "2024-11-18T12:00:00.123Z"
    }
  ]
}
```

## Troubleshooting

### Model Not Found

Ensure model name exact:
- `llama3.2` ✓
- `llama-3.2` ✗

### Slow Processing

Increase containers:
```python
"max_containers": 8  # More parallel processing
```

### GPU OOM

Use smaller model or bigger GPU:
```python
"gpu": "A10G"  # More memory
```

## Advanced: Direct Queue Access

```python
import modal

app = modal.App.lookup("prompt-inference-api")
llama_queue = modal.Queue.from_name("llama-queue")

# Add to queue directly
llama_queue.put(("job_id", "prompt_id", "prompt text"))

# Check queue length
print(llama_queue.len())
```
