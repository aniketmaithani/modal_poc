#!/usr/bin/env python3
"""
Test API Script
Automated testing of the inference API endpoints
"""

import sys
import os
import json
import time
from typing import Optional

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import requests
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel

from src.config import settings
from src.auth import AuthHandler

console = Console()


class APITester:
    """API Testing Utility"""

    def __init__(self, api_url: str, token: Optional[str] = None):
        self.api_url = api_url.rstrip("/")
        self.token = token
        self.headers = {"Content-Type": "application/json"}
        if token:
            self.headers["Authorization"] = f"Bearer {token}"

    def test_health(self) -> bool:
        """Test health endpoint"""
        try:
            response = requests.get(f"{self.api_url}/health")
            response.raise_for_status()
            data = response.json()

            console.print("\n[green]✓ Health check passed[/green]")
            console.print(f"  Status: {data['status']}")
            console.print(f"  Version: {data['version']}")
            console.print(f"  Models: {', '.join(data['models'])}")
            return True

        except Exception as e:
            console.print(f"[red]✗ Health check failed: {str(e)}[/red]")
            return False

    def get_token(self, username: str, password: str) -> Optional[str]:
        """Get authentication token"""
        try:
            response = requests.post(
                f"{self.api_url}/token",
                json={"username": username, "password": password},
            )
            response.raise_for_status()
            data = response.json()

            console.print("\n[green]✓ Token obtained successfully[/green]")
            console.print(f"  Username: {data['username']}")
            console.print(f"  Expires in: {data['expires_in']} seconds")

            self.token = data["access_token"]
            self.headers["Authorization"] = f"Bearer {self.token}"

            return self.token

        except Exception as e:
            console.print(f"[red]✗ Token request failed: {str(e)}[/red]")
            return None

    def submit_job(self, prompts_file: str) -> Optional[str]:
        """Submit inference job"""
        try:
            with open(prompts_file) as f:
                data = json.load(f)

            console.print(f"\n[cyan]Submitting job with {len(data['prompts'])} prompts...[/cyan]")

            response = requests.post(
                f"{self.api_url}/submit", headers=self.headers, json=data
            )
            response.raise_for_status()
            result = response.json()

            console.print("\n[green]✓ Job submitted successfully[/green]")
            console.print(f"  Job ID: {result['job_id']}")
            console.print(f"  Status: {result['status']}")
            console.print(f"  Total prompts: {result['total_prompts']}")

            table = Table(title="Queued Prompts by Model", show_header=True)
            table.add_column("Model", style="cyan")
            table.add_column("Count", style="green", justify="right")

            for model, count in result["queued"].items():
                table.add_row(model, str(count))

            console.print(table)

            return result["job_id"]

        except Exception as e:
            console.print(f"[red]✗ Job submission failed: {str(e)}[/red]")
            if hasattr(e, "response") and e.response:
                console.print(f"[red]Response: {e.response.text}[/red]")
            return None

    def get_results(self, job_id: str, wait: bool = True) -> Optional[dict]:
        """Get job results"""
        try:
            if wait:
                console.print(f"\n[cyan]Waiting for results...[/cyan]")

                with Progress(
                    SpinnerColumn(),
                    TextColumn("[progress.description]{task.description}"),
                    console=console,
                ) as progress:
                    task = progress.add_task("Processing...", total=None)

                    while True:
                        response = requests.get(
                            f"{self.api_url}/results/{job_id}", headers=self.headers
                        )
                        response.raise_for_status()
                        result = response.json()

                        status = result["status"]
                        completed = result["completed_prompts"]
                        total = result["total_prompts"]

                        progress.update(
                            task,
                            description=f"Processing... ({completed}/{total}) - Status: {status}",
                        )

                        if status in ["completed", "failed"]:
                            break

                        time.sleep(5)
            else:
                response = requests.get(
                    f"{self.api_url}/results/{job_id}", headers=self.headers
                )
                response.raise_for_status()
                result = response.json()

            # Display results
            console.print("\n[green]✓ Results retrieved[/green]")
            console.print(f"  Job ID: {result['job_id']}")
            console.print(f"  Status: {result['status']}")
            console.print(f"  Completed: {result['completed_prompts']}/{result['total_prompts']}")
            console.print(f"  Failed: {result.get('failed_prompts', 0)}")

            if result["results"]:
                console.print(f"\n[cyan]Sample Results:[/cyan]")
                for i, res in enumerate(result["results"][:3]):
                    console.print(f"\n[yellow]Prompt {i+1}:[/yellow] {res['prompt'][:80]}...")
                    console.print(f"[yellow]Model:[/yellow] {res['model']}")
                    console.print(f"[yellow]Status:[/yellow] {res['status']}")
                    if res.get("output"):
                        console.print(f"[yellow]Output:[/yellow] {res['output'][:200]}...")

            return result

        except Exception as e:
            console.print(f"[red]✗ Failed to get results: {str(e)}[/red]")
            return None

    def list_models(self) -> bool:
        """List supported models"""
        try:
            response = requests.get(f"{self.api_url}/models", headers=self.headers)
            response.raise_for_status()
            data = response.json()

            console.print("\n[green]✓ Models retrieved[/green]")

            table = Table(title="Supported Models", show_header=True)
            table.add_column("#", style="cyan", justify="right")
            table.add_column("Model", style="green")

            for i, model in enumerate(data["supported_models"], 1):
                table.add_row(str(i), model)

            console.print(table)

            console.print(f"\n[cyan]GPU Configuration:[/cyan]")
            console.print(f"  Type: {data['gpu_config']['type']}")
            console.print(
                f"  Max containers: {data['gpu_config']['max_containers_per_model']}"
            )
            console.print(f"  Idle timeout: {data['gpu_config']['idle_timeout']}s")

            return True

        except Exception as e:
            console.print(f"[red]✗ Failed to list models: {str(e)}[/red]")
            return False


def main():
    """Main test function"""
    console.print(Panel.fit(
        "[bold cyan]Modal Inference API - Testing Tool[/bold cyan]",
        border_style="cyan"
    ))

    # Get API URL
    api_url = input("\nEnter API URL: ").strip()
    if not api_url:
        console.print("[red]API URL is required[/red]")
        sys.exit(1)

    tester = APITester(api_url)

    # Test health
    if not tester.test_health():
        console.print("[red]API health check failed. Exiting.[/red]")
        sys.exit(1)

    # Get credentials
    console.print("\n[bold cyan]Authentication[/bold cyan]")
    username = input("Username (default: admin): ").strip() or "admin"
    password = input("Password: ").strip()

    if not password:
        console.print("[red]Password is required[/red]")
        sys.exit(1)

    # Get token
    if not tester.get_token(username, password):
        console.print("[red]Authentication failed. Exiting.[/red]")
        sys.exit(1)

    # List models
    tester.list_models()

    # Submit job
    console.print("\n[bold cyan]Submit Inference Job[/bold cyan]")
    prompts_file = (
        input("Path to prompts JSON file (default: data/samples/sample_10.json): ").strip()
        or "data/samples/sample_10.json"
    )

    if not os.path.exists(prompts_file):
        console.print(f"[red]File not found: {prompts_file}[/red]")
        sys.exit(1)

    job_id = tester.submit_job(prompts_file)

    if not job_id:
        console.print("[red]Job submission failed. Exiting.[/red]")
        sys.exit(1)

    # Get results
    wait = input("\nWait for results? (y/n, default: y): ").strip().lower() != "n"
    tester.get_results(job_id, wait=wait)

    console.print("\n[bold green]✓ Testing complete![/bold green]\n")


if __name__ == "__main__":
    main()
