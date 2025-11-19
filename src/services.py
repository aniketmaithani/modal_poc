"""
Inference Services Module
Model-specific inference service classes for Ollama models
"""

import modal
import subprocess
import time
from typing import Optional

import sys

# Check if being imported from a package context
if '.' in __name__:
    from .config import settings
    from .logger import get_logger
else:
    from config import settings
    from logger import get_logger


class BaseInferenceService:
    """Base class for inference services"""

    def __init__(self, model_name: str):
        self.model_name = model_name
        self.process: Optional[subprocess.Popen] = None

    def start(self):
        """Start Ollama service and pull model"""
        try:
            logger.info(f"Starting {self.model_name} service...")

            # Start Ollama server
            self.process = subprocess.Popen(
                ["ollama", "serve"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

            # Wait for server to be ready
            time.sleep(5)

            # Pull the model
            logger.info(f"Pulling {self.model_name} model...")
            subprocess.run(
                ["ollama", "pull", self.model_name],
                check=True,
                timeout=300,
            )

            logger.info(f"✓ {self.model_name} service ready")

        except Exception as e:
            get_logger().error(f"Failed to start {self.model_name} service: {str(e)}")
            raise

    def infer(self, prompt: str) -> str:
        """
        Run inference on a prompt
        
        Args:
            prompt: Input prompt text
            
        Returns:
            Model output string
        """
        import ollama

        try:
            get_logger().debug(
                f"Running inference",
                model=self.model_name,
                prompt_length=len(prompt),
            )

            response = ollama.chat(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
            )

            output = response["message"]["content"]

            get_logger().debug(
                f"Inference completed",
                model=self.model_name,
                output_length=len(output),
            )

            return output

        except Exception as e:
            get_logger().error(
                f"Inference failed",
                model=self.model_name,
                error=str(e),
            )
            raise

    def stop(self):
        """Stop the Ollama service"""
        if hasattr(self, "process") and self.process:
            try:
                self.process.terminate()
                get_logger().info(f"Stopped {self.model_name} service")
            except Exception as e:
                get_logger().error(f"Error stopping {self.model_name} service: {str(e)}")


# Helper function to create service classes dynamically
def create_service_class(model_name: str, app: modal.App, image: modal.Image):
    """
    Create a Modal service class for a specific model
    
    Args:
        model_name: Name of the model
        app: Modal App instance
        image: Modal Image with dependencies
        
    Returns:
        Modal service class
    """

    @app.cls(
        image=image,
        gpu=settings.modal.gpu_type,
        scaledown_window=settings.modal.idle_timeout,
        max_containers=settings.modal.max_containers_per_model,
        serialized=True,
    )
    class ModelService(BaseInferenceService):
        def __init__(self):
            super().__init__(model_name)

        @modal.enter()
        def start_service(self):
            self.start()

        @modal.method()
        def run_inference(self, prompt: str) -> str:
            return self.infer(prompt)

        @modal.exit()
        def stop_service(self):
            self.stop()

    # Set a meaningful class name
    ModelService.__name__ = f"{model_name.replace('.', '_').capitalize()}Service"

    return ModelService