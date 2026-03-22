import typer
import httpx
from rich.console import Console
from rich.panel import Panel
from cli.config import get_api_url

console = Console()
app = typer.Typer(help="Restore a database from a backup.")


@app.command("run")
def restore_run(
    backup_id: str = typer.Option(
        ..., "--backup", "-b", help="Backup job ID to restore from"
    ),
    target_db: str = typer.Option(
        ..., "--target", "-t", help="Target database name or ID"
    ),
):
    """Restore a database from a backup."""
    api_url = get_api_url()

    # Warn user
    console.print(
        Panel(
            "[bold]⚠️  WARNING[/bold]\n"
            "This will [red]OVERWRITE[/red] the target database.\n"
            "All existing data will be replaced.",
            style="yellow",
        )
    )

    if not typer.confirm("Do you want to continue?"):
        console.print("Cancelled", style="yellow")
        return

    try:
        with httpx.Client() as client:
            # Resolve target db name to ID
            databases = client.get(f"{api_url}/databases").json()
            target_db_id = None

            for database in databases:
                if database["id"] == target_db or database["name"] == target_db:
                    target_db_id = database["id"]
                    break

            if not target_db_id:
                console.print(f"✗ Target database not found: {target_db}", style="red")
                raise typer.Exit(1)

            response = client.post(
                f"{api_url}/restores",
                json={
                    "backup_job_id": backup_id,
                    "target_database_id": target_db_id,
                },
            )

            if response.status_code == 202:
                data = response.json()
                console.print(
                    Panel(
                        f"[bold]Restore Job Created[/bold]\n"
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
