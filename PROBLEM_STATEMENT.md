## Problem Statement

Design and implement a **scalable API service using [modal.com](https://modal.com)** for cloud-based batched model inference, with built-in queueing and parallel processing. The system should support the following workflow and requirements:

### Requirements

1. **Input Structure:**  
   The service receives a JSON file with objects of the form:  
   ```json
   {"prompt": "<prompt text>", "model": "<model_name>"}
   ```
   Multiple model names may be present in the JSON.

2. **Dynamic Model Routing:**  
   - Parse the input JSON and extract the set of unique model names present.
   - Group prompts according to their requested model.

3. **Batch and Queue Processing:**  
   - For large payloads, use queueing to efficiently batch and process prompts model-wise.
   - Leverage Modal.com Queues for distributed, scalable FIFO queuing per model.

4. **Cloud Inference and Autoscaling:**  
   - For each distinct model, submit all associated prompts in parallel using Modal batch processing (e.g., `.spawn_map`).
   - Modal should automatically provision resources (containers/workers) for each model’s workload to run in the cloud.

5. **API Design:**  
   - Implement an endpoint `/submit` to accept the JSON file for inference.
   - Implement an endpoint `/results` to fetch completed model outputs. Output results as soon as the corresponding inference is finished—don’t wait for all jobs.

6. **Parallelism and Scalability:**  
   - Support high parallelism (e.g., 1000 prompts in a batch).
   - System should scale based on demand, returning outputs asynchronously.

### Summary of Flow

- User submits JSON file with prompts and model names via `/submit`.
- API parses JSON, routes prompts by model, batches, and queues them for cloud processing.
- Modal.com runs inference jobs in parallel per model, leveraging autoscaling.
- Results are made available and streamed back through `/results`, as each prompt is processed.
