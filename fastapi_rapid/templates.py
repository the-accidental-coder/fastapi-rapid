# Jinja2 template definitions for fastapi-rapid project scaffolding

MAIN_PY = """from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings

{% if db_type != 'none' %}
{% if db_type == 'mongo' %}
from app.db.session import init_db, close_db
{% else %}
from app.db.session import engine, Base
{% endif %}
{% endif %}

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup actions
    {% if db_type != 'none' and db_type != 'mongo' %}
    # Create database tables (for development/simple setups)
    {% if db_mode == 'async' %}
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    {% else %}
    Base.metadata.create_all(bind=engine)
    {% endif %}
    {% elif db_type == 'mongo' %}
    await init_db()
    {% endif %}
    yield
    # Shutdown actions
    {% if db_type == 'mongo' %}
    await close_db()
    {% endif %}

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import and include routers
{% if has_auth %}
from app.auth.endpoints import router as auth_router
app.include_router(auth_router, prefix="/auth", tags=["Authentication"])
{% endif %}

@app.get("/")
def read_root():
    return {"message": f"Welcome to {settings.PROJECT_NAME} powered by fastapi-rapid!"}
"""

CONFIG_PY = """from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List
import json

class Settings(BaseSettings):
    PROJECT_NAME: str = "FastAPI Project"
    DEBUG: bool = True
    ALLOWED_ORIGINS: List[str] = ["*"]
    
    # Security
    SECRET_KEY: str = "SUPER_SECRET_REPLACE_ME_BEFORE_PRODUCTION"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 1 week

    # Database
    {% if db_type == 'none' %}
    DATABASE_URL: str = ""
    {% elif db_type == 'sqlite' %}
    {% if db_mode == 'async' %}
    DATABASE_URL: str = "sqlite+aiosqlite:///./project.db"
    {% else %}
    DATABASE_URL: str = "sqlite:///./project.db"
    {% endif %}
    {% elif db_type == 'postgres' %}
    {% if db_mode == 'async' %}
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/postgres"
    {% else %}
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/postgres"
    {% endif %}
    {% elif db_type == 'mysql' %}
    {% if db_mode == 'async' %}
    DATABASE_URL: str = "mysql+aiomysql://root:password@localhost:3306/db"
    {% else %}
    DATABASE_URL: str = "mysql+pymysql://root:password@localhost:3306/db"
    {% endif %}
    {% elif db_type == 'mongo' %}
    DATABASE_URL: str = "mongodb://localhost:27017"
    DATABASE_NAME: str = "fastapi_db"
    {% endif %}

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True)
settings = Settings()
"""

SESSION_PY = """{% if db_type == 'none' %}
# No database selected
def get_db():
    yield None
{% elif db_type == 'mongo' %}
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient
from app.core.config import settings

{% if db_mode == 'async' %}
# Async Motor Client
client = None
db = None

async def init_db():
    global client, db
    client = AsyncIOMotorClient(settings.DATABASE_URL)
    db = client[settings.DATABASE_NAME]

async def close_db():
    global client
    if client:
        client.close()

async def get_db():
    yield db
{% else %}
# Sync PyMongo Client
client = MongoClient(settings.DATABASE_URL)
db = client[settings.DATABASE_NAME]

def get_db():
    yield db
{% endif %}

{% else %}
# SQLAlchemy Session Configuration
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import settings

Base = declarative_base()

{% if db_mode == 'async' %}
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

engine = create_async_engine(settings.DATABASE_URL, echo=True)
SessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)

async def get_db():
    async with SessionLocal() as session:
        yield session
        await session.commit()
{% else %}
engine = create_engine(
    settings.DATABASE_URL, 
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
{% endif %}
{% endif %}
"""

DOTENV_TEMPLATE = """PROJECT_NAME="{{ project_name }}"
DEBUG=True
ALLOWED_ORIGINS=["*"]
SECRET_KEY="{{ secret_key }}"

{% if db_type == 'sqlite' %}
{% if db_mode == 'async' %}
DATABASE_URL="sqlite+aiosqlite:///./{{ project_name | lower }}.db"
{% else %}
DATABASE_URL="sqlite:///./{{ project_name | lower }}.db"
{% endif %}
{% elif db_type == 'postgres' %}
{% if db_mode == 'async' %}
DATABASE_URL="postgresql+asyncpg://postgres:postgres@localhost:5432/{{ project_name | lower }}"
{% else %}
DATABASE_URL="postgresql://postgres:postgres@localhost:5432/{{ project_name | lower }}"
{% endif %}
{% elif db_type == 'mysql' %}
{% if db_mode == 'async' %}
DATABASE_URL="mysql+aiomysql://root:password@localhost:3306/{{ project_name | lower }}"
{% else %}
DATABASE_URL="mysql+pymysql://root:password@localhost:3306/{{ project_name | lower }}"
{% endif %}
{% elif db_type == 'mongo' %}
DATABASE_URL="mongodb://localhost:27017"
DATABASE_NAME="{{ project_name | lower }}"
{% endif %}
"""

REQUIREMENTS_TXT_TEMPLATE = """fastapi>=0.100.0
uvicorn[standard]>=0.22.0
pydantic>=2.0.0
pydantic-settings>=2.0.0
python-dotenv>=1.0.0

{% if has_auth %}
pyjwt[crypto]>=2.8.0
bcrypt>=4.0.0
email-validator>=2.0.0
{% endif %}

# Database dependencies
{% if db_type == 'sqlite' %}
{% if db_mode == 'async' %}
sqlalchemy>=2.0.0
aiosqlite>=0.19.0
{% else %}
sqlalchemy>=2.0.0
{% endif %}
{% elif db_type == 'postgres' %}
sqlalchemy>=2.0.0
{% if db_mode == 'async' %}
asyncpg>=0.28.0
{% else %}
psycopg2-binary>=2.9.0
{% endif %}
{% elif db_type == 'mysql' %}
sqlalchemy>=2.0.0
{% if db_mode == 'async' %}
aiomysql>=0.2.0
cryptography
{% else %}
pymysql>=1.1.0
cryptography
{% endif %}
{% elif db_type == 'mongo' %}
{% if db_mode == 'async' %}
motor>=3.3.0
{% else %}
pymongo>=4.5.0
{% endif %}
{% endif %}

# Testing
pytest>=7.0.0
httpx>=0.24.0
"""

PYPROJECT_TOML_TEMPLATE = """[project]
name = "{{ project_name | lower }}"
version = "0.1.0"
description = "FastAPI project auto-generated by fastapi-rapid"
dependencies = [
    "fastapi>=0.100.0",
    "uvicorn[standard]>=0.22.0",
    "pydantic>=2.0.0",
    "pydantic-settings>=2.0.0",
    "python-dotenv>=1.0.0",
    {% if has_auth %}
    "pyjwt[crypto]>=2.8.0",
    "bcrypt>=4.0.0",
    "email-validator>=2.0.0",
    {% endif %}
    {% if db_type == 'sqlite' %}
    "sqlalchemy>=2.0.0",
    {% if db_mode == 'async' %}"aiosqlite>=0.19.0",{% endif %}
    {% elif db_type == 'postgres' %}
    "sqlalchemy>=2.0.0",
    {% if db_mode == 'async' %}"asyncpg>=0.28.0",{% else %}"psycopg2-binary>=2.9.0",{% endif %}
    {% elif db_type == 'mysql' %}
    "sqlalchemy>=2.0.0",
    {% if db_mode == 'async' %}"aiomysql>=0.2.0",{% else %}"pymysql>=1.1.0",{% endif %}
    "cryptography",
    {% elif db_type == 'mongo' %}
    {% if db_mode == 'async' %}"motor>=3.3.0",{% else %}"pymongo>=4.5.0",{% endif %}
    {% endif %}
]

[tool.poetry]
name = "{{ project_name | lower }}"
version = "0.1.0"
description = "FastAPI project auto-generated by fastapi-rapid"
authors = ["Your Name <you@example.com>"]

[tool.poetry.dependencies]
python = "^3.9"
fastapi = "^0.100.0"
uvicorn = {extras = ["standard"], version = "^0.22.0"}
pydantic = "^2.0.0"
pydantic-settings = "^2.0.0"
python-dotenv = "^1.0.0"
{% if has_auth %}
pyjwt = {extras = ["crypto"], version = "^2.8.0"}
bcrypt = "^4.0.0"
email-validator = "^2.0.0"
{% endif %}
{% if db_type == 'sqlite' %}
sqlalchemy = "^2.0.0"
{% if db_mode == 'async' %}aiosqlite = "^0.19.0"{% endif %}
{% elif db_type == 'postgres' %}
sqlalchemy = "^2.0.0"
{% if db_mode == 'async' %}asyncpg = "^0.28.0"{% else %}psycopg2-binary = "^2.9.0"{% endif %}
{% elif db_type == 'mysql' %}
sqlalchemy = "^2.0.0"
{% if db_mode == 'async' %}aiomysql = "^0.2.0"{% else %}pymysql = "^1.1.0"{% endif %}
cryptography = "^41.0.0"
{% elif db_type == 'mongo' %}
{% if db_mode == 'async' %}motor = "^3.3.0"{% else %}pymongo = "^4.5.0"{% endif %}
{% endif %}

[tool.poetry.group.dev.dependencies]
pytest = "^7.0.0"
httpx = "^0.24.0"
"""

TEST_MAIN_PY = """from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert "Welcome" in response.json()["message"]
"""


# AUTH MODULE TEMPLATES

AUTH_INIT = """# Authentication module
"""

AUTH_MODELS = """{% if db_type == 'mongo' or db_type == 'none' %}
# No SQL models needed for {{ db_type }}
{% else %}
import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from app.db.session import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    is_admin = Column(Boolean, default=False)
    
    otp = Column(String(10), nullable=True)
    otp_expires_at = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
{% endif %}
"""

AUTH_SCHEMAS = """from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Optional
from datetime import datetime

class UserBase(BaseModel):
    username: str
    email: EmailStr

class UserCreate(UserBase):
    password: str

class UserLogin(BaseModel):
    username_or_email: str
    password: str

class UserOut(UserBase):
    id: Optional[int] = None
    is_active: bool
    is_verified: bool
    is_admin: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    username: Optional[str] = None

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class VerifyOTPRequest(BaseModel):
    email: EmailStr
    otp: str

class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str

class UpdateProfileRequest(BaseModel):
    email: Optional[EmailStr] = None
    username: Optional[str] = None
"""

AUTH_SERVICE = """import datetime
import random
import bcrypt
import jwt
from typing import Optional, Union, List
from fastapi import HTTPException, status, Depends
from fastapi.security import OAuth2PasswordBearer
from app.core.config import settings
from app.db.session import get_db

{% if db_type == 'mongo' %}
{% if db_mode == 'async' %}
# Async Mongo DB import
{% else %}
# Sync Mongo DB import
{% endif %}
{% elif db_type != 'none' %}
from app.auth.models import User
from sqlalchemy import select, or_
{% endif %}

# Password hashing
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))

# JWT tokens
def create_access_token(data: dict, expires_delta: Optional[datetime.timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.datetime.utcnow() + expires_delta
    else:
        expire = datetime.datetime.utcnow() + datetime.timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")
    return encoded_jwt

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

# DB helper depending on mode
{% if db_mode == 'async' %}
async def get_user_by_username_or_email(db, identifier: str):
    {% if db_type == 'mongo' %}
    user = await db.users.find_one({"$or": [{"username": identifier}, {"email": identifier}]})
    return user
    {% elif db_type != 'none' %}
    result = await db.execute(
        select(User).where(or_(User.username == identifier, User.email == identifier))
    )
    return result.scalars().first()
    {% else %}
    # mock
    return None
    {% endif %}

async def get_user_by_email(db, email: str):
    {% if db_type == 'mongo' %}
    return await db.users.find_one({"email": email})
    {% elif db_type != 'none' %}
    result = await db.execute(select(User).where(User.email == email))
    return result.scalars().first()
    {% else %}
    return None
    {% endif %}

async def get_user_by_id(db, user_id: Union[int, str]):
    {% if db_type == 'mongo' %}
    from bson import ObjectId
    try:
        return await db.users.find_one({"_id": ObjectId(user_id)})
    except Exception:
        return await db.users.find_one({"_id": user_id})
    {% elif db_type != 'none' %}
    result = await db.execute(select(User).where(User.id == int(user_id)))
    return result.scalars().first()
    {% else %}
    return None
    {% endif %}

async def create_user_in_db(db, user_in) -> dict:
    hashed = hash_password(user_in.password)
    # Generate OTP
    otp = f"{random.randint(100000, 999999)}"
    otp_expiry = datetime.datetime.utcnow() + datetime.timedelta(minutes=10)
    
    {% if db_type == 'mongo' %}
    user_dict = {
        "username": user_in.username,
        "email": user_in.email,
        "hashed_password": hashed,
        "is_active": True,
        "is_verified": False,
        "is_admin": False,
        "otp": otp,
        "otp_expires_at": otp_expiry,
        "created_at": datetime.datetime.utcnow()
    }
    result = await db.users.insert_one(user_dict)
    user_dict["id"] = str(result.inserted_id)
    # Simulation
    print(f"[EMAIL SIMULATION] Sent verification OTP: {otp} to {user_in.email}")
    return user_dict
    {% elif db_type != 'none' %}
    db_user = User(
        username=user_in.username,
        email=user_in.email,
        hashed_password=hashed,
        otp=otp,
        otp_expires_at=otp_expiry
    )
    db.add(db_user)
    await db.flush()
    # Simulation
    print(f"[EMAIL SIMULATION] Sent verification OTP: {otp} to {user_in.email}")
    return db_user
    {% else %}
    return {}
    {% endif %}

async def get_current_user(token: str = Depends(oauth2_scheme), db = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception
        
    user = await get_user_by_id(db, user_id)
    if user is None:
        raise credentials_exception
    return user

{% else %}
# Sync helpers
def get_user_by_username_or_email(db, identifier: str):
    {% if db_type == 'mongo' %}
    return db.users.find_one({"$or": [{"username": identifier}, {"email": identifier}]})
    {% elif db_type != 'none' %}
    return db.query(User).filter(or_(User.username == identifier, User.email == identifier)).first()
    {% else %}
    return None
    {% endif %}

def get_user_by_email(db, email: str):
    {% if db_type == 'mongo' %}
    return db.users.find_one({"email": email})
    {% elif db_type != 'none' %}
    return db.query(User).filter(User.email == email).first()
    {% else %}
    return None
    {% endif %}

def get_user_by_id(db, user_id: Union[int, str]):
    {% if db_type == 'mongo' %}
    from bson import ObjectId
    try:
        return db.users.find_one({"_id": ObjectId(user_id)})
    except Exception:
        return db.users.find_one({"_id": user_id})
    {% elif db_type != 'none' %}
    return db.query(User).filter(User.id == int(user_id)).first()
    {% else %}
    return None
    {% endif %}

def create_user_in_db(db, user_in) -> dict:
    hashed = hash_password(user_in.password)
    # Generate OTP
    otp = f"{random.randint(100000, 999999)}"
    otp_expiry = datetime.datetime.utcnow() + datetime.timedelta(minutes=10)
    
    {% if db_type == 'mongo' %}
    user_dict = {
        "username": user_in.username,
        "email": user_in.email,
        "hashed_password": hashed,
        "is_active": True,
        "is_verified": False,
        "is_admin": False,
        "otp": otp,
        "otp_expires_at": otp_expiry,
        "created_at": datetime.datetime.utcnow()
    }
    result = db.users.insert_one(user_dict)
    user_dict["id"] = str(result.inserted_id)
    # Simulation
    print(f"[EMAIL SIMULATION] Sent verification OTP: {otp} to {user_in.email}")
    return user_dict
    {% elif db_type != 'none' %}
    db_user = User(
        username=user_in.username,
        email=user_in.email,
        hashed_password=hashed,
        otp=otp,
        otp_expires_at=otp_expiry
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    # Simulation
    print(f"[EMAIL SIMULATION] Sent verification OTP: {otp} to {user_in.email}")
    return db_user
    {% else %}
    return {}
    {% endif %}

def get_current_user(token: str = Depends(oauth2_scheme), db = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception
        
    user = get_user_by_id(db, user_id)
    if user is None:
        raise credentials_exception
    return user
{% endif %}

# Helper to normalize User model/dict to Pydantic UserOut response
def to_user_out(user) -> dict:
    if user is None:
        return None
    if isinstance(user, dict):
        # mongo dict conversion
        uid = str(user.get("_id") or user.get("id"))
        return {
            "id": uid,
            "username": user.get("username"),
            "email": user.get("email"),
            "is_active": user.get("is_active", True),
            "is_verified": user.get("is_verified", False),
            "is_admin": user.get("is_admin", False),
            "created_at": user.get("created_at") or datetime.datetime.utcnow()
        }
    # SQLAlchemy model
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "is_active": user.is_active,
        "is_verified": user.is_verified,
        "is_admin": user.is_admin,
        "created_at": user.created_at
    }
"""

AUTH_ENDPOINTS = """from datetime import datetime, timedelta
import random
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from app.db.session import get_db
from app.auth.schemas import (
    UserCreate, UserLogin, UserOut, TokenResponse,
    ForgotPasswordRequest, VerifyOTPRequest, ChangePasswordRequest, UpdateProfileRequest
)
from app.auth.service import (
    get_user_by_username_or_email, get_user_by_email, create_user_in_db,
    verify_password, create_access_token, get_current_user, to_user_out, hash_password
)
{% if db_type != 'none' and db_type != 'mongo' %}
from app.auth.models import User
{% endif %}
{% if db_mode == 'async' %}
from sqlalchemy import select
{% endif %}

router = APIRouter()

@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(user_in: UserCreate, db = Depends(get_db)):
    # Check if user already exists
    {% if db_mode == 'async' %}
    user_exists = await get_user_by_username_or_email(db, user_in.username)
    if not user_exists:
        user_exists = await get_user_by_username_or_email(db, user_in.email)
    {% else %}
    user_exists = get_user_by_username_or_email(db, user_in.username)
    if not user_exists:
        user_exists = get_user_by_username_or_email(db, user_in.email)
    {% endif %}
    
    if user_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email already registered"
        )
    
    {% if db_mode == 'async' %}
    new_user = await create_user_in_db(db, user_in)
    {% else %}
    new_user = create_user_in_db(db, user_in)
    {% endif %}
    return to_user_out(new_user)

@router.post("/login", response_model=TokenResponse)
async def login(credentials: UserLogin, db = Depends(get_db)):
    {% if db_mode == 'async' %}
    user = await get_user_by_username_or_email(db, credentials.username_or_email)
    {% else %}
    user = get_user_by_username_or_email(db, credentials.username_or_email)
    {% endif %}

    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid credentials"
        )
    
    # Handle dict vs object
    hashed_pw = user["hashed_password"] if isinstance(user, dict) else user.hashed_password
    if not verify_password(credentials.password, hashed_pw):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid credentials"
        )
    
    # Handle dict vs object for sub/id
    uid = str(user["_id"] if isinstance(user, dict) else user.id)
    token = create_access_token(data={"sub": uid})
    return {"access_token": token, "token_type": "bearer"}

@router.post("/logout")
async def logout(current_user = Depends(get_current_user)):
    # Standard JWT is stateless; client should drop token. 
    # Return success message.
    return {"message": "Successfully logged out. Please clear your token."}

@router.post("/verify-email")
async def verify_email(payload: VerifyOTPRequest, db = Depends(get_db)):
    {% if db_mode == 'async' %}
    user = await get_user_by_email(db, payload.email)
    {% else %}
    user = get_user_by_email(db, payload.email)
    {% endif %}
    
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    user_otp = user["otp"] if isinstance(user, dict) else user.otp
    user_otp_expiry = user["otp_expires_at"] if isinstance(user, dict) else user.otp_expires_at
    
    if not user_otp or user_otp != payload.otp:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OTP")
        
    if user_otp_expiry and user_otp_expiry < datetime.utcnow():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="OTP expired")
        
    # Mark verified
    {% if db_type == 'mongo' %}
    if db_mode == 'async':
        await db.users.update_one(
            {"email": payload.email},
            {"$set": {"is_verified": True}, "$unset": {"otp": "", "otp_expires_at": ""}}
        )
    else:
        db.users.update_one(
            {"email": payload.email},
            {"$set": {"is_verified": True}, "$unset": {"otp": "", "otp_expires_at": ""}}
        )
    {% elif db_type != 'none' %}
    user.is_verified = True
    user.otp = None
    user.otp_expires_at = None
    if db_mode == 'async':
        await db.flush()
    else:
        db.commit()
    {% endif %}
    
    return {"message": "Email verified successfully"}

@router.post("/forgot-password")
async def forgot_password(payload: ForgotPasswordRequest, db = Depends(get_db)):
    {% if db_mode == 'async' %}
    user = await get_user_by_email(db, payload.email)
    {% else %}
    user = get_user_by_email(db, payload.email)
    {% endif %}
    
    if not user:
        # Prevent user enumeration, return success even if user not found
        return {"message": "If email exists, verification code sent"}
        
    otp = f"{random.randint(100000, 999999)}"
    otp_expiry = datetime.utcnow() + timedelta(minutes=10)
    
    {% if db_type == 'mongo' %}
    if db_mode == 'async':
        await db.users.update_one(
            {"email": payload.email},
            {"$set": {"otp": otp, "otp_expires_at": otp_expiry}}
        )
    else:
        db.users.update_one(
            {"email": payload.email},
            {"$set": {"otp": otp, "otp_expires_at": otp_expiry}}
        )
    {% elif db_type != 'none' %}
    user.otp = otp
    user.otp_expires_at = otp_expiry
    if db_mode == 'async':
        await db.flush()
    else:
        db.commit()
    {% endif %}
    
    print(f"[EMAIL SIMULATION] Sent password reset OTP: {otp} to {payload.email}")
    return {"message": "Verification code sent successfully"}

@router.post("/verify-forgot-password-otp")
async def verify_forgot_password_otp(payload: VerifyOTPRequest, db = Depends(get_db)):
    {% if db_mode == 'async' %}
    user = await get_user_by_email(db, payload.email)
    {% else %}
    user = get_user_by_email(db, payload.email)
    {% endif %}
    
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        
    user_otp = user["otp"] if isinstance(user, dict) else user.otp
    user_otp_expiry = user["otp_expires_at"] if isinstance(user, dict) else user.otp_expires_at
    
    if not user_otp or user_otp != payload.otp:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OTP")
        
    if user_otp_expiry and user_otp_expiry < datetime.utcnow():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="OTP expired")
        
    # Return one-time token for reset
    uid = str(user["_id"] if isinstance(user, dict) else user.id)
    reset_token = create_access_token(data={"sub": uid, "purpose": "reset"}, expires_delta=timedelta(minutes=5))
    return {"reset_token": reset_token}

@router.put("/change-password")
async def change_password(payload: ChangePasswordRequest, current_user = Depends(get_current_user), db = Depends(get_db)):
    hashed_pw = current_user["hashed_password"] if isinstance(current_user, dict) else current_user.hashed_password
    if not verify_password(payload.old_password, hashed_pw):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Incorrect old password")
        
    new_hashed = hash_password(payload.new_password)
    
    {% if db_type == 'mongo' %}
    uid = current_user["_id"]
    if db_mode == 'async':
        await db.users.update_one({"_id": uid}, {"$set": {"hashed_password": new_hashed}})
    else:
        db.users.update_one({"_id": uid}, {"$set": {"hashed_password": new_hashed}})
    {% elif db_type != 'none' %}
    current_user.hashed_password = new_hashed
    if db_mode == 'async':
        await db.flush()
    else:
        db.commit()
    {% endif %}
    
    return {"message": "Password changed successfully"}

@router.put("/update-profile", response_model=UserOut)
async def update_profile(payload: UpdateProfileRequest, current_user = Depends(get_current_user), db = Depends(get_db)):
    # Check uniqueness of username/email if requested
    if payload.username:
        {% if db_mode == 'async' %}
        exists = await get_user_by_username_or_email(db, payload.username)
        {% else %}
        exists = get_user_by_username_or_email(db, payload.username)
        {% endif %}
        if exists:
            uid_exists = str(exists["_id"] if isinstance(exists, dict) else exists.id)
            uid_curr = str(current_user["_id"] if isinstance(current_user, dict) else current_user.id)
            if uid_exists != uid_curr:
                raise HTTPException(status_code=400, detail="Username already taken")
                
    if payload.email:
        {% if db_mode == 'async' %}
        exists = await get_user_by_email(db, payload.email)
        {% else %}
        exists = get_user_by_email(db, payload.email)
        {% endif %}
        if exists:
            uid_exists = str(exists["_id"] if isinstance(exists, dict) else exists.id)
            uid_curr = str(current_user["_id"] if isinstance(current_user, dict) else current_user.id)
            if uid_exists != uid_curr:
                raise HTTPException(status_code=400, detail="Email already taken")

    {% if db_type == 'mongo' %}
    uid = current_user["_id"]
    updates = {}
    if payload.username: updates["username"] = payload.username
    if payload.email: updates["email"] = payload.email
    if updates:
        if db_mode == 'async':
            await db.users.update_one({"_id": uid}, {"$set": updates})
        else:
            db.users.update_one({"_id": uid}, {"$set": updates})
        # refresh
        {% if db_mode == 'async' %}
        current_user = await db.users.find_one({"_id": uid})
        {% else %}
        current_user = db.users.find_one({"_id": uid})
        {% endif %}
    {% elif db_type != 'none' %}
    if payload.username: current_user.username = payload.username
    if payload.email: current_user.email = payload.email
    if db_mode == 'async':
        await db.flush()
    else:
        db.commit()
        db.refresh(current_user)
    {% endif %}
    
    return to_user_out(current_user)

@router.get("/users", response_model=List[UserOut])
async def list_users(current_user = Depends(get_current_user), db = Depends(get_db)):
    is_admin = current_user["is_admin"] if isinstance(current_user, dict) else current_user.is_admin
    if not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privilege required"
        )
        
    {% if db_type == 'mongo' %}
    {% if db_mode == 'async' %}
    cursor = db.users.find()
    users = await cursor.to_list(length=100)
    {% else %}
    users = list(db.users.find().limit(100))
    {% endif %}
    {% elif db_type != 'none' %}
    {% if db_mode == 'async' %}
    result = await db.execute(select(User).limit(100))
    users = result.scalars().all()
    {% else %}
    users = db.query(User).limit(100).all()
    {% endif %}
    {% else %}
    users = []
    {% endif %}
    
    return [to_user_out(u) for u in users]
"""


# APP SCAFFOLDING TEMPLATES

APP_INIT = """# App router configuration
"""

APP_ENDPOINTS = """from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from app.db.session import get_db
from app.{{ app_name }}.schemas import {{ app_name | capitalize }}Create, {{ app_name | capitalize }}Out
from app.{{ app_name }}.service import {{ app_name }}_service

router = APIRouter()

@router.post("/", response_model={{ app_name | capitalize }}Out, status_code=status.HTTP_201_CREATED)
async def create_item(item_in: {{ app_name | capitalize }}Create, db = Depends(get_db)):
    {% if db_mode == 'async' %}
    return await {{ app_name }}_service.create(db, item_in)
    {% else %}
    return {{ app_name }}_service.create(db, item_in)
    {% endif %}

@router.get("/", response_model=List[{{ app_name | capitalize }}Out])
async def read_items(db = Depends(get_db)):
    {% if db_mode == 'async' %}
    return await {{ app_name }}_service.get_all(db)
    {% else %}
    return {{ app_name }}_service.get_all(db)
    {% endif %}

@router.get("/{item_id}", response_model={{ app_name | capitalize }}Out)
async def read_item_by_id(item_id: {% if db_type == 'mongo' %}str{% else %}int{% endif %}, db = Depends(get_db)):
    {% if db_mode == 'async' %}
    item = await {{ app_name }}_service.get_by_id(db, item_id)
    {% else %}
    item = {{ app_name }}_service.get_by_id(db, item_id)
    {% endif %}
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item
"""

APP_MODELS = """{% if db_type == 'mongo' or db_type == 'none' %}
# No SQL models needed for {{ db_type }}
{% else %}
from sqlalchemy import Column, Integer, String
from app.db.session import Base

class {{ app_name | capitalize }}(Base):
    __tablename__ = "{{ app_name }}s"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(100), nullable=False)
    description = Column(String(255), nullable=True)
{% endif %}
"""

APP_SCHEMAS = """from pydantic import BaseModel, ConfigDict
from typing import Optional

class {{ app_name | capitalize }}Base(BaseModel):
    title: str
    description: Optional[str] = None

class {{ app_name | capitalize }}Create({{ app_name | capitalize }}Base):
    pass

class {{ app_name | capitalize }}Out({{ app_name | capitalize }}Base):
    id: {% if db_type == 'mongo' %}str{% else %}int{% endif %}

    model_config = ConfigDict(from_attributes=True)
"""

APP_SERVICE = """from app.{{ app_name }}.schemas import {{ app_name | capitalize }}Create
{% if db_type == 'mongo' %}
from bson import ObjectId
{% elif db_type != 'none' %}
from app.{{ app_name }}.models import {{ app_name | capitalize }}
{% if db_mode == 'async' %}
from sqlalchemy import select
{% endif %}
{% endif %}

class {{ app_name | capitalize }}Service:
    {% if db_mode == 'async' %}
    async def create(self, db, item_in: {{ app_name | capitalize }}Create):
        {% if db_type == 'mongo' %}
        item_dict = item_in.model_dump()
        result = await db.{{ app_name }}s.insert_one(item_dict)
        item_dict["id"] = str(result.inserted_id)
        return item_dict
        {% elif db_type != 'none' %}
        db_item = {{ app_name | capitalize }}(
            title=item_in.title,
            description=item_in.description
        )
        db.add(db_item)
        await db.flush()
        return db_item
        {% else %}
        return {"id": "1", "title": item_in.title, "description": item_in.description}
        {% endif %}

    async def get_all(self, db):
        {% if db_type == 'mongo' %}
        cursor = db.{{ app_name }}s.find()
        items = await cursor.to_list(length=100)
        for item in items:
            item["id"] = str(item["_id"])
        return items
        {% elif db_type != 'none' %}
        result = await db.execute(select({{ app_name | capitalize }}).limit(100))
        return result.scalars().all()
        {% else %}
        return []
        {% endif %}

    async def get_by_id(self, db, item_id: {% if db_type == 'mongo' %}str{% else %}int{% endif %}):
        {% if db_type == 'mongo' %}
        try:
            item = await db.{{ app_name }}s.find_one({"_id": ObjectId(item_id)})
            if item:
                item["id"] = str(item["_id"])
            return item
        except Exception:
            return None
        {% elif db_type != 'none' %}
        result = await db.execute(select({{ app_name | capitalize }}).where({{ app_name | capitalize }}.id == item_id))
        return result.scalars().first()
        {% else %}
        return None
        {% endif %}
        
    {% else %}
    # Sync methods
    def create(self, db, item_in: {{ app_name | capitalize }}Create):
        {% if db_type == 'mongo' %}
        item_dict = item_in.model_dump()
        result = db.{{ app_name }}s.insert_one(item_dict)
        item_dict["id"] = str(result.inserted_id)
        return item_dict
        {% elif db_type != 'none' %}
        db_item = {{ app_name | capitalize }}(
            title=item_in.title,
            description=item_in.description
        )
        db.add(db_item)
        db.commit()
        db.refresh(db_item)
        return db_item
        {% else %}
        return {"id": 1, "title": item_in.title, "description": item_in.description}
        {% endif %}

    def get_all(self, db):
        {% if db_type == 'mongo' %}
        items = list(db.{{ app_name }}s.find().limit(100))
        for item in items:
            item["id"] = str(item["_id"])
        return items
        {% elif db_type != 'none' %}
        return db.query({{ app_name | capitalize }}).limit(100).all()
        {% else %}
        return []
        {% endif %}

    def get_by_id(self, db, item_id: {% if db_type == 'mongo' %}str{% else %}int{% endif %}):
        {% if db_type == 'mongo' %}
        try:
            item = db.{{ app_name }}s.find_one({"_id": ObjectId(item_id)})
            if item:
                item["id"] = str(item["_id"])
            return item
        except Exception:
            return None
        {% elif db_type != 'none' %}
        return db.query({{ app_name | capitalize }}).filter({{ app_name | capitalize }}.id == item_id).first()
        {% else %}
        return None
        {% endif %}
    {% endif %}

{{ app_name }}_service = {{ app_name | capitalize }}Service()
"""
