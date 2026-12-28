
from typing import Literal

from pydantic import BaseModel, Field

from datetime import datetime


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

class MinistryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str | None = None
    leader_user_id: int


class MinistryUpdate(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=100,
    )
    description: str | None = None
    leader_user_id: int | None = None


class MinistryResponse(BaseModel):
    id: int
    name: str
    description: str | None
    leader_user_id: int

    model_config = {"from_attributes": True}


class MinistryMemberCreate(BaseModel):
    person_id: int
    ministry_role: str = Field(min_length=2, max_length=50)


class MinistryMemberUpdate(BaseModel):
    ministry_role: str | None = Field(
        default=None,
        min_length=2,
        max_length=50,
    )
    is_active: bool | None = None


class MinistryMemberResponse(BaseModel):
    ministry_id: int
    person_id: int
    ministry_role: str
    is_active: bool
    joined_at: datetime

    model_config = {"from_attributes": True}

class PollCreate(BaseModel):
    question: str = Field(min_length=5, max_length=500)
    options: list[str] = Field(min_length=2, max_length=5)


class PollOptionResponse(BaseModel):
    id: int
    label: str
    sort_order: int

    model_config = {"from_attributes": True}


class PollResponse(BaseModel):
    id: int
    ministry_id: int
    question: str
    status: str
    created_by: int
    created_at: datetime

    model_config = {"from_attributes": True}


class PollDetailResponse(PollResponse):
    options: list[PollOptionResponse]


class PollAnswerCreate(BaseModel):
    person_id: int
    option_id: int


class PollOptionResult(BaseModel):
    option_id: int
    label: str
    votes: int
    people: list[str]


class PollResultsResponse(BaseModel):
    poll_id: int
    question: str
    status: str
    total_recipients: int
    responded: int
    awaiting: int
    options: list[PollOptionResult]
    awaiting_people: list[str]
