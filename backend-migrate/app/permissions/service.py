from sqlalchemy.orm import Session
from fastapi import HTTPException
from typing import List
from app.permissions import repository, schemas
from app.users.repository import get_user


# Permission services
def get_permission_service(db: Session, permission_id: int) -> schemas.Permission:
    """Получить пермиссию по ID"""
    db_permission = repository.get_permission(db, permission_id)
    if db_permission is None:
        raise HTTPException(status_code=404, detail="Permission not found")
    return schemas.Permission.model_validate(db_permission)


def get_permissions_service(db: Session, skip: int = 0, limit: int = 100, guard_name: str = None) -> List[schemas.Permission]:
    """Получить список пермиссий"""
    db_permissions = repository.get_permissions(db, skip=skip, limit=limit, guard_name=guard_name)
    return [schemas.Permission.model_validate(p) for p in db_permissions]


def create_permission_service(db: Session, permission: schemas.PermissionCreate) -> schemas.Permission:
    """Создать новую пермиссию"""
    try:
        db_permission = repository.create_permission(db, permission.name, permission.guard_name)
        return schemas.Permission.model_validate(db_permission)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


def update_permission_service(db: Session, permission_id: int, permission: schemas.PermissionUpdate) -> schemas.Permission:
    """Обновить пермиссию"""
    try:
        db_permission = repository.update_permission(
            db, permission_id, permission.name, permission.guard_name
        )
        if db_permission is None:
            raise HTTPException(status_code=404, detail="Permission not found")
        return schemas.Permission.model_validate(db_permission)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


def delete_permission_service(db: Session, permission_id: int) -> schemas.Permission:
    """Удалить пермиссию"""
    db_permission = repository.delete_permission(db, permission_id)
    if db_permission is None:
        raise HTTPException(status_code=404, detail="Permission not found")
    return schemas.Permission.model_validate(db_permission)


# Role services
def get_role_service(db: Session, role_id: int) -> schemas.Role:
    """Получить роль по ID"""
    db_role = repository.get_role(db, role_id)
    if db_role is None:
        raise HTTPException(status_code=404, detail="Role not found")
    return schemas.Role.model_validate(db_role)


def get_roles_service(db: Session, skip: int = 0, limit: int = 100, guard_name: str = None) -> List[schemas.Role]:
    """Получить список ролей"""
    db_roles = repository.get_roles(db, skip=skip, limit=limit, guard_name=guard_name)
    return [schemas.Role.model_validate(r) for r in db_roles]


def create_role_service(db: Session, role: schemas.RoleCreate) -> schemas.Role:
    """Создать новую роль"""
    try:
        db_role = repository.create_role(db, role.name, role.guard_name)
        return schemas.Role.model_validate(db_role)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


def update_role_service(db: Session, role_id: int, role: schemas.RoleUpdate) -> schemas.Role:
    """Обновить роль"""
    try:
        db_role = repository.update_role(db, role_id, role.name, role.guard_name)
        if db_role is None:
            raise HTTPException(status_code=404, detail="Role not found")
        return schemas.Role.model_validate(db_role)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


def delete_role_service(db: Session, role_id: int) -> schemas.Role:
    """Удалить роль"""
    db_role = repository.delete_role(db, role_id)
    if db_role is None:
        raise HTTPException(status_code=404, detail="Role not found")
    return schemas.Role.model_validate(db_role)


# User role/permission assignment services
def assign_role_to_user_service(db: Session, user_id: int, role_name: str, guard_name: str = 'web') -> schemas.UserRolesResponse:
    """Назначить роль пользователю"""
    db_user = get_user(db, user_id)
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")

    try:
        db_user.assign_role(role_name, guard_name, db)
        db.refresh(db_user)
        roles = db_user.get_roles(guard_name, db)
        return schemas.UserRolesResponse(
            user_id=user_id,
            roles=[schemas.Role.model_validate(r) for r in roles]
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


def remove_role_from_user_service(db: Session, user_id: int, role_name: str, guard_name: str = 'web') -> schemas.UserRolesResponse:
    """Удалить роль у пользователя"""
    db_user = get_user(db, user_id)
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")

    db_user.remove_role(role_name, guard_name, db)
    db.refresh(db_user)
    roles = db_user.get_roles(guard_name, db)
    return schemas.UserRolesResponse(
        user_id=user_id,
        roles=[schemas.Role.model_validate(r) for r in roles]
    )


def sync_roles_for_user_service(db: Session, user_id: int, role_names: List[str], guard_name: str = 'web') -> schemas.UserRolesResponse:
    """Синхронизировать роли пользователя"""
    db_user = get_user(db, user_id)
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")

    try:
        db_user.sync_roles(role_names, guard_name, db)
        db.refresh(db_user)
        roles = db_user.get_roles(guard_name, db)
        return schemas.UserRolesResponse(
            user_id=user_id,
            roles=[schemas.Role.model_validate(r) for r in roles]
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


def get_user_roles_service(db: Session, user_id: int, guard_name: str = 'web') -> schemas.UserRolesResponse:
    """Получить роли пользователя"""
    db_user = get_user(db, user_id)
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")

    roles = db_user.get_roles(guard_name, db)
    return schemas.UserRolesResponse(
        user_id=user_id,
        roles=[schemas.Role.model_validate(r) for r in roles]
    )


def assign_permission_to_user_service(db: Session, user_id: int, permission_name: str, guard_name: str = 'web') -> schemas.UserPermissionsResponse:
    """Назначить прямое разрешение пользователю"""
    db_user = get_user(db, user_id)
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")

    try:
        db_user.give_permission(permission_name, guard_name, db)
        db.refresh(db_user)
        return get_user_permissions_service(db, user_id, guard_name)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


def remove_permission_from_user_service(db: Session, user_id: int, permission_name: str, guard_name: str = 'web') -> schemas.UserPermissionsResponse:
    """Удалить прямое разрешение у пользователя"""
    db_user = get_user(db, user_id)
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")

    db_user.revoke_permission(permission_name, guard_name, db)
    db.refresh(db_user)
    return get_user_permissions_service(db, user_id, guard_name)


def get_user_permissions_service(db: Session, user_id: int, guard_name: str = 'web') -> schemas.UserPermissionsResponse:
    """Получить все разрешения пользователя"""
    db_user = get_user(db, user_id)
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")

    all_permissions = db_user.get_all_permissions(guard_name, db)
    direct_permissions = db_user.get_direct_permissions(guard_name, db)
    
    # Получаем разрешения через роли
    role_permission_ids = {p.id for p in all_permissions if p.id not in {dp.id for dp in direct_permissions}}
    role_permissions = [p for p in all_permissions if p.id in role_permission_ids]

    return schemas.UserPermissionsResponse(
        user_id=user_id,
        permissions=[schemas.Permission.model_validate(p) for p in all_permissions],
        direct_permissions=[schemas.Permission.model_validate(p) for p in direct_permissions],
        role_permissions=[schemas.Permission.model_validate(p) for p in role_permissions]
    )


# Role-Permission assignment services
def assign_permission_to_role_service(db: Session, role_id: int, permission_id: int) -> schemas.Role:
    """Назначить пермиссию роли"""
    try:
        db_role = repository.assign_permission_to_role(db, role_id, permission_id)
        return schemas.Role.model_validate(db_role)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


def revoke_permission_from_role_service(db: Session, role_id: int, permission_id: int) -> schemas.Role:
    """Удалить пермиссию у роли"""
    try:
        db_role = repository.revoke_permission_from_role(db, role_id, permission_id)
        return schemas.Role.model_validate(db_role)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

