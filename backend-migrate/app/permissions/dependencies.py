from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Union
from app.database import get_db
from app.users.repository import get_user
from app.permissions.models import Permission, Role


def require_permission(permission: str, guard_name: str = 'web'):
    """
    FastAPI dependency для проверки разрешения у текущего пользователя.
    Использование: current_user: User = Depends(require_permission("users.delete"))
    """
    async def check_permission(
        current_user_id: int,  # В реальном приложении это будет из JWT токена
        db: Session = Depends(get_db)
    ):
        from app.users.models import User
        user = get_user(db, current_user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )

        if not user.has_permission(permission, guard_name, db):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"User does not have permission: {permission}"
            )

        return user

    return check_permission


def require_any_permission(permissions: List[str], guard_name: str = 'web'):
    """
    FastAPI dependency для проверки хотя бы одного разрешения.
    """
    async def check_permission(
        current_user_id: int,
        db: Session = Depends(get_db)
    ):
        from app.users.models import User
        user = get_user(db, current_user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )

        if not user.has_any_permission(permissions, guard_name, db):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"User does not have any of the required permissions: {permissions}"
            )

        return user

    return check_permission


def require_all_permissions(permissions: List[str], guard_name: str = 'web'):
    """
    FastAPI dependency для проверки всех разрешений.
    """
    async def check_permission(
        current_user_id: int,
        db: Session = Depends(get_db)
    ):
        from app.users.models import User
        user = get_user(db, current_user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )

        if not user.has_all_permissions(permissions, guard_name, db):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"User does not have all required permissions: {permissions}"
            )

        return user

    return check_permission


def require_role(role: Union[str, Role], guard_name: str = 'web'):
    """
    FastAPI dependency для проверки роли у текущего пользователя.
    """
    async def check_role(
        current_user_id: int,
        db: Session = Depends(get_db)
    ):
        from app.users.models import User
        user = get_user(db, current_user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )

        if not user.has_role(role, guard_name, db):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"User does not have role: {role}"
            )

        return user

    return check_role


def require_any_role(roles: List[Union[str, Role]], guard_name: str = 'web'):
    """
    FastAPI dependency для проверки хотя бы одной роли.
    """
    async def check_role(
        current_user_id: int,
        db: Session = Depends(get_db)
    ):
        from app.users.models import User
        user = get_user(db, current_user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )

        if not user.has_any_role(roles, guard_name, db):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"User does not have any of the required roles: {roles}"
            )

        return user

    return check_role


def require_all_roles(roles: List[Union[str, Role]], guard_name: str = 'web'):
    """
    FastAPI dependency для проверки всех ролей.
    """
    async def check_role(
        current_user_id: int,
        db: Session = Depends(get_db)
    ):
        from app.users.models import User
        user = get_user(db, current_user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )

        if not user.has_all_roles(roles, guard_name, db):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"User does not have all required roles: {roles}"
            )

        return user

    return check_role


# Примечание: В реальном приложении current_user_id должен получаться из JWT токена
# через отдельный dependency, например:
# 
# async def get_current_user(
#     token: str = Depends(oauth2_scheme),
#     db: Session = Depends(get_db)
# ) -> User:
#     # Декодируем токен и получаем user_id
#     payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
#     user_id: int = payload.get("sub")
#     user = get_user(db, user_id)
#     if user is None:
#         raise HTTPException(status_code=401, detail="User not found")
#     return user
#
# Тогда dependencies будут выглядеть так:
# def require_permission(permission: str, guard_name: str = 'web'):
#     async def check_permission(
#         current_user: User = Depends(get_current_user)
#     ):
#         if not current_user.has_permission(permission, guard_name):
#             raise HTTPException(status_code=403, detail="Forbidden")
#         return current_user
#     return check_permission

