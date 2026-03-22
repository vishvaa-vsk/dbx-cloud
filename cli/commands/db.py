import typer
import httpx
from rich.console import Console
from rich.table import Table
from cli.config import get_api_url

console = Console()
app = typer.Typer(help="Manage registered databases.")


@app.command("register")
def db_register(
    name: str = typer.Option(..., "--name", "-n", help="Database alias"),
    db_type: str = typer.Option(
        ..., "--type", "-t", help="postgresql or mongodb"
    ),
    host: str = typer.Option(..., "--host", help="Host address"),
    port: int = typer.Option(..., "--port", help="Port number"),
    database: str = typer.Option(..., "--database", "-d", help="Database name"),
    username: str = typer.Option(..., "--username", "-u", help="Username"),
    password: str = typer.Option(
        ..., "--password", "-p", prompt=True, hide_input=True
    ),
):
    """Register a new database with the platform."""
    api_url = get_api_url()

    try:
        with httpx.Client() as client:
            response = client.post(
                f"{api_url}/databases",
                json={
                    "name": name,
                    "db_type": db_type,
                    "host": host,
                    "port": port,
                    "database_name": database,
                    "username": username,
                    "password": password,
                },
            )

            if response.status_code == 201:
                data = response.json()
                console.print(
                    f"✓ Database registered: [bold]{name}[/bold] (ID: {data['id']})"
                )
            else:
                console.print(f"✗ Failed: {response.text}", style="red")
                raise typer.Exit(1)
    except Exception as e:
        console.print(f"✗ Error: {e}", style="red")
        raise typer.Exit(1)


@app.command("list")
def db_list():
    """List all registered databases."""
    api_url = get_api_url()

    try:
        with httpx.Client() as client:
            response = client.get(f"{api_url}/databases")

            if response.status_code == 200:
                databases = response.json()
                table = Table(title="Registered Databases")
                table.add_column("ID", style="cyan")
                table.add_column("Name", style="magenta")
                table.add_column("Type")
                table.add_column("Host:Port")
                table.add_column("Database")
                table.add_column("Active", justify="center")
                table.add_column("Created")

                for db in databases:
                    table.add_row(
                        db["id"][:8],
                        db["name"],
                        db["db_type"],
                        f"{db['host']}:{db['port']}",
                        db["database_name"],
                        "✓" if db["is_active"] else "✗",
                        db["created_at"][:10],
                    )

                console.print(table)
            else:
                console.print("✗ Failed to fetch databases", style="red")
    except Exception as e:
        console.print(f"✗ Error: {e}", style="red")
        raise typer.Exit(1)


@app.command("remove")
def db_remove(db_id: str = typer.Argument(..., help="Database ID to remove")):
    """Remove a registered database."""
    api_url = get_api_url()

    if not typer.confirm("⚠️  Are you sure you want to remove this database?"):
        console.print("Cancelled", style="yellow")
        return

    try:
        with httpx.Client() as client:
            response = client.delete(f"{api_url}/databases/{db_id}")

            if response.status_code == 204:
                console.print("✓ Database removed", style="green")
            else:
                console.print("✗ Failed to remove database", style="red")
                raise typer.Exit(1)
    except Exception as e:
        console.print(f"✗ Error: {e}", style="red")
        raise typer.Exit(1)
