from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime


# =========================
# USER SCHEMAS
# =========================

class UserBase(BaseModel):
    name: str
    email: EmailStr
    role: str


class UserCreate(UserBase):
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(UserBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# =========================
# AUTH TOKEN
# =========================

class Token(BaseModel):
    access_token: str
    token_type: str
    role: str


# =========================
# PROPERTY SCHEMAS
# =========================

class PropertyBase(BaseModel):
    title: str
    location: str
    price: int
    property_type: str
    description: Optional[str] = None


class PropertyCreate(PropertyBase):
    pass


class PropertyUpdate(BaseModel):
    title: Optional[str]
    location: Optional[str]
    price: Optional[int]
    property_type: Optional[str]
    description: Optional[str]

    class Config:
        from_attributes = True


class PropertyOut(PropertyBase):
    id: int
    image: Optional[str]
    owner_id: int
    created_at: datetime

    class Config:
        from_attributes = True
