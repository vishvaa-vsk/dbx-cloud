import typer
import httpx
from rich.console import Console
from rich.table import Table
from cli.config import get_api_url

console = Console()
app = typer.Typer(help="Manage database backups.")


@app.command("run")
def backup_run(
    db: str = typer.Option(..., "--db", help="Database name or ID"),
):
    """Trigger an on-demand backup."""
    api_url = get_api_url()

    try:
        with httpx.Client() as client:
            # Resolve db name to ID
            databases = client.get(f"{api_url}/databases").json()
            db_id = None

            for database in databases:
                if database["id"] == db or database["name"] == db:
                    db_id = database["id"]
                    break

            if not db_id:
                console.print(f"✗ Database not found: {db}", style="red")
                raise typer.Exit(1)

            # Create backup job
            response = client.post(
                f"{api_url}/backups",
                json={"database_id": db_id},
            )

            if response.status_code == 202:
                data = response.json()
                from rich.panel import Panel

                console.print(
                    Panel(
                        f"[bold]Backup Job Created[/bold]\n"
                        f"Job ID: {data['id']}\n"
                        f"Status: {data['status']}\n\n"
                        f"[dim]💡 Monitor with: dbx job status {data['id']} --watch[/dim]",
                        style="green",
                    )
                )
            else:
                console.print(f"✗ Failed: {response.text}", style="red")
                raise typer.Exit(1)
    except Exception as e:
        console.print(f"✗ Error: {e}", style="red")
        raise typer.Exit(1)


@app.command("list")
def backup_list(
    db: str = typer.Option(None, "--db", help="Filter by database"),
    status: str = typer.Option(None, "--status", help="Filter by status"),
    limit: int = typer.Option(20, "--limit", help="Maximum results"),
):
    """List backup jobs."""
    api_url = get_api_url()

    try:
        params = {"limit": limit}
        if db:
            params["database_id"] = db
        if status:
            params["status"] = status

        with httpx.Client() as client:
            response = client.get(f"{api_url}/backups", params=params)

            if response.status_code == 200:
                backups = response.json()
                table = Table(title="Backup Jobs")
                table.add_column("Job ID", style="cyan")
                table.add_column("Database", style="magenta")
                table.add_column("Status")
                table.add_column("Trigger")
                table.add_column("Size (MB)", justify="right")
                table.add_column("Created")

                for backup in backups:
                    size_mb = (
                        backup.get("file_size_bytes", 0) / (1024 * 1024)
                        if backup.get("file_size_bytes")
                        else 0
                    )
                    status_color = "green" if backup["status"] == "SUCCEEDED" else "yellow"
                    table.add_row(
                        backup["id"][:8],
                        backup["database_id"][:8],
                        f"[{status_color}]{backup['status']}[/{status_color}]",
                        backup["trigger"],
                        f"{size_mb:.2f}",
                        backup["created_at"][:10],
                    )

                console.print(table)
            else:
                console.print("✗ Failed to fetch backups", style="red")
    except Exception as e:
        console.print(f"✗ Error: {e}", style="red")
        raise typer.Exit(1)


@app.command("schedule")
def backup_schedule(
    db: str = typer.Option(..., "--db", help="Database to schedule"),
    cron: str = typer.Option(..., "--cron", help='Cron expression e.g. "0 2 * * *"'),
):
    """Set a cron backup schedule."""
    api_url = get_api_url()

    try:
        with httpx.Client() as client:
            # Resolve db name to ID
            databases = client.get(f"{api_url}/databases").json()
            db_id = None

            for database in databases:
                if database["id"] == db or database["name"] == db:
                    db_id = database["id"]
                    break

            if not db_id:
                console.print(f"✗ Database not found: {db}", style="red")
                raise typer.Exit(1)

            response = client.post(
                f"{api_url}/backups/schedule",
                json={"database_id": db_id, "cron_expression": cron},
            )

            if response.status_code == 201:
                data = response.json()
                console.print(
                    f"✓ Schedule created\n"
                    f"  Cron: {data['cron_expression']}\n"
                    f"  Next run: {data.get('next_run_at', 'TBD')}"
                )
            else:
                console.print(f"✗ Failed: {response.text}", style="red")
                raise typer.Exit(1)
    except Exception as e:
        console.print(f"✗ Error: {e}", style="red")
        raise typer.Exit(1)
