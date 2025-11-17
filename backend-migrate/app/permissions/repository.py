from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import Optional, List
from app.permissions.models import Permission, Role, ModelHasPermission, ModelHasRole


# Permission repository
def get_permission(db: Session, permission_id: int) -> Optional[Permission]:
    """Получить пермиссию по ID"""
    return db.query(Permission).filter(Permission.id == permission_id).first()


def get_permission_by_name(db: Session, name: str, guard_name: str = 'web') -> Optional[Permission]:
    """Получить пермиссию по имени и guard"""
    return db.query(Permission).filter(
        and_(Permission.name == name, Permission.guard_name == guard_name)
    ).first()


def get_permissions(db: Session, skip: int = 0, limit: int = 100, guard_name: Optional[str] = None) -> List[Permission]:
    """Получить список пермиссий"""
    query = db.query(Permission)
    if guard_name:
        query = query.filter(Permission.guard_name == guard_name)
    return query.offset(skip).limit(limit).all()


def create_permission(db: Session, name: str, guard_name: str = 'web') -> Permission:
    """Создать новую пермиссию"""
    # Проверяем, не существует ли уже такая пермиссия
    existing = get_permission_by_name(db, name, guard_name)
    if existing:
        raise ValueError(f"Permission '{name}' with guard '{guard_name}' already exists")

    db_permission = Permission(name=name, guard_name=guard_name)
    db.add(db_permission)
    db.commit()
    db.refresh(db_permission)
    return db_permission


def update_permission(db: Session, permission_id: int, name: Optional[str] = None, guard_name: Optional[str] = None) -> Optional[Permission]:
    """Обновить пермиссию"""
    db_permission = get_permission(db, permission_id)
    if not db_permission:
        return None

    if name is not None:
        # Проверяем уникальность, если меняем имя
        if name != db_permission.name:
            existing = get_permission_by_name(db, name, guard_name or db_permission.guard_name)
            if existing:
                raise ValueError(f"Permission '{name}' with guard '{guard_name or db_permission.guard_name}' already exists")
        db_permission.name = name

    if guard_name is not None:
        # Проверяем уникальность, если меняем guard
        if guard_name != db_permission.guard_name:
            existing = get_permission_by_name(db, name or db_permission.name, guard_name)
            if existing:
                raise ValueError(f"Permission '{name or db_permission.name}' with guard '{guard_name}' already exists")
        db_permission.guard_name = guard_name

    db.commit()
    db.refresh(db_permission)
    return db_permission


def delete_permission(db: Session, permission_id: int) -> Optional[Permission]:
    """Удалить пермиссию"""
    db_permission = get_permission(db, permission_id)
    if db_permission:
        db.delete(db_permission)
        db.commit()
    return db_permission


# Role repository
def get_role(db: Session, role_id: int) -> Optional[Role]:
    """Получить роль по ID"""
    return db.query(Role).filter(Role.id == role_id).first()


def get_role_by_name(db: Session, name: str, guard_name: str = 'web') -> Optional[Role]:
    """Получить роль по имени и guard"""
    return db.query(Role).filter(
        and_(Role.name == name, Role.guard_name == guard_name)
    ).first()


def get_roles(db: Session, skip: int = 0, limit: int = 100, guard_name: Optional[str] = None) -> List[Role]:
    """Получить список ролей"""
    query = db.query(Role)
    if guard_name:
        query = query.filter(Role.guard_name == guard_name)
    return query.offset(skip).limit(limit).all()


def create_role(db: Session, name: str, guard_name: str = 'web') -> Role:
    """Создать новую роль"""
    # Проверяем, не существует ли уже такая роль
    existing = get_role_by_name(db, name, guard_name)
    if existing:
        raise ValueError(f"Role '{name}' with guard '{guard_name}' already exists")

    db_role = Role(name=name, guard_name=guard_name)
    db.add(db_role)
    db.commit()
    db.refresh(db_role)
    return db_role


def update_role(db: Session, role_id: int, name: Optional[str] = None, guard_name: Optional[str] = None) -> Optional[Role]:
    """Обновить роль"""
    db_role = get_role(db, role_id)
    if not db_role:
        return None

    if name is not None:
        # Проверяем уникальность, если меняем имя
        if name != db_role.name:
            existing = get_role_by_name(db, name, guard_name or db_role.guard_name)
            if existing:
                raise ValueError(f"Role '{name}' with guard '{guard_name or db_role.guard_name}' already exists")
        db_role.name = name

    if guard_name is not None:
        # Проверяем уникальность, если меняем guard
        if guard_name != db_role.guard_name:
            existing = get_role_by_name(db, name or db_role.name, guard_name)
            if existing:
                raise ValueError(f"Role '{name or db_role.name}' with guard '{guard_name}' already exists")
        db_role.guard_name = guard_name

    db.commit()
    db.refresh(db_role)
    return db_role


def delete_role(db: Session, role_id: int) -> Optional[Role]:
    """Удалить роль"""
    db_role = get_role(db, role_id)
    if db_role:
        db.delete(db_role)
        db.commit()
    return db_role


def assign_permission_to_role(db: Session, role_id: int, permission_id: int) -> Role:
    """Назначить пермиссию роли"""
    role = get_role(db, role_id)
    if not role:
        raise ValueError(f"Role with id {role_id} not found")

    permission = get_permission(db, permission_id)
    if not permission:
        raise ValueError(f"Permission with id {permission_id} not found")

    if permission not in role.permissions:
        role.permissions.append(permission)
        db.commit()
        db.refresh(role)

    return role


def revoke_permission_from_role(db: Session, role_id: int, permission_id: int) -> Role:
    """Удалить пермиссию у роли"""
    role = get_role(db, role_id)
    if not role:
        raise ValueError(f"Role with id {role_id} not found")

    permission = get_permission(db, permission_id)
    if not permission:
        raise ValueError(f"Permission with id {permission_id} not found")

    if permission in role.permissions:
        role.permissions.remove(permission)
        db.commit()
        db.refresh(role)

    return role


def sync_permissions_to_role(db: Session, role_id: int, permission_ids: List[int]) -> Role:
    """Синхронизировать пермиссии роли"""
    role = get_role(db, role_id)
    if not role:
        raise ValueError(f"Role with id {role_id} not found")

    permissions = db.query(Permission).filter(Permission.id.in_(permission_ids)).all()
    role.permissions = permissions
    db.commit()
    db.refresh(role)

    return role

