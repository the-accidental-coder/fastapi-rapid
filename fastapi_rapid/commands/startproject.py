import os
import sys
import secrets
import subprocess
import jinja2
import questionary
from rich.console import Console
from rich.status import Status
from fastapi_rapid import templates

console = Console()

def write_template(template_str: str, dest_path: str, context: dict):
    """Render a Jinja2 template and write it to the destination path."""
    template = jinja2.Template(template_str)
    content = template.render(**context)
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    with open(dest_path, "w") as f:
        f.write(content)

def check_command_exists(cmd: str) -> bool:
    """Check if a CLI command exists on the user's PATH."""
    try:
        subprocess.run([cmd, "--version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        return True
    except FileNotFoundError:
        return False

def run_startproject(project_name: str):
    """Execute the startproject command to scaffold a FastAPI boilerplate."""
    console.print(f"[bold blue]Creating new project: {project_name}[/bold blue]\\n")

    # 1. Check if target directory already exists
    if os.path.exists(project_name):
        console.print(f"[bold red]Error:[/bold red] Directory '{project_name}' already exists.")
        sys.exit(1)

    # 2. Interactive questions
    venv_choice = questionary.select(
        "Select virtual environment manager:",
        choices=["poetry", "uv", "venv", "None"],
        default="poetry"
    ).ask()

    if venv_choice is None:
        console.print("[yellow]Scaffolding cancelled.[/yellow]")
        return

    db_choice = questionary.select(
        "Select database:",
        choices=["sqlite", "postgres", "mysql", "mongo", "None"],
        default="sqlite"
    ).ask()

    if db_choice is None:
        console.print("[yellow]Scaffolding cancelled.[/yellow]")
        return

    db_mode = "sync"
    if db_choice in ["postgres", "mysql", "mongo"]:
        db_mode = questionary.select(
            f"Select client type for {db_choice}:",
            choices=["async", "sync"],
            default="async"
        ).ask()
        if db_mode is None:
            console.print("[yellow]Scaffolding cancelled.[/yellow]")
            return

    auth_choice = questionary.confirm(
        "Enable pre-configured Authentication?",
        default=True
    ).ask()

    if auth_choice is None:
        console.print("[yellow]Scaffolding cancelled.[/yellow]")
        return

    # 3. Create context for Jinja2 templates
    context = {
        "project_name": project_name,
        "secret_key": secrets.token_hex(32),
        "db_type": db_choice.lower(),
        "db_mode": db_mode,
        "has_auth": auth_choice,
    }

    # 4. Generate directory structure and files
    console.print("\\n[bold green]Generating files...[/bold green]")
    
    try:
        os.makedirs(project_name)
        
        # Core App structure
        write_template(templates.MAIN_PY, os.path.join(project_name, "app", "main.py"), context)
        write_template(templates.CONFIG_PY, os.path.join(project_name, "app", "core", "config.py"), context)
        write_template(templates.SESSION_PY, os.path.join(project_name, "app", "db", "session.py"), context)
        write_template(templates.DOTENV_TEMPLATE, os.path.join(project_name, ".env"), context)
        write_template(templates.REQUIREMENTS_TXT_TEMPLATE, os.path.join(project_name, "requirements.txt"), context)
        write_template(templates.PYPROJECT_TOML_TEMPLATE, os.path.join(project_name, "pyproject.toml"), context)
        write_template(templates.TEST_MAIN_PY, os.path.join(project_name, "tests", "test_main.py"), context)

        # Empty __init__.py files
        open(os.path.join(project_name, "app", "__init__.py"), "w").close()
        open(os.path.join(project_name, "app", "core", "__init__.py"), "w").close()
        open(os.path.join(project_name, "app", "db", "__init__.py"), "w").close()
        open(os.path.join(project_name, "tests", "__init__.py"), "w").close()

        # Write auth package files if selected
        if auth_choice:
            os.makedirs(os.path.join(project_name, "app", "auth"), exist_ok=True)
            write_template(templates.AUTH_INIT, os.path.join(project_name, "app", "auth", "__init__.py"), context)
            write_template(templates.AUTH_MODELS, os.path.join(project_name, "app", "auth", "models.py"), context)
            write_template(templates.AUTH_SCHEMAS, os.path.join(project_name, "app", "auth", "schemas.py"), context)
            write_template(templates.AUTH_SERVICE, os.path.join(project_name, "app", "auth", "service.py"), context)
            write_template(templates.AUTH_ENDPOINTS, os.path.join(project_name, "app", "auth", "endpoints.py"), context)

        console.print("[green]✔ Project structure generated successfully.[/green]")

    except Exception as e:
        console.print(f"[bold red]Error during file generation:[/bold red] {e}")
        sys.exit(1)

    # 5. Bootstrap virtual environment
    if venv_choice == "None":
        console.print("\\n[bold green]FastAPI project generated successfully![/bold green]")
        console.print("To run the application:")
        console.print(f"  cd {project_name}")
        console.print("  pip install -r requirements.txt")
        console.print("  uvicorn app.main:app --reload")
        return

    console.print(f"\\n[bold blue]Setting up virtual environment with {venv_choice}...[/bold blue]")
    
    success = False
    
    if venv_choice == "venv":
        with console.status("Creating python virtual environment (venv)..."):
            try:
                # Use current python executable to create venv
                subprocess.run([sys.executable, "-m", "venv", ".venv"], cwd=project_name, check=True)
                success = True
            except subprocess.CalledProcessError as e:
                console.print(f"[bold red]Failed to create venv:[/bold red] {e}")
                
        if success:
            with console.status("Installing requirements.txt in virtual environment..."):
                try:
                    pip_path = os.path.join(project_name, ".venv", "bin", "pip")
                    if os.name == 'nt':
                        pip_path = os.path.join(project_name, ".venv", "Scripts", "pip.exe")
                    
                    subprocess.run([pip_path, "install", "-r", "requirements.txt"], check=True)
                    console.print("[green]✔ Virtual environment and dependencies installed successfully.[/green]")
                except subprocess.CalledProcessError as e:
                    console.print(f"[bold red]Failed to install requirements inside venv:[/bold red] {e}")

    elif venv_choice == "poetry":
        if not check_command_exists("poetry"):
            console.print("[yellow]Warning: 'poetry' CLI command not found in your PATH.[/yellow]")
            console.print("Please install poetry or run: [bold]poetry install[/bold] manually in the directory.")
        else:
            with console.status("Running poetry install..."):
                try:
                    subprocess.run(["poetry", "install"], cwd=project_name, check=True)
                    console.print("[green]✔ Poetry environment set up and dependencies installed successfully.[/green]")
                    success = True
                except subprocess.CalledProcessError as e:
                    console.print(f"[bold red]Poetry install failed:[/bold red] {e}")

    elif venv_choice == "uv":
        if not check_command_exists("uv"):
            console.print("[yellow]Warning: 'uv' CLI command not found in your PATH.[/yellow]")
            console.print("Please install uv or run: [bold]uv venv && uv pip install -r requirements.txt[/bold] manually.")
        else:
            with console.status("Creating venv with uv..."):
                try:
                    subprocess.run(["uv", "venv"], cwd=project_name, check=True)
                    subprocess.run(["uv", "pip", "install", "-r", "requirements.txt"], cwd=project_name, check=True)
                    console.print("[green]✔ uv environment set up and dependencies installed successfully.[/green]")
                    success = True
                except subprocess.CalledProcessError as e:
                    console.print(f"[bold red]uv setup failed:[/bold red] {e}")

    console.print("\\n[bold green]🚀 Project setup complete![/bold green]")
    console.print("To run the application:")
    console.print(f"  cd {project_name}")
    
    if venv_choice == "poetry":
        console.print("  poetry run uvicorn app.main:app --reload")
    elif venv_choice in ["venv", "uv"]:
        if os.name == 'nt':
            console.print("  .venv\\\\Scripts\\\\activate")
        else:
            console.print("  source .venv/bin/activate")
        console.print("  uvicorn app.main:app --reload")
    else:
        console.print("  uvicorn app.main:app --reload")
