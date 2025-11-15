from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.permissions import service, schemas
from app.database import get_db

router = APIRouter(prefix="/permissions", tags=["permissions"])


# Permission endpoints
@router.post("/permissions", response_model=schemas.Permission, status_code=201)
def create_permission(
    permission: schemas.PermissionCreate,
    db: Session = Depends(get_db)
):
    """Создать новое разрешение"""
    return service.create_permission_service(db, permission)


@router.get("/permissions", response_model=List[schemas.Permission])
def read_permissions(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    guard_name: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Получить список разрешений"""
    return service.get_permissions_service(db, skip=skip, limit=limit, guard_name=guard_name)


@router.get("/permissions/{permission_id}", response_model=schemas.Permission)
def read_permission(
    permission_id: int,
    db: Session = Depends(get_db)
):
    """Получить разрешение по ID"""
    return service.get_permission_service(db, permission_id)


@router.put("/permissions/{permission_id}", response_model=schemas.Permission)
def update_permission(
    permission_id: int,
    permission: schemas.PermissionUpdate,
    db: Session = Depends(get_db)
):
    """Обновить разрешение"""
    return service.update_permission_service(db, permission_id, permission)


@router.delete("/permissions/{permission_id}", response_model=schemas.Permission)
def delete_permission(
    permission_id: int,
    db: Session = Depends(get_db)
):
    """Удалить разрешение"""
    return service.delete_permission_service(db, permission_id)


# Role endpoints
@router.post("/roles", response_model=schemas.Role, status_code=201)
def create_role(
    role: schemas.RoleCreate,
    db: Session = Depends(get_db)
):
    """Создать новую роль"""
    return service.create_role_service(db, role)


@router.get("/roles", response_model=List[schemas.Role])
def read_roles(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    guard_name: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Получить список ролей"""
    return service.get_roles_service(db, skip=skip, limit=limit, guard_name=guard_name)


@router.get("/roles/{role_id}", response_model=schemas.Role)
def read_role(
    role_id: int,
    db: Session = Depends(get_db)
):
    """Получить роль по ID"""
    return service.get_role_service(db, role_id)


@router.put("/roles/{role_id}", response_model=schemas.Role)
def update_role(
    role_id: int,
    role: schemas.RoleUpdate,
    db: Session = Depends(get_db)
):
    """Обновить роль"""
    return service.update_role_service(db, role_id, role)


@router.delete("/roles/{role_id}", response_model=schemas.Role)
def delete_role(
    role_id: int,
    db: Session = Depends(get_db)
):
    """Удалить роль"""
    return service.delete_role_service(db, role_id)


# User role assignment endpoints
@router.post("/users/{user_id}/roles", response_model=schemas.UserRolesResponse)
def assign_role_to_user(
    user_id: int,
    request: schemas.AssignRoleRequest,
    db: Session = Depends(get_db)
):
    """Назначить роль пользователю"""
    return service.assign_role_to_user_service(db, user_id, request.role_name, request.guard_name)


@router.delete("/users/{user_id}/roles", response_model=schemas.UserRolesResponse)
def remove_role_from_user(
    user_id: int,
    role_name: str = Query(...),
    guard_name: str = Query('web'),
    db: Session = Depends(get_db)
):
    """Удалить роль у пользователя"""
    return service.remove_role_from_user_service(db, user_id, role_name, guard_name)


@router.put("/users/{user_id}/roles", response_model=schemas.UserRolesResponse)
def sync_roles_for_user(
    user_id: int,
    request: schemas.SyncRolesRequest,
    db: Session = Depends(get_db)
):
    """Синхронизировать роли пользователя (удалить все и назначить указанные)"""
    return service.sync_roles_for_user_service(db, user_id, request.role_names, request.guard_name)


@router.get("/users/{user_id}/roles", response_model=schemas.UserRolesResponse)
def get_user_roles(
    user_id: int,
    guard_name: str = Query('web'),
    db: Session = Depends(get_db)
):
    """Получить роли пользователя"""
    return service.get_user_roles_service(db, user_id, guard_name)


# User permission assignment endpoints
@router.post("/users/{user_id}/permissions", response_model=schemas.UserPermissionsResponse)
def assign_permission_to_user(
    user_id: int,
    request: schemas.AssignPermissionRequest,
    db: Session = Depends(get_db)
):
    """Назначить прямое разрешение пользователю"""
    return service.assign_permission_to_user_service(db, user_id, request.permission_name, request.guard_name)


@router.delete("/users/{user_id}/permissions", response_model=schemas.UserPermissionsResponse)
def remove_permission_from_user(
    user_id: int,
    permission_name: str = Query(...),
    guard_name: str = Query('web'),
    db: Session = Depends(get_db)
):
    """Удалить прямое разрешение у пользователя"""
    return service.remove_permission_from_user_service(db, user_id, permission_name, guard_name)


@router.get("/users/{user_id}/permissions", response_model=schemas.UserPermissionsResponse)
def get_user_permissions(
    user_id: int,
    guard_name: str = Query('web'),
    db: Session = Depends(get_db)
):
    """Получить все разрешения пользователя (прямые + через роли)"""
    return service.get_user_permissions_service(db, user_id, guard_name)


# Role-Permission assignment endpoints
@router.post("/roles/{role_id}/permissions/{permission_id}", response_model=schemas.Role)
def assign_permission_to_role(
    role_id: int,
    permission_id: int,
    db: Session = Depends(get_db)
):
    """Назначить разрешение роли"""
    return service.assign_permission_to_role_service(db, role_id, permission_id)


@router.delete("/roles/{role_id}/permissions/{permission_id}", response_model=schemas.Role)
def revoke_permission_from_role(
    role_id: int,
    permission_id: int,
    db: Session = Depends(get_db)
):
    """Удалить разрешение у роли"""
    return service.revoke_permission_from_role_service(db, role_id, permission_id)

