import typer
from cli.commands import db, backup, restore, job

app = typer.Typer(
    name="dbx",
    help="DBX — Cloud-Native Database Backup & Recovery Platform",
    no_args_is_help=True,
    rich_markup_mode="rich",
)

# Add command groups
app.add_typer(db.app, name="db")
app.add_typer(backup.app, name="backup")
app.add_typer(restore.app, name="restore")
app.add_typer(job.app, name="job")


@app.command()
def version():
    """Show version information."""
    typer.echo("DBX Platform v1.0.0")


if __name__ == "__main__":
    app()
