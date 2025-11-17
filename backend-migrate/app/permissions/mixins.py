from typing import List, Union, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.permissions.models import Role, Permission, ModelHasRole, ModelHasPermission


class HasRoles:
    """Mixin для добавления функциональности ролей и пермиссий к модели User (аналог Spatie HasRoles trait)"""

    def has_role(self, role: Union[str, Role], guard_name: str = 'web', db: Optional[Session] = None) -> bool:
        """Проверяет, имеет ли пользователь указанную роль"""
        if isinstance(role, Role):
            role_name = role.name
            guard_name = role.guard_name
        else:
            role_name = role

        # Получаем сессию из параметра или из объекта
        if db is None:
            db = self._get_db_session()
        if not db:
            raise ValueError("Database session is required. Pass 'db' parameter or ensure object is attached to a session.")

        model_type = self.__class__.__name__
        role_obj = db.query(Role).filter(
            and_(Role.name == role_name, Role.guard_name == guard_name)
        ).first()

        if not role_obj:
            return False

        model_role = db.query(ModelHasRole).filter(
            and_(
                ModelHasRole.model_type == model_type,
                ModelHasRole.model_id == self.id,
                ModelHasRole.role_id == role_obj.id
            )
        ).first()

        return model_role is not None

    def has_any_role(self, roles: List[Union[str, Role]], guard_name: str = 'web', db: Optional[Session] = None) -> bool:
        """Проверяет, имеет ли пользователь хотя бы одну из указанных ролей"""
        return any(self.has_role(role, guard_name, db) for role in roles)

    def has_all_roles(self, roles: List[Union[str, Role]], guard_name: str = 'web', db: Optional[Session] = None) -> bool:
        """Проверяет, имеет ли пользователь все указанные роли"""
        return all(self.has_role(role, guard_name, db) for role in roles)

    def has_permission(self, permission: Union[str, Permission], guard_name: str = 'web', db: Optional[Session] = None) -> bool:
        """Проверяет, имеет ли пользователь указанное разрешение (прямое или через роль)"""
        if isinstance(permission, Permission):
            permission_name = permission.name
            guard_name = permission.guard_name
        else:
            permission_name = permission

        if db is None:
            db = self._get_db_session()
        if not db:
            raise ValueError("Database session is required. Pass 'db' parameter or ensure object is attached to a session.")

        model_type = self.__class__.__name__

        # Проверяем прямое разрешение
        permission_obj = db.query(Permission).filter(
            and_(Permission.name == permission_name, Permission.guard_name == guard_name)
        ).first()

        if not permission_obj:
            return False

        # Проверяем прямое назначение пермиссии
        model_permission = db.query(ModelHasPermission).filter(
            and_(
                ModelHasPermission.model_type == model_type,
                ModelHasPermission.model_id == self.id,
                ModelHasPermission.permission_id == permission_obj.id
            )
        ).first()

        if model_permission:
            return True

        # Проверяем через роли
        user_roles = self.get_roles(guard_name, db)
        for role in user_roles:
            if role.has_permission(permission_name, guard_name):
                return True

        return False

    def has_any_permission(self, permissions: List[Union[str, Permission]], guard_name: str = 'web', db: Optional[Session] = None) -> bool:
        """Проверяет, имеет ли пользователь хотя бы одно из указанных разрешений"""
        return any(self.has_permission(perm, guard_name, db) for perm in permissions)

    def has_all_permissions(self, permissions: List[Union[str, Permission]], guard_name: str = 'web', db: Optional[Session] = None) -> bool:
        """Проверяет, имеет ли пользователь все указанные разрешения"""
        return all(self.has_permission(perm, guard_name, db) for perm in permissions)

    def assign_role(self, role: Union[str, Role], guard_name: str = 'web', db: Optional[Session] = None) -> 'HasRoles':
        """Назначает роль пользователю"""
        if db is None:
            db = self._get_db_session()
        if not db:
            raise ValueError("Database session is required. Pass 'db' parameter or ensure object is attached to a session.")

        if isinstance(role, Role):
            role_obj = role
        else:
            role_obj = db.query(Role).filter(
                and_(Role.name == role, Role.guard_name == guard_name)
            ).first()
            if not role_obj:
                raise ValueError(f"Role '{role}' with guard '{guard_name}' not found")

        model_type = self.__class__.__name__

        # Проверяем, не назначена ли уже роль
        existing = db.query(ModelHasRole).filter(
            and_(
                ModelHasRole.model_type == model_type,
                ModelHasRole.model_id == self.id,
                ModelHasRole.role_id == role_obj.id
            )
        ).first()

        if not existing:
            model_role = ModelHasRole(
                model_type=model_type,
                model_id=self.id,
                role_id=role_obj.id
            )
            db.add(model_role)
            db.commit()
            db.refresh(model_role)

        return self

    def assign_roles(self, roles: List[Union[str, Role]], guard_name: str = 'web', db: Optional[Session] = None) -> 'HasRoles':
        """Назначает несколько ролей пользователю"""
        for role in roles:
            self.assign_role(role, guard_name, db)
        return self

    def remove_role(self, role: Union[str, Role], guard_name: str = 'web', db: Optional[Session] = None) -> 'HasRoles':
        """Удаляет роль у пользователя"""
        if db is None:
            db = self._get_db_session()
        if not db:
            raise ValueError("Database session is required. Pass 'db' parameter or ensure object is attached to a session.")

        if isinstance(role, Role):
            role_obj = role
        else:
            role_obj = db.query(Role).filter(
                and_(Role.name == role, Role.guard_name == guard_name)
            ).first()
            if not role_obj:
                return self

        model_type = self.__class__.__name__

        model_role = db.query(ModelHasRole).filter(
            and_(
                ModelHasRole.model_type == model_type,
                ModelHasRole.model_id == self.id,
                ModelHasRole.role_id == role_obj.id
            )
        ).first()

        if model_role:
            db.delete(model_role)
            db.commit()

        return self

    def sync_roles(self, roles: List[Union[str, Role]], guard_name: str = 'web', db: Optional[Session] = None) -> 'HasRoles':
        """Синхронизирует роли пользователя (удаляет все и назначает указанные)"""
        current_roles = self.get_roles(guard_name, db)
        for role in current_roles:
            self.remove_role(role, guard_name, db)
        self.assign_roles(roles, guard_name, db)
        return self

    def give_permission(self, permission: Union[str, Permission], guard_name: str = 'web', db: Optional[Session] = None) -> 'HasRoles':
        """Назначает прямое разрешение пользователю"""
        if db is None:
            db = self._get_db_session()
        if not db:
            raise ValueError("Database session is required. Pass 'db' parameter or ensure object is attached to a session.")

        if isinstance(permission, Permission):
            permission_obj = permission
        else:
            permission_obj = db.query(Permission).filter(
                and_(Permission.name == permission, Permission.guard_name == guard_name)
            ).first()
            if not permission_obj:
                raise ValueError(f"Permission '{permission}' with guard '{guard_name}' not found")

        model_type = self.__class__.__name__

        # Проверяем, не назначено ли уже разрешение
        existing = db.query(ModelHasPermission).filter(
            and_(
                ModelHasPermission.model_type == model_type,
                ModelHasPermission.model_id == self.id,
                ModelHasPermission.permission_id == permission_obj.id
            )
        ).first()

        if not existing:
            model_permission = ModelHasPermission(
                model_type=model_type,
                model_id=self.id,
                permission_id=permission_obj.id
            )
            db.add(model_permission)
            db.commit()
            db.refresh(model_permission)

        return self

    def give_permissions(self, permissions: List[Union[str, Permission]], guard_name: str = 'web', db: Optional[Session] = None) -> 'HasRoles':
        """Назначает несколько прямых разрешений пользователю"""
        for permission in permissions:
            self.give_permission(permission, guard_name, db)
        return self

    def revoke_permission(self, permission: Union[str, Permission], guard_name: str = 'web', db: Optional[Session] = None) -> 'HasRoles':
        """Удаляет прямое разрешение у пользователя"""
        if db is None:
            db = self._get_db_session()
        if not db:
            raise ValueError("Database session is required. Pass 'db' parameter or ensure object is attached to a session.")

        if isinstance(permission, Permission):
            permission_obj = permission
        else:
            permission_obj = db.query(Permission).filter(
                and_(Permission.name == permission, Permission.guard_name == guard_name)
            ).first()
            if not permission_obj:
                return self

        model_type = self.__class__.__name__

        model_permission = db.query(ModelHasPermission).filter(
            and_(
                ModelHasPermission.model_type == model_type,
                ModelHasPermission.model_id == self.id,
                ModelHasPermission.permission_id == permission_obj.id
            )
        ).first()

        if model_permission:
            db.delete(model_permission)
            db.commit()

        return self

    def sync_permissions(self, permissions: List[Union[str, Permission]], guard_name: str = 'web', db: Optional[Session] = None) -> 'HasRoles':
        """Синхронизирует прямые разрешения пользователя"""
        current_permissions = self.get_direct_permissions(guard_name, db)
        for permission in current_permissions:
            self.revoke_permission(permission, guard_name, db)
        self.give_permissions(permissions, guard_name, db)
        return self

    def get_roles(self, guard_name: str = 'web', db: Optional[Session] = None) -> List[Role]:
        """Получает все роли пользователя"""
        if db is None:
            db = self._get_db_session()
        if not db:
            raise ValueError("Database session is required. Pass 'db' parameter or ensure object is attached to a session.")

        model_type = self.__class__.__name__

        model_roles = db.query(ModelHasRole).filter(
            and_(
                ModelHasRole.model_type == model_type,
                ModelHasRole.model_id == self.id
            )
        ).all()

        role_ids = [mr.role_id for mr in model_roles]
        roles = db.query(Role).filter(
            and_(Role.id.in_(role_ids), Role.guard_name == guard_name)
        ).all()

        return roles

    def get_direct_permissions(self, guard_name: str = 'web', db: Optional[Session] = None) -> List[Permission]:
        """Получает все прямые разрешения пользователя (не через роли)"""
        if db is None:
            db = self._get_db_session()
        if not db:
            raise ValueError("Database session is required. Pass 'db' parameter or ensure object is attached to a session.")

        model_type = self.__class__.__name__

        model_permissions = db.query(ModelHasPermission).filter(
            and_(
                ModelHasPermission.model_type == model_type,
                ModelHasPermission.model_id == self.id
            )
        ).all()

        permission_ids = [mp.permission_id for mp in model_permissions]
        permissions = db.query(Permission).filter(
            and_(Permission.id.in_(permission_ids), Permission.guard_name == guard_name)
        ).all()

        return permissions

    def get_all_permissions(self, guard_name: str = 'web', db: Optional[Session] = None) -> List[Permission]:
        """Получает все разрешения пользователя (прямые + через роли)"""
        if db is None:
            db = self._get_db_session()
        if not db:
            raise ValueError("Database session is required. Pass 'db' parameter or ensure object is attached to a session.")

        # Получаем прямые разрешения
        direct_permissions = self.get_direct_permissions(guard_name, db)
        permission_ids = {p.id for p in direct_permissions}

        # Получаем разрешения через роли
        roles = self.get_roles(guard_name, db)
        for role in roles:
            for permission in role.permissions:
                if permission.guard_name == guard_name:
                    permission_ids.add(permission.id)

        # Возвращаем уникальные разрешения
        permissions = db.query(Permission).filter(
            and_(Permission.id.in_(permission_ids), Permission.guard_name == guard_name)
        ).all()

        return permissions

    def _get_db_session(self):
        """Получает сессию БД. Нужно будет переопределить в модели User"""
        # Это будет переопределено в модели User через объект сессии
        if hasattr(self, '_sa_instance_state'):
            return self._sa_instance_state.session
        return None


# Добавляем методы для Role модели
def role_has_permission(self, permission: Union[str, Permission], guard_name: str = 'web') -> bool:
    """Проверяет, имеет ли роль указанное разрешение"""
    if isinstance(permission, Permission):
        permission_name = permission.name
        guard_name = permission.guard_name
    else:
        permission_name = permission

    for perm in self.permissions:
        if perm.name == permission_name and perm.guard_name == guard_name:
            return True
    return False


def role_give_permission(self, permission: Union[str, Permission], guard_name: str = 'web') -> 'Role':
    """Назначает разрешение роли"""
    from sqlalchemy.orm import Session
    db = self._get_db_session()
    if not db:
        return self

    if isinstance(permission, Permission):
        permission_obj = permission
    else:
        permission_obj = db.query(Permission).filter(
            and_(Permission.name == permission, Permission.guard_name == guard_name)
        ).first()
        if not permission_obj:
            raise ValueError(f"Permission '{permission}' with guard '{guard_name}' not found")

    if permission_obj not in self.permissions:
        self.permissions.append(permission_obj)
        db.commit()
        db.refresh(self)

    return self


def role_revoke_permission(self, permission: Union[str, Permission], guard_name: str = 'web') -> 'Role':
    """Удаляет разрешение у роли"""
    from sqlalchemy.orm import Session
    db = self._get_db_session()
    if not db:
        return self

    if isinstance(permission, Permission):
        permission_obj = permission
    else:
        permission_obj = db.query(Permission).filter(
            and_(Permission.name == permission, Permission.guard_name == guard_name)
        ).first()
        if not permission_obj:
            return self

    if permission_obj in self.permissions:
        self.permissions.remove(permission_obj)
        db.commit()
        db.refresh(self)

    return self


def role_get_db_session(self):
    """Получает сессию БД для Role"""
    if hasattr(self, '_sa_instance_state'):
        return self._sa_instance_state.session
    return None


# Добавляем методы к классу Role
Role.has_permission = role_has_permission
Role.give_permission = role_give_permission
Role.revoke_permission = role_revoke_permission
Role._get_db_session = role_get_db_session

