import typer
import httpx
import time
from rich.console import Console
from rich.live import Live
from rich.table import Table
from cli.config import get_api_url

console = Console()
app = typer.Typer(help="Monitor backup and restore jobs.")


@app.command("status")
def job_status(
    job_id: str = typer.Argument(..., help="Job ID to check"),
    watch: bool = typer.Option(False, "--watch", "-w", help="Poll until completion"),
):
    """Check the status of a job."""
    api_url = get_api_url()

    def get_status():
        with httpx.Client() as client:
            try:
                response = client.get(f"{api_url}/jobs/{job_id}/status")
                if response.status_code == 200:
                    return response.json()
            except Exception:
                pass
        return None

    if not watch:
        status_data = get_status()
        if status_data:
            status = status_data.get("status", "UNKNOWN")
            color = {
                "PENDING": "yellow",
                "RUNNING": "blue",
                "SUCCEEDED": "green",
                "FAILED": "red",
                "RETRYING": "yellow",
                "CANCELLED": "red",
            }.get(status, "white")

            console.print(
                f"Job {job_id[:8]}... Status: [{color}]{status}[/{color}]"
            )
        else:
            console.print("✗ Job not found", style="red")
            raise typer.Exit(1)
    else:
        # Watch mode - poll until completion
        while True:
            status_data = get_status()
            if not status_data:
                console.print("✗ Job not found", style="red")
                raise typer.Exit(1)

            status = status_data.get("status", "UNKNOWN")
            color = {
                "PENDING": "yellow",
                "RUNNING": "blue",
                "SUCCEEDED": "green",
                "FAILED": "red",
                "RETRYING": "yellow",
                "CANCELLED": "red",
            }.get(status, "white")

            table = Table(title=f"Job {job_id[:8]}...")
            table.add_row("Status", f"[{color}]{status}[/{color}]")
            table.add_row("Updated", status_data.get("updated_at", "N/A"))

            with Live(table, refresh_per_second=1, console=console):
                time.sleep(3)

                if status in ["SUCCEEDED", "FAILED", "CANCELLED"]:
                    console.print(f"✓ Job completed with status: {status}", style="green")
                    break


@app.command("logs")
def job_logs(job_id: str = typer.Argument(..., help="Job ID")):
    """View logs for a job."""
    api_url = get_api_url()

    try:
        with httpx.Client() as client:
            # Try fetching backup logs first
            response = client.get(f"{api_url}/backups/{job_id}/logs")

            if response.status_code == 200:
                logs = response.json()
                table = Table(title=f"Logs for {job_id[:8]}...")
                table.add_column("Time", style="cyan")
                table.add_column("Level", style="magenta")
                table.add_column("Message")

                for log in logs:
                    level_color = {
                        "INFO": "green",
                        "WARNING": "yellow",
                        "ERROR": "red",
                    }.get(log["level"], "white")

                    table.add_row(
                        log["created_at"][:19],
                        f"[{level_color}]{log['level']}[/{level_color}]",
                        log["message"],
                    )

                console.print(table)
            else:
                console.print("✗ Job not found or no logs available", style="red")
                raise typer.Exit(1)
    except Exception as e:
        console.print(f"✗ Error fetching logs: {e}", style="red")
        raise typer.Exit(1)
