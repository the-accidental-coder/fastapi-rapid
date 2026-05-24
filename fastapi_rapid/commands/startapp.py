import os
import sys
import jinja2
from rich.console import Console
from fastapi_rapid import templates

console = Console()

def write_template(template_str: str, dest_path: str, context: dict):
    """Render a Jinja2 template and write it to the destination path."""
    template = jinja2.Template(template_str)
    content = template.render(**context)
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    with open(dest_path, "w") as f:
        f.write(content)

def run_startapp(app_name: str):
    """Create a new app module in an existing fastapi-rapid project and register it in main.py."""
    app_name = app_name.lower()
    console.print(f"[bold blue]Scaffolding app: {app_name}[/bold blue]\\n")

    # 1. Verify project structure
    if not os.path.exists("app") or not os.path.exists(os.path.join("app", "main.py")):
        console.print("[bold red]Error:[/bold red] You must run this command from the root of a fastapi-rapid project (containing the 'app/' directory).")
        sys.exit(1)

    app_dir = os.path.join("app", app_name)
    if os.path.exists(app_dir):
        console.print(f"[bold red]Error:[/bold red] Application '{app_name}' already exists in app/.")
        sys.exit(1)

    # 2. Detect DB Type and Mode from session.py
    db_type = "none"
    db_mode = "sync"
    
    session_path = os.path.join("app", "db", "session.py")
    if os.path.exists(session_path):
        with open(session_path, "r") as f:
            session_content = f.read()
        
        if "AsyncSession" in session_content or "motor" in session_content or "AsyncIOMotorClient" in session_content:
            db_mode = "async"
            
        if "sqlite" in session_content:
            db_type = "sqlite"
        elif "postgres" in session_content or "asyncpg" in session_content or "psycopg" in session_content:
            db_type = "postgres"
        elif "mysql" in session_content or "pymysql" in session_content or "aiomysql" in session_content:
            db_type = "mysql"
        elif "mongo" in session_content or "motor" in session_content:
            db_type = "mongo"

    console.print(f"Auto-detected configuration: DB Type = [bold cyan]{db_type}[/bold cyan], DB Mode = [bold cyan]{db_mode}[/bold cyan]")

    context = {
        "app_name": app_name,
        "db_type": db_type,
        "db_mode": db_mode
    }

    # 3. Create app module files
    try:
        os.makedirs(app_dir)
        write_template(templates.APP_INIT, os.path.join(app_dir, "__init__.py"), context)
        write_template(templates.APP_ENDPOINTS, os.path.join(app_dir, "endpoints.py"), context)
        write_template(templates.APP_MODELS, os.path.join(app_dir, "models.py"), context)
        write_template(templates.APP_SCHEMAS, os.path.join(app_dir, "schemas.py"), context)
        write_template(templates.APP_SERVICE, os.path.join(app_dir, "service.py"), context)
        
        console.print(f"[green]✔ App '{app_name}' directory and templates scaffolded successfully.[/green]")
    except Exception as e:
        console.print(f"[bold red]Error scaffolding app directory:[/bold red] {e}")
        sys.exit(1)

    # 4. Auto-register router in app/main.py
    main_py_path = os.path.join("app", "main.py")
    try:
        with open(main_py_path, "r") as f:
            content = f.read()

        import_line = f"from app.{app_name}.endpoints import router as {app_name}_router\n"
        include_line = f'app.include_router({app_name}_router, prefix="/{app_name}", tags=["{app_name.capitalize()}"])\n'

        if f"from app.{app_name}.endpoints" not in content:
            if "app = FastAPI" in content:
                parts = content.split("app = FastAPI", 1)
                
                # Append import before app = FastAPI
                first_part = parts[0]
                if not first_part.endswith("\n"):
                    first_part += "\n"
                first_part += import_line
                
                second_part = parts[1]
                
                # Insert include_router before the root get endpoint @app.get("/")
                if "@app.get" in second_part:
                    subparts = second_part.split("@app.get", 1)
                    left = subparts[0]
                    if not left.endswith("\n"):
                        left += "\n"
                    left += f"{include_line}\n"
                    second_part = left + "@app.get" + subparts[1]
                else:
                    second_part += f"\n{include_line}"
                
                new_content = first_part + "app = FastAPI" + second_part
                
                with open(main_py_path, "w") as f:
                    f.write(new_content)
                
                console.print(f"[green]✔ Registered router for '{app_name}' inside app/main.py.[/green]")
            else:
                console.print("[yellow]Warning: Could not automatically register router in app/main.py because 'app = FastAPI' was not found.[/yellow]")
        else:
            console.print("[yellow]Router is already registered in app/main.py.[/yellow]")

    except Exception as e:
        console.print(f"[bold red]Failed to register router in app/main.py:[/bold red] {e}")
        console.print("Please manually import and include the router in app/main.py.")

    console.print(f"\\n[bold green]🚀 App '{app_name}' scaffolded and auto-registered successfully![/bold green]")
