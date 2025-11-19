#!/usr/bin/env python3
"""
Generate JWT Token
Utility script to generate authentication tokens for API access
"""

import sys
import os
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.config import settings
from src.auth import AuthHandler
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()


def main():
    """Generate JWT token for API access"""

    console.print("\n[bold cyan]🔐 JWT Token Generator[/bold cyan]\n")

    # Get credentials
    username = input("Username (default: admin): ").strip() or settings.admin.username
    password = input("Password: ").strip()

    if not password:
        console.print("[red]❌ Password is required[/red]")
        sys.exit(1)

    # Authenticate
    user = AuthHandler.authenticate_user(username, password)

    if not user:
        console.print("[red]❌ Authentication failed - Invalid credentials[/red]")
        sys.exit(1)

    # Generate token
    token = AuthHandler.create_access_token(
        data={
            "sub": user["username"],
            "role": user["role"],
            "permissions": user["permissions"],
        }
    )

    # Display token information
    console.print("\n[bold green]✓ Token generated successfully![/bold green]\n")

    table = Table(title="Token Information", show_header=True, header_style="bold magenta")
    table.add_column("Field", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Username", user["username"])
    table.add_row("Role", user["role"])
    table.add_row("Expires In", f"{settings.jwt.access_token_expire_minutes} minutes")
    table.add_row("Generated At", datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"))

    console.print(table)

    # Display token
    console.print("\n[bold yellow]Access Token:[/bold yellow]")
    console.print(Panel(token, border_style="green", expand=False))

    # Usage example
    console.print("\n[bold cyan]Usage Example:[/bold cyan]")
    console.print('[green]curl -X POST $API_URL/submit \\[/green]')
    console.print(f'[green]  -H "Authorization: Bearer {token[:50]}..." \\[/green]')
    console.print('[green]  -H "Content-Type: application/json" \\[/green]')
    console.print('[green]  -d @sample_data.json[/green]\n')


if __name__ == "__main__":
    main()
