"""
Authentication API
"""
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from database.connection import get_db
from database.models import Student
from database.schemas import StudentRegister, StudentLogin, TokenResponse, StudentProfile

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


async def get_current_student(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> Student:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    result = await db.execute(select(Student).where(Student.username == username))
    student = result.scalar_one_or_none()
    if student is None:
        raise credentials_exception
    return student


@router.post("/register", response_model=TokenResponse)
async def register(data: StudentRegister, db: AsyncSession = Depends(get_db)):
    # Check existing
    result = await db.execute(
        select(Student).where(
            (Student.username == data.username) | (Student.email == data.email)
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Username or email already registered")

    student = Student(
        username=data.username,
        email=data.email,
        hashed_password=pwd_context.hash(data.password),
        full_name=data.full_name,
        cognitive_profile={
            "logical": 0.5, "spatial": 0.5, "verbal": 0.5,
            "abstract": 0.5, "analytical": 0.5, "creative": 0.5,
        },
    )
    db.add(student)
    await db.commit()
    await db.refresh(student)

    token = create_access_token({"sub": student.username})
    return TokenResponse(access_token=token, student_id=str(student.id))


@router.post("/login", response_model=TokenResponse)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Student).where(Student.username == form_data.username)
    )
    student = result.scalar_one_or_none()

    if not student or not pwd_context.verify(form_data.password, student.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )

    token = create_access_token({"sub": student.username})
    return TokenResponse(access_token=token, student_id=str(student.id))


@router.get("/me", response_model=StudentProfile)
async def get_me(student: Student = Depends(get_current_student)):
    return student
