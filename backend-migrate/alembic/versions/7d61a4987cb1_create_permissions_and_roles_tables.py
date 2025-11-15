"""create_permissions_and_roles_tables

Revision ID: 7d61a4987cb1
Revises: 763e571c467c
Create Date: 2025-11-15 17:10:59.445128

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7d61a4987cb1'
down_revision: Union[str, Sequence[str], None] = '763e571c467c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Создаем таблицу permissions
    op.create_table(
        'permissions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('guard_name', sa.String(length=255), nullable=False, server_default='web'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_permissions_id', 'permissions', ['id'], unique=False)
    op.create_index('ix_permissions_name', 'permissions', ['name'], unique=False)
    op.create_index('permissions_name_guard_name_index', 'permissions', ['name', 'guard_name'], unique=False)
    op.create_unique_constraint('permissions_name_guard_name_unique', 'permissions', ['name', 'guard_name'])

    # Создаем таблицу roles
    op.create_table(
        'roles',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('guard_name', sa.String(length=255), nullable=False, server_default='web'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_roles_id', 'roles', ['id'], unique=False)
    op.create_index('ix_roles_name', 'roles', ['name'], unique=False)
    op.create_index('roles_name_guard_name_index', 'roles', ['name', 'guard_name'], unique=False)
    op.create_unique_constraint('roles_name_guard_name_unique', 'roles', ['name', 'guard_name'])

    # Создаем таблицу role_has_permissions (связь многие-ко-многим)
    op.create_table(
        'role_has_permissions',
        sa.Column('permission_id', sa.Integer(), nullable=False),
        sa.Column('role_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['permission_id'], ['permissions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['role_id'], ['roles.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('permission_id', 'role_id', name='role_has_permissions_permission_id_role_id_primary')
    )

    # Создаем таблицу model_has_permissions (полиморфная связь)
    op.create_table(
        'model_has_permissions',
        sa.Column('permission_id', sa.Integer(), nullable=False),
        sa.Column('model_type', sa.String(length=255), nullable=False),
        sa.Column('model_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['permission_id'], ['permissions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('permission_id', 'model_type', 'model_id', name='model_has_permissions_permission_model_type_primary')
    )
    op.create_index('model_has_permissions_model_id_model_type_index', 'model_has_permissions', ['model_id', 'model_type'], unique=False)

    # Создаем таблицу model_has_roles (полиморфная связь)
    op.create_table(
        'model_has_roles',
        sa.Column('role_id', sa.Integer(), nullable=False),
        sa.Column('model_type', sa.String(length=255), nullable=False),
        sa.Column('model_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['role_id'], ['roles.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('role_id', 'model_type', 'model_id', name='model_has_roles_role_model_type_primary')
    )
    op.create_index('model_has_roles_model_id_model_type_index', 'model_has_roles', ['model_id', 'model_type'], unique=False)


def downgrade() -> None:
    op.drop_index('model_has_roles_model_id_model_type_index', table_name='model_has_roles')
    op.drop_table('model_has_roles')
    
    op.drop_index('model_has_permissions_model_id_model_type_index', table_name='model_has_permissions')
    op.drop_table('model_has_permissions')
    
    op.drop_table('role_has_permissions')
    
    op.drop_constraint('roles_name_guard_name_unique', 'roles', type_='unique')
    op.drop_index('roles_name_guard_name_index', table_name='roles')
    op.drop_index('ix_roles_name', table_name='roles')
    op.drop_index('ix_roles_id', table_name='roles')
    op.drop_table('roles')
    
    op.drop_constraint('permissions_name_guard_name_unique', 'permissions', type_='unique')
    op.drop_index('permissions_name_guard_name_index', table_name='permissions')
    op.drop_index('ix_permissions_name', table_name='permissions')
    op.drop_index('ix_permissions_id', table_name='permissions')
    op.drop_table('permissions')
