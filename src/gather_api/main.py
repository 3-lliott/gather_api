
from fastapi import FastAPI, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

import re

from gather_api.auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
)
from pydantic import BaseModel, Field
from gather_api.database import get_db
from gather_api.models import User, Person,Ministry,MinistryMember
from gather_api.schemas import (
    UserCreate,
    UserResponse,
    LoginRequest,
    TokenResponse,
    PersonCreate,
    PersonResponse,
    PersonUpdate,
    MinistryCreate,
    MinistryUpdate,
    MinistryResponse,
    MinistryMemberCreate,
    MinistryMemberUpdate,
    MinistryMemberResponse,
)


class InvalidPhoneNumber(Exception):
    """Raised when a phone number is invalid."""


def normalize_phone(phone: str) -> str:
    phone = re.sub(r"\s+", "", phone.strip())

    if re.fullmatch(r"0\d{10}", phone):
        return "+234" + phone[1:]

    if re.fullmatch(r"234\d{10}", phone):
        return "+" + phone

    if re.fullmatch(r"\+234\d{10}", phone):
        return phone

    raise InvalidPhoneNumber("Invalid Nigerian phone number")

def check_ministry_access(
    ministry: Ministry,
    current_user: User,
):
    if current_user.role == "admin":
        return

    if (
        current_user.role == "ministry_leader"
        and ministry.leader_user_id == current_user.id
    ):
        return

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not have permission to access this ministry",
    )

app = FastAPI()


@app.get("/health")
def health_check():
    return {"status": "healthy"}


# AUTHENTICATION


@app.post("/auth/login", response_model=TokenResponse)
def login(
    credentials: LoginRequest,
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(
        User.email == credentials.email
    ).first()

    if (
        user is None
        or not user.is_active
        or not verify_password(
            credentials.password,
            user.hashed_password
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        data={"sub": str(user.id)}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


@app.get("/auth/me", response_model=UserResponse)
def get_me(
    current_user: User = Depends(get_current_user),
):
    return current_user


# USER MANAGEMENT


@app.post(
    "/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can create users",
        )

    existing_user = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    new_user = User(
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        role=user_data.role,
        is_active=True,
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user

@app.post(
    "/people",
    response_model=PersonResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_person(
    person_data: PersonCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can create people",
        )

    try:
        phone = normalize_phone(person_data.phone)
    except InvalidPhoneNumber:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid Nigerian phone number",
        )

    existing_person = db.query(Person).filter(
        Person.phone_e164 == phone
    ).first()

    if existing_person:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Phone number already registered",
        )

    new_person = Person(
        name=person_data.name,
        phone_e164=phone,
        status="active",
    )

    db.add(new_person)
    db.commit()
    db.refresh(new_person)

    return new_person


@app.get("/people", response_model=list[PersonResponse])
def get_people(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    person_status: str | None = Query(
        default=None,
        pattern="^(active|inactive)$"
    ),
    name: str | None = None,
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can view people",
        )

    query = db.query(Person)

    if person_status:
        query = query.filter(Person.status == person_status)

    if name:
        query = query.filter(Person.name.ilike(f"%{name.strip()}%"))

    people = query.order_by(Person.id).offset(offset).limit(limit).all()

    return people


@app.get("/people/{person_id}", response_model=PersonResponse)
def get_person(
    person_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can view people",
        )

    person = db.query(Person).filter(
        Person.id == person_id
    ).first()

    if person is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Person not found",
        )

    return person

@app.patch("/people/{person_id}", response_model=PersonResponse)
def update_person(
    person_id: int,
    person_data: PersonUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can update people",
        )

    person = db.query(Person).filter(
        Person.id == person_id
    ).first()

    if person is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Person not found",
        )

    update_data = person_data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No update data provided",
        )

    if any(value is None for value in update_data.values()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Update fields cannot be null",
        )

    if "phone" in update_data:
        try:
            phone = normalize_phone(update_data["phone"])
        except InvalidPhoneNumber:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Invalid Nigerian phone number",
            )

        existing_person = db.query(Person).filter(
            Person.phone_e164 == phone,
            Person.id != person_id,
        ).first()

        if existing_person:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Phone number already registered",
            )

        person.phone_e164 = phone

    if "name" in update_data:
        person.name = update_data["name"]

    if "status" in update_data:
        person.status = update_data["status"]

    db.commit()
    db.refresh(person)

    return person

@app.post(
    "/ministries",
    response_model=MinistryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_ministry(
    ministry_data: MinistryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can create ministries",
        )

    leader = db.query(User).filter(
        User.id == ministry_data.leader_user_id
    ).first()

    if leader is None or leader.role != "ministry_leader":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A valid ministry leader is required",
        )

    existing_ministry = db.query(Ministry).filter(
        Ministry.name == ministry_data.name
    ).first()

    if existing_ministry:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ministry name already exists",
        )

    new_ministry = Ministry(
        name=ministry_data.name,
        description=ministry_data.description,
        leader_user_id=ministry_data.leader_user_id,
    )

    db.add(new_ministry)
    db.commit()
    db.refresh(new_ministry)

    return new_ministry