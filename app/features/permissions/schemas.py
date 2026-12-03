from __future__ import annotations
from pydantic import BaseModel, ConfigDict
from .models import PermissionType
from app.core.annotations import DateTimeStr

class PermissionItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    parent_id: int | None = None
    name: str
    type: PermissionType
    code: str
    description: str | None = None
    created_at: DateTimeStr
    updated_at: DateTimeStr
    
class PermissionItemTree(PermissionItem):
    children: list[PermissionItemTree] | None = []
    
class PermissionSearchParams(BaseModel):
    keyword: str | None = None
    type: PermissionType | None = None

class PermissionCreate(BaseModel):
    parent_id: int | None = None
    name: str
    type: PermissionType
    code: str
    description: str | None = None
    
class PermissionUpdate(BaseModel):
    parent_id: int | None = None
    name: str
    type: PermissionType
    code: str
    description: str | None = None