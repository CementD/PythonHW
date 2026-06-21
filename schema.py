from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, model_validator
from models import UserRole, BookingStatus

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    role: UserRole = UserRole.USER

class UserOut(BaseModel):
    id: int
    email: EmailStr
    role: UserRole
    is_active: bool

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class ResourceBase(BaseModel):
    name: str
    description: Optional[str] = None
    resource_type: str

class ResourceCreate(ResourceBase):
    pass

class ResourceOut(ResourceBase):
    id: int
    is_deleted: bool

    class Config:
        from_attributes = True

class BookingCreate(BaseModel):
    resource_id: int
    start_time: datetime
    end_time: datetime

    @model_validator(mode="after")
    def validate_times(self):
        if self.start_time >= self.end_time:
            raise ValueError("Время начала должно быть раньше времени окончания.")
        return self

class BookingOut(BaseModel):
    id: int
    user_id: int
    resource_id: int
    start_time: datetime
    end_time: datetime
    status: BookingStatus
    created_at: datetime

    class Config:
        from_attributes = True