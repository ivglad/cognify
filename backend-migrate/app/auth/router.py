from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth import security, dependencies, schemas
from app.users import repository, models
from config.app import app_settings

router = APIRouter(prefix="/auth", tags=["auth"])


def authenticate_user(db: Session, username: str, password: str):
    """Аутентифицирует пользователя по email/username и паролю"""
    # Пробуем найти по email
    user = repository.get_user_by_email(db, username)
    
    # Если не нашли по email, пробуем по username
    if not user:
        user = db.query(models.User).filter(models.User.username == username).first()
    
    if not user:
        return False
    
    if not security.verify_password(password, user.password):
        return False
    
    return user


@router.post("/login", response_model=schemas.Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """
    OAuth2 совместимый endpoint для входа.
    Использует стандартный OAuth2PasswordRequestForm.
    """
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=app_settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = security.create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/register", response_model=schemas.Token)
async def register(
    user_data: schemas.RegisterRequest,
    db: Session = Depends(get_db)
):
    """Регистрация нового пользователя"""
    # Проверка на существование email
    if repository.get_user_by_email(db, user_data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Проверка на существование username
    if db.query(models.User).filter(models.User.username == user_data.username).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )
    
    # Создаем пользователя с хешированным паролем
    hashed_password = security.get_password_hash(user_data.password)
    db_user = models.User(
        email=user_data.email,
        username=user_data.username,
        password=hashed_password,
        full_name=user_data.full_name,
        phone=user_data.phone,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    # Создаем токен для нового пользователя
    access_token_expires = timedelta(minutes=app_settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = security.create_access_token(
        data={"sub": db_user.email}, expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me")
async def read_users_me(
    current_user: models.User = Depends(dependencies.get_current_active_user)
):
    """Получить информацию о текущем пользователе"""
    from app.users.schemas import User
    return User.model_validate(current_user)

