from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from jose import JWTError, jwt
import bcrypt
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from app.utils.exceptions import CredentialsException

router = APIRouter(prefix="/api/auth", tags=["Auth"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> dict:
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        username: str = payload.get("sub")
        if username is None:
            raise CredentialsException()
    except JWTError:
        raise CredentialsException()

    result = await db.execute(
        text("SELECT id, username, email, is_active, role FROM app_users WHERE username = :username"),
        {"username": username},
    )
    user = result.mappings().first()
    if user is None:
        raise CredentialsException()
    return dict(user)


async def require_admin(current_user: dict = Depends(get_current_user)) -> dict:
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user


@router.post("/register", response_model=UserResponse)
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(
        text("SELECT id FROM app_users WHERE username = :u OR email = :e"),
        {"u": req.username, "e": req.email},
    )
    if existing.first():
        raise HTTPException(status_code=400, detail="Username or email already exists")

    hashed = hash_password(req.password)
    result = await db.execute(
        text("""
            INSERT INTO app_users (username, email, hashed_password)
            VALUES (:username, :email, :hashed_password)
            RETURNING id, username, email, is_active
        """),
        {"username": req.username, "email": req.email, "hashed_password": hashed},
    )
    await db.commit()
    user = result.mappings().first()
    return UserResponse(id=str(user["id"]), **{k: user[k] for k in ("username", "email", "is_active")})


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        text("SELECT id, username, hashed_password, is_active, role FROM app_users WHERE username = :username"),
        {"username": req.username},
    )
    user = result.mappings().first()
    if not user or not verify_password(req.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    if not user["is_active"]:
        raise HTTPException(status_code=403, detail="Account is disabled")

    token = create_access_token({"sub": user["username"], "role": user.get("role", "viewer")})
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserResponse)
async def me(current_user: dict = Depends(get_current_user)):
    return UserResponse(
        id=str(current_user["id"]),
        username=current_user["username"],
        email=current_user["email"],
        is_active=current_user["is_active"],
        role=current_user.get("role", "viewer"),
    )
