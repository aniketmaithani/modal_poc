"""
Queue Workers Module
Process inference jobs from model-specific queues
"""

import json
from datetime import datetime
from typing import Dict, Any

import modal

import sys

# Check if being imported from a package context
if '.' in __name__:
    from .config import settings
    from .logger import get_logger, log_inference_start, log_inference_complete, log_error
else:
    from config import settings
    from logger import get_logger, log_inference_start, log_inference_complete, log_error


def create_queue_worker(
    model_name: str,
    app: modal.App,
    image: modal.Image,
    queue_name: str,
    results_volume: modal.Volume,
):
    """
    Create a queue worker function for a specific model
    
    Args:
        model_name: Name of the model
        app: Modal App instance
        image: Modal Image with dependencies
        queue_name: Name of the Modal Queue for this model
        results_volume: Modal Volume for storing results
        
    Returns:
        Modal function that processes the queue
    """
    
    # Create unique function name
    func_name = f"process_{model_name.replace('.', '_')}_queue"

    @app.function(
        image=image,
        volumes={"/results": results_volume},
        timeout=settings.modal.worker_timeout,
        serialized=True,
        name=func_name,
    )
    def process_queue(job_id: str):
        """Process prompts from queue for this model"""

        # Get queue by name inside the function
        queue = modal.Queue.from_name(queue_name)
        
        # Import ollama here to run inference
        import ollama

        get_logger().info(
            f"Queue worker started for {model_name}",
            job_id=job_id,
            model=model_name,
        )

        results = []
        processed_count = 0
        error_count = 0
        start_time = datetime.utcnow()

        # Process all prompts for this model from queue
        while True:
            try:
                # Get item from queue (non-blocking)
                item = queue.get(block=False)

                if item is None:
                    get_logger().debug(f"Queue empty for {model_name}", job_id=job_id)
                    break

                job_id_check, prompt_id, prompt = item

                # Check if this item belongs to our job
                if job_id_check != job_id:
                    # Put it back for another worker
                    queue.put(item)
                    break

                get_logger().info(
                    f"Processing prompt",
                    job_id=job_id,
                    prompt_id=prompt_id,
                    model=model_name,
                )

                # Run inference using Ollama directly
                try:
                    response = ollama.chat(
                        model=model_name,
                        messages=[{"role": "user", "content": prompt}],
                    )
                    output = response["message"]["content"]
                    status = "completed"
                    error_msg = None
                    processed_count += 1

                    get_logger().info(
                        f"Prompt completed successfully",
                        job_id=job_id,
                        prompt_id=prompt_id,
                        model=model_name,
                    )

                except Exception as e:
                    output = None
                    status = "error"
                    error_msg = str(e)
                    error_count += 1

                    log_error(
                        "inference_error",
                        f"Failed to process prompt {prompt_id}",
                        job_id=job_id,
                        model=model_name,
                        error=str(e),
                    )

                # Store result
                result = {
                    "prompt_id": prompt_id,
                    "prompt": prompt,
                    "model": model_name,
                    "output": output,
                    "status": status,
                    "error": error_msg,
                    "timestamp": datetime.utcnow().isoformat(),
                }
                results.append(result)

            except Exception as e:
                # Queue is empty or other error
                get_logger().debug(
                    f"Queue processing stopped",
                    job_id=job_id,
                    model=model_name,
                    reason=str(e),
                )
                break

        # Save results if we processed any
        if results:
            try:
                result_file = f"/results/{job_id}_{model_name}_results.json"
                with open(result_file, "w") as f:
                    json.dump(results, f, indent=2)

                results_volume.commit()

                duration = (datetime.utcnow() - start_time).total_seconds()

                log_inference_complete(
                    job_id=job_id,
                    model=model_name,
                    duration_s=duration,
                    success=(error_count == 0),
                    processed=processed_count,
                    errors=error_count,
                )

                get_logger().info(
                    f"✓ Saved {len(results)} results for {model_name}",
                    job_id=job_id,
                    model=model_name,
                    total_results=len(results),
                    successful=processed_count,
                    failed=error_count,
                )

            except Exception as e:
                log_error(
                    "result_save_error",
                    f"Failed to save results for {model_name}",
                    job_id=job_id,
                    model=model_name,
                    error=str(e),
                )

        else:
            get_logger().warning(
                f"No results to save for {model_name}",
                job_id=job_id,
                model=model_name,
            )

    return process_queue