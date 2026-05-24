import click
from rich.console import Console

console = Console()

@click.group()
@click.version_option(version="0.1.0")
def main():
    """🚀 fastapi-rapid: Scaffolding tool for FastAPI applications."""
    pass

# Lazy import to avoid loading heavy modules before necessary
@main.command()
@click.argument("project_name")
def startproject(project_name):
    """Scaffold a new FastAPI project."""
    from fastapi_rapid.commands.startproject import run_startproject
    run_startproject(project_name)

@main.command()
@click.argument("app_name")
def startapp(app_name):
    """Scaffold a new app module inside an existing project."""
    from fastapi_rapid.commands.startapp import run_startapp
    run_startapp(app_name)

@main.command()
def createadmin():
    """Create a superuser/admin in the database."""
    from fastapi_rapid.commands.createadmin import run_createadmin
    run_createadmin()

if __name__ == "__main__":
    main()
