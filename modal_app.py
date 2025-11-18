import json
import uuid
from datetime import datetime
from typing import Dict, List, Optional

import modal
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

app = modal.App("prompt-inference-api")

# ============================================================================
# CONFIGURATION - Change these settings
# ============================================================================

GPU_CONFIG = {
    "type": "T4",  # GPU type: "T4", "A10G", "A100-40GB"
    "max_containers_per_model": 1,  # Max containers per model (1 for testing)
    "idle_timeout": 600,  # Keep warm 10 min
}

SUPPORTED_MODELS = ["llama3.2", "phi3", "mistral"]

# ============================================================================

# Image with Ollama
ollama_image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("curl")
    .run_commands(
        "curl -fsSL https://ollama.com/install.sh | sh", "mkdir -p /root/.ollama"
    )
    .pip_install("fastapi", "pydantic", "ollama")
)

# Volumes and Queues
results_volume = modal.Volume.from_name("inference-results", create_if_missing=True)

# Model-specific queues
llama_queue = modal.Queue.from_name("llama-queue", create_if_missing=True)
phi_queue = modal.Queue.from_name("phi-queue", create_if_missing=True)
mistral_queue = modal.Queue.from_name("mistral-queue", create_if_missing=True)

MODEL_QUEUES = {"llama3.2": llama_queue, "phi3": phi_queue, "mistral": mistral_queue}


# Pydantic models
class PromptRequest(BaseModel):
    prompt: str
    model: str


class InferenceJob(BaseModel):
    prompts: List[PromptRequest]


class InferenceResult(BaseModel):
    prompt_id: str
    prompt: str
    model: str
    output: Optional[str] = None
    status: str
    timestamp: str


# Model-specific Ollama services
@app.cls(
    image=ollama_image,
    gpu=GPU_CONFIG["type"],
    container_idle_timeout=GPU_CONFIG["idle_timeout"],
    concurrency_limit=GPU_CONFIG["max_containers_per_model"],
)
class LlamaService:
    @modal.enter()
    def start(self):
        import subprocess
        import time

        self.process = subprocess.Popen(
            ["ollama", "serve"], stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        time.sleep(5)
        subprocess.run(["ollama", "pull", "llama3.2"], check=True, timeout=300)
        print("✓ Llama service ready")

    @modal.method()
    def infer(self, prompt: str) -> str:
        import ollama

        response = ollama.chat(
            model="llama3.2", messages=[{"role": "user", "content": prompt}]
        )
        return response["message"]["content"]

    @modal.exit()
    def stop(self):
        if hasattr(self, "process"):
            self.process.terminate()


@app.cls(
    image=ollama_image,
    gpu=GPU_CONFIG["type"],
    container_idle_timeout=GPU_CONFIG["idle_timeout"],
    concurrency_limit=GPU_CONFIG["max_containers_per_model"],
)
class PhiService:
    @modal.enter()
    def start(self):
        import subprocess
        import time

        self.process = subprocess.Popen(
            ["ollama", "serve"], stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        time.sleep(5)
        subprocess.run(["ollama", "pull", "phi3"], check=True, timeout=300)
        print("✓ Phi service ready")

    @modal.method()
    def infer(self, prompt: str) -> str:
        import ollama

        response = ollama.chat(
            model="phi3", messages=[{"role": "user", "content": prompt}]
        )
        return response["message"]["content"]

    @modal.exit()
    def stop(self):
        if hasattr(self, "process"):
            self.process.terminate()


@app.cls(
    image=ollama_image,
    gpu=GPU_CONFIG["type"],
    container_idle_timeout=GPU_CONFIG["idle_timeout"],
    concurrency_limit=GPU_CONFIG["max_containers_per_model"],
)
class MistralService:
    @modal.enter()
    def start(self):
        import subprocess
        import time

        self.process = subprocess.Popen(
            ["ollama", "serve"], stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        time.sleep(5)
        subprocess.run(["ollama", "pull", "mistral"], check=True, timeout=300)
        print("✓ Mistral service ready")

    @modal.method()
    def infer(self, prompt: str) -> str:
        import ollama

        response = ollama.chat(
            model="mistral", messages=[{"role": "user", "content": prompt}]
        )
        return response["message"]["content"]

    @modal.exit()
    def stop(self):
        if hasattr(self, "process"):
            self.process.terminate()


MODEL_SERVICES = {
    "llama3.2": LlamaService,
    "phi3": PhiService,
    "mistral": MistralService,
}


# Queue workers - one per model
@app.function(image=ollama_image, volumes={"/results": results_volume}, timeout=7200)
def process_llama_queue(job_id: str):
    """Process Llama prompts from queue"""
    import json

    service = LlamaService()
    results = []

    # Process all prompts for this model from queue
    while True:
        try:
            item = llama_queue.get(block=False)
            if item is None:
                break

            job_id_check, prompt_id, prompt = item
            if job_id_check != job_id:
                llama_queue.put(item)
                break

            print(f"Processing llama3.2: {prompt_id}")

            try:
                output = service.infer.remote(prompt)
                status = "completed"
            except Exception as e:
                output = f"Error: {str(e)}"
                status = "error"

            results.append(
                {
                    "prompt_id": prompt_id,
                    "prompt": prompt,
                    "model": "llama3.2",
                    "output": output,
                    "status": status,
                    "timestamp": datetime.utcnow().isoformat(),
                }
            )

        except Exception:
            break

    # Save results
    if results:
        result_file = f"/results/{job_id}_llama3.2_results.json"
        with open(result_file, "w") as f:
            json.dump(results, f, indent=2)
        results_volume.commit()
        print(f"✓ Saved {len(results)} results for llama3.2")


@app.function(image=ollama_image, volumes={"/results": results_volume}, timeout=7200)
def process_phi_queue(job_id: str):
    """Process Phi prompts from queue"""
    import json

    service = PhiService()
    results = []

    # Process all prompts for this model from queue
    while True:
        try:
            item = phi_queue.get(block=False)
            if item is None:
                break

            job_id_check, prompt_id, prompt = item
            if job_id_check != job_id:
                phi_queue.put(item)
                break

            print(f"Processing phi3: {prompt_id}")

            try:
                output = service.infer.remote(prompt)
                status = "completed"
            except Exception as e:
                output = f"Error: {str(e)}"
                status = "error"

            results.append(
                {
                    "prompt_id": prompt_id,
                    "prompt": prompt,
                    "model": "phi3",
                    "output": output,
                    "status": status,
                    "timestamp": datetime.utcnow().isoformat(),
                }
            )

        except Exception:
            break

    # Save results
    if results:
        result_file = f"/results/{job_id}_phi3_results.json"
        with open(result_file, "w") as f:
            json.dump(results, f, indent=2)
        results_volume.commit()
        print(f"✓ Saved {len(results)} results for phi3")


@app.function(image=ollama_image, volumes={"/results": results_volume}, timeout=7200)
def process_mistral_queue(job_id: str):
    """Process Mistral prompts from queue"""
    import json

    service = MistralService()
    results = []

    # Process all prompts for this model from queue
    while True:
        try:
            item = mistral_queue.get(block=False)
            if item is None:
                break

            job_id_check, prompt_id, prompt = item
            if job_id_check != job_id:
                mistral_queue.put(item)
                break

            print(f"Processing mistral: {prompt_id}")

            try:
                output = service.infer.remote(prompt)
                status = "completed"
            except Exception as e:
                output = f"Error: {str(e)}"
                status = "error"

            results.append(
                {
                    "prompt_id": prompt_id,
                    "prompt": prompt,
                    "model": "mistral",
                    "output": output,
                    "status": status,
                    "timestamp": datetime.utcnow().isoformat(),
                }
            )

        except Exception:
            break

    # Save results
    if results:
        result_file = f"/results/{job_id}_mistral_results.json"
        with open(result_file, "w") as f:
            json.dump(results, f, indent=2)
        results_volume.commit()
        print(f"✓ Saved {len(results)} results for mistral")


# FastAPI
web_app = FastAPI()


@app.function(
    image=ollama_image,
    volumes={"/results": results_volume},
    allow_concurrent_inputs=100,
)
@modal.asgi_app()
def fastapi_app():
    @web_app.get("/")
    def root():
        return {
            "service": "Prompt Inference API",
            "gpu_config": GPU_CONFIG,
            "supported_models": SUPPORTED_MODELS,
            "endpoints": {
                "submit": "POST /submit",
                "results": "GET /results/{job_id}",
                "models": "GET /models",
            },
        }

    @web_app.post("/submit")
    def submit_job(job: InferenceJob):
        """Submit prompts for inference"""

        job_id = str(uuid.uuid4())

        # Parse and group by model
        model_prompts = {}
        for idx, req in enumerate(job.prompts):
            if req.model not in SUPPORTED_MODELS:
                raise HTTPException(400, f"Unsupported model: {req.model}")

            if req.model not in model_prompts:
                model_prompts[req.model] = []

            prompt_id = f"{job_id}_{req.model}_{idx}"
            model_prompts[req.model].append((job_id, prompt_id, req.prompt))

        # Queue prompts by model
        queued_counts = {}
        for model, prompts in model_prompts.items():
            queue = MODEL_QUEUES[model]
            for item in prompts:
                queue.put(item)
            queued_counts[model] = len(prompts)

        # Spawn workers for each model
        if "llama3.2" in model_prompts:
            process_llama_queue.spawn(job_id)
        if "phi3" in model_prompts:
            process_phi_queue.spawn(job_id)
        if "mistral" in model_prompts:
            process_mistral_queue.spawn(job_id)

        # Save job metadata
        import os

        os.makedirs("/results", exist_ok=True)

        metadata = {
            "job_id": job_id,
            "status": "processing",
            "submitted_at": datetime.utcnow().isoformat(),
            "total_prompts": len(job.prompts),
            "models": queued_counts,
        }

        with open(f"/results/{job_id}_metadata.json", "w") as f:
            json.dump(metadata, f, indent=2)
        results_volume.commit()

        return {
            "job_id": job_id,
            "status": "processing",
            "queued": queued_counts,
            "message": f"Processing {len(job.prompts)} prompts across {len(model_prompts)} models",
        }

    @web_app.get("/results/{job_id}")
    def get_results(job_id: str):
        """Get results for a job (returns completed prompts)"""
        import os

        results_volume.reload()

        # Check if job exists
        metadata_file = f"/results/{job_id}_metadata.json"
        if not os.path.exists(metadata_file):
            raise HTTPException(404, "Job not found")

        with open(metadata_file) as f:
            metadata = json.load(f)

        # Collect all results
        all_results = []
        for model in SUPPORTED_MODELS:
            result_file = f"/results/{job_id}_{model}_results.json"
            if os.path.exists(result_file):
                with open(result_file) as f:
                    results = json.load(f)
                    all_results.extend(results)

        # Determine status
        total = metadata["total_prompts"]
        completed = len(all_results)

        if completed == 0:
            status = "processing"
        elif completed < total:
            status = "partial"
        else:
            status = "completed"

        return {
            "job_id": job_id,
            "status": status,
            "total_prompts": total,
            "completed_prompts": completed,
            "results": all_results,
        }

    @web_app.get("/models")
    def list_models():
        """List supported models and config"""
        return {"supported_models": SUPPORTED_MODELS, "gpu_config": GPU_CONFIG}

    return web_app
