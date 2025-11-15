from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


# Permission schemas
class PermissionBase(BaseModel):
    name: str
    guard_name: str = 'web'


class PermissionCreate(PermissionBase):
    pass


class PermissionUpdate(BaseModel):
    name: Optional[str] = None
    guard_name: Optional[str] = None


class Permission(PermissionBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# Role schemas
class RoleBase(BaseModel):
    name: str
    guard_name: str = 'web'


class RoleCreate(RoleBase):
    pass


class RoleUpdate(BaseModel):
    name: Optional[str] = None
    guard_name: Optional[str] = None


class Role(RoleBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    permissions: List[Permission] = []

    class Config:
        from_attributes = True


# User role/permission assignment schemas
class AssignRoleRequest(BaseModel):
    role_name: str
    guard_name: str = 'web'


class AssignPermissionRequest(BaseModel):
    permission_name: str
    guard_name: str = 'web'


class SyncRolesRequest(BaseModel):
    role_names: List[str]
    guard_name: str = 'web'


class SyncPermissionsRequest(BaseModel):
    permission_names: List[str]
    guard_name: str = 'web'


# Response schemas
class UserRolesResponse(BaseModel):
    user_id: int
    roles: List[Role]

    class Config:
        from_attributes = True


class UserPermissionsResponse(BaseModel):
    user_id: int
    permissions: List[Permission]
    direct_permissions: List[Permission]
    role_permissions: List[Permission]

    class Config:
        from_attributes = True

