import os
import sys
import asyncio
import questionary
from dotenv import load_dotenv
from rich.console import Console

console = Console()

def run_createadmin():
    """Create a superuser/admin in the project's database."""
    console.print("[bold blue]Create Admin Superuser[/bold blue]\\n")

    # 1. Verify project structure and load environment
    if not os.path.exists("app") or not os.path.exists(os.path.join("app", "main.py")):
        console.print("[bold red]Error:[/bold red] You must run this command from the root of a fastapi-rapid project (containing the 'app/' directory).")
        sys.exit(1)

    if not os.path.exists(os.path.join("app", "auth")):
        console.print("[bold red]Error:[/bold red] Authentication module not found. `createadmin` is only available for projects scaffolded with Auth.")
        sys.exit(1)

    # Load environment variables from .env
    load_dotenv()

    # 2. Collect inputs
    username = questionary.text("Username:").ask()
    if not username:
        console.print("[bold red]Error:[/bold red] Username cannot be empty.")
        sys.exit(1)

    email = questionary.text("Email address:").ask()
    if not email:
        console.print("[bold red]Error:[/bold red] Email cannot be empty.")
        sys.exit(1)

    password = questionary.password("Password:").ask()
    if not password:
        console.print("[bold red]Error:[/bold red] Password cannot be empty.")
        sys.exit(1)

    confirm_password = questionary.password("Password (again):").ask()
    if password != confirm_password:
        console.print("[bold red]Error:[/bold red] Passwords do not match.")
        sys.exit(1)

    # Add current working directory to sys.path to allow dynamic imports from user's app
    sys.path.insert(0, os.getcwd())

    # Detect DB Type and Mode from session.py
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

    if db_type == "none":
        console.print("[bold red]Error:[/bold red] No database configured for this project.")
        sys.exit(1)

    # 3. Create superuser depending on DB selection
    try:
        from app.auth.service import hash_password
        
        if db_type == "mongo":
            from app.core.config import settings
            hashed_pw = hash_password(password)
            
            user_doc = {
                "username": username,
                "email": email,
                "hashed_password": hashed_pw,
                "is_active": True,
                "is_verified": True,
                "is_admin": True,
                "created_at": asyncio.run(asyncio.sleep(0)) or None # dummy for datetime
            }
            import datetime
            user_doc["created_at"] = datetime.datetime.utcnow()

            if db_mode == "async":
                from motor.motor_asyncio import AsyncIOMotorClient
                async def create_mongo_async():
                    client = AsyncIOMotorClient(settings.DATABASE_URL)
                    db = client[settings.DATABASE_NAME]
                    # check duplicate
                    existing = await db.users.find_one({"$or": [{"username": username}, {"email": email}]})
                    if existing:
                        console.print("[bold red]Error:[/bold red] User with this username or email already exists.")
                        sys.exit(1)
                    await db.users.insert_one(user_doc)
                    client.close()
                asyncio.run(create_mongo_async())
            else:
                from pymongo import MongoClient
                client = MongoClient(settings.DATABASE_URL)
                db = client[settings.DATABASE_NAME]
                # check duplicate
                existing = db.users.find_one({"$or": [{"username": username}, {"email": email}]})
                if existing:
                    console.print("[bold red]Error:[/bold red] User with this username or email already exists.")
                    sys.exit(1)
                db.users.insert_one(user_doc)
                client.close()

        else: # SQL Database
            from app.auth.models import User
            from app.db.session import engine, Base
            
            if db_mode == "async":
                from app.db.session import SessionLocal
                from sqlalchemy import select, or_
                
                async def create_sql_async():
                    # Auto-create tables if not exists
                    async with engine.begin() as conn:
                        await conn.run_sync(Base.metadata.create_all)
                        
                    async with SessionLocal() as db:
                        # Check duplicate
                        stmt = select(User).where(or_(User.username == username, User.email == email))
                        result = await db.execute(stmt)
                        existing = result.scalars().first()
                        if existing:
                            console.print("[bold red]Error:[/bold red] User with this username or email already exists.")
                            sys.exit(1)
                        
                        hashed_pw = hash_password(password)
                        admin_user = User(
                            username=username,
                            email=email,
                            hashed_password=hashed_pw,
                            is_active=True,
                            is_verified=True,
                            is_admin=True
                        )
                        db.add(admin_user)
                        await db.commit()
                asyncio.run(create_sql_async())
            else:
                from app.db.session import SessionLocal
                from sqlalchemy import or_
                
                # Auto-create tables if not exists
                Base.metadata.create_all(bind=engine)
                
                db = SessionLocal()
                try:
                    # Check duplicate
                    existing = db.query(User).filter(or_(User.username == username, User.email == email)).first()
                    if existing:
                        console.print("[bold red]Error:[/bold red] User with this username or email already exists.")
                        sys.exit(1)
                    
                    hashed_pw = hash_password(password)
                    admin_user = User(
                        username=username,
                        email=email,
                        hashed_password=hashed_pw,
                        is_active=True,
                        is_verified=True,
                        is_admin=True
                    )
                    db.add(admin_user)
                    db.commit()
                finally:
                    db.close()

        console.print(f"[bold green]✔ Superuser '{username}' created successfully in {db_type} ({db_mode}) database.[/bold green]")

    except Exception as e:
        console.print(f"[bold red]Failed to create superuser:[/bold red] {e}")
        sys.exit(1)
