
from typing import Literal

from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    email: str
    password: str = Field(min_length=8)
    role: Literal["admin", "ministry_leader"]


class UserResponse(BaseModel):
    id: int
    email: str
    role: str
    is_active: bool

    model_config = {"from_attributes": True}


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class PersonCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    phone: str


class PersonResponse(BaseModel):
    id: int
    name: str
    phone_e164: str
    status: str

    model_config = {"from_attributes": True}

class PersonUpdate(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=100,
    )
    phone: str | None = None
    status: Literal["active", "inactive"] | None = None
    