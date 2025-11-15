from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Table, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


# Таблица для связи многие-ко-многим между ролями и пермиссиями
role_has_permissions = Table(
    'role_has_permissions',
    Base.metadata,
    Column('permission_id', Integer, ForeignKey('permissions.id', ondelete='CASCADE'), primary_key=True),
    Column('role_id', Integer, ForeignKey('roles.id', ondelete='CASCADE'), primary_key=True),
)


class Permission(Base):
    """Модель пермиссии (разрешения)"""
    __tablename__ = "permissions"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    guard_name = Column(String(255), nullable=False, default='web')
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Связи
    roles = relationship("Role", secondary=role_has_permissions, back_populates="permissions")
    model_permissions = relationship("ModelHasPermission", back_populates="permission", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint('name', 'guard_name', name='permissions_name_guard_name_unique'),
        Index('permissions_name_guard_name_index', 'name', 'guard_name'),
    )

    def __repr__(self):
        return f"<Permission(name='{self.name}', guard_name='{self.guard_name}')>"


class Role(Base):
    """Модель роли"""
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    guard_name = Column(String(255), nullable=False, default='web')
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Связи
    permissions = relationship("Permission", secondary=role_has_permissions, back_populates="roles")
    model_roles = relationship("ModelHasRole", back_populates="role", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint('name', 'guard_name', name='roles_name_guard_name_unique'),
        Index('roles_name_guard_name_index', 'name', 'guard_name'),
    )

    def __repr__(self):
        return f"<Role(name='{self.name}', guard_name='{self.guard_name}')>"


class ModelHasPermission(Base):
    """Полиморфная связь между моделями и пермиссиями"""
    __tablename__ = "model_has_permissions"

    permission_id = Column(Integer, ForeignKey('permissions.id', ondelete='CASCADE'), primary_key=True)
    model_type = Column(String(255), nullable=False, primary_key=True)
    model_id = Column(Integer, nullable=False, primary_key=True)

    # Связи
    permission = relationship("Permission", back_populates="model_permissions")

    __table_args__ = (
        Index('model_has_permissions_model_id_model_type_index', 'model_id', 'model_type'),
    )

    def __repr__(self):
        return f"<ModelHasPermission(model_type='{self.model_type}', model_id={self.model_id}, permission_id={self.permission_id})>"


class ModelHasRole(Base):
    """Полиморфная связь между моделями и ролями"""
    __tablename__ = "model_has_roles"

    role_id = Column(Integer, ForeignKey('roles.id', ondelete='CASCADE'), primary_key=True)
    model_type = Column(String(255), nullable=False, primary_key=True)
    model_id = Column(Integer, nullable=False, primary_key=True)

    # Связи
    role = relationship("Role", back_populates="model_roles")

    __table_args__ = (
        Index('model_has_roles_model_id_model_type_index', 'model_id', 'model_type'),
    )

    def __repr__(self):
        return f"<ModelHasRole(model_type='{self.model_type}', model_id={self.model_id}, role_id={self.role_id})>"

