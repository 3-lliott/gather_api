
import re
from datetime import UTC, datetime

from http import HTTPStatus

from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from gather_api.auth import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from gather_api.database import get_db
from gather_api.models import (
    Ministry,
    MinistryMember,
    Person,
    Poll,
    PollOption,
    PollRecipient,
    User,
)
from gather_api.models import PollResponse as PollResponseModel
from gather_api.schemas import (
    LoginRequest,
    MinistryCreate,
    MinistryMemberCreate,
    MinistryMemberResponse,
    MinistryMemberUpdate,
    MinistryResponse,
    MinistryUpdate,
    PersonCreate,
    PersonResponse,
    PersonUpdate,
    PollAnswerCreate,
    PollCreate,
    PollDetailResponse,
    PollOptionResult,
    PollResponse,
    PollResultsResponse,
    TokenResponse,
    UserCreate,
    UserResponse,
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


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    error_code = HTTPStatus(exc.status_code).phrase.lower().replace(" ", "_")
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": error_code, "message": str(exc.detail)}},
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": {
                "code": "validation_error",
                "message": "Request validation failed",
            }
        },
    )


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

@app.get("/ministries", response_model=list[MinistryResponse])
def get_ministries(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Ministry)

    if current_user.role == "ministry_leader":
        query = query.filter(
            Ministry.leader_user_id == current_user.id
        )
    elif current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions",
        )

    return query.order_by(Ministry.id).all()

@app.get(
    "/ministries/{ministry_id}",
    response_model=MinistryResponse,
)
def get_ministry(
    ministry_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ministry = db.query(Ministry).filter(
        Ministry.id == ministry_id
    ).first()

    if ministry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ministry not found",
        )

    check_ministry_access(ministry, current_user)

    return ministry

@app.patch(
    "/ministries/{ministry_id}",
    response_model=MinistryResponse,
)
def update_ministry(
    ministry_id: int,
    ministry_data: MinistryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ministry = db.query(Ministry).filter(
        Ministry.id == ministry_id
    ).first()

    if ministry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ministry not found",
        )

    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can update ministries",
        )

    update_data = ministry_data.model_dump(exclude_unset=True)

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

    if "leader_user_id" in update_data:
        if current_user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only administrators can change ministry leaders",
            )

        leader = db.query(User).filter(
            User.id == update_data["leader_user_id"]
        ).first()

        if leader is None or leader.role != "ministry_leader":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A valid ministry leader is required",
            )

    if "name" in update_data:
        existing_ministry = db.query(Ministry).filter(
            Ministry.name == update_data["name"],
            Ministry.id != ministry_id,
        ).first()

        if existing_ministry:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ministry name already exists",
            )

    for field, value in update_data.items():
        setattr(ministry, field, value)

    db.commit()
    db.refresh(ministry)

    return ministry

@app.post(
    "/ministries/{ministry_id}/members",
    response_model=MinistryMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_ministry_member(
    ministry_id: int,
    member_data: MinistryMemberCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ministry = db.query(Ministry).filter(
        Ministry.id == ministry_id
    ).first()

    if ministry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ministry not found",
        )

    check_ministry_access(ministry, current_user)

    person = db.query(Person).filter(
        Person.id == member_data.person_id
    ).first()

    if person is None or person.status != "active":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active person not found",
        )

    existing_member = db.query(MinistryMember).filter(
        MinistryMember.ministry_id == ministry_id,
        MinistryMember.person_id == member_data.person_id,
    ).first()

    if existing_member:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Person is already a member of this ministry",
        )

    new_member = MinistryMember(
        ministry_id=ministry_id,
        person_id=member_data.person_id,
        ministry_role=member_data.ministry_role,
        is_active=True,
    )

    db.add(new_member)
    db.commit()
    db.refresh(new_member)

    return new_member

@app.get(
    "/ministries/{ministry_id}/members",
    response_model=list[MinistryMemberResponse],
)
def get_ministry_members(
    ministry_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ministry = db.query(Ministry).filter(
        Ministry.id == ministry_id
    ).first()

    if ministry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ministry not found",
        )

    check_ministry_access(ministry, current_user)

    return db.query(MinistryMember).filter(
        MinistryMember.ministry_id == ministry_id
    ).all()

@app.patch(
    "/ministries/{ministry_id}/members/{person_id}",
    response_model=MinistryMemberResponse,
)
def update_ministry_member(
    ministry_id: int,
    person_id: int,
    member_data: MinistryMemberUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ministry = db.query(Ministry).filter(
        Ministry.id == ministry_id
    ).first()

    if ministry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ministry not found",
        )

    check_ministry_access(ministry, current_user)

    member = db.query(MinistryMember).filter(
        MinistryMember.ministry_id == ministry_id,
        MinistryMember.person_id == person_id,
    ).first()

    if member is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ministry member not found",
        )

    update_data = member_data.model_dump(exclude_unset=True)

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

    for field, value in update_data.items():
        setattr(member, field, value)

    db.commit()
    db.refresh(member)

    return member


@app.delete(
    "/ministries/{ministry_id}/members/{person_id}",
    response_model=MinistryMemberResponse,
)
def remove_ministry_member(
    ministry_id: int,
    person_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ministry = db.query(Ministry).filter(
        Ministry.id == ministry_id
    ).first()

    if ministry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ministry not found",
        )

    check_ministry_access(ministry, current_user)

    member = db.query(MinistryMember).filter(
        MinistryMember.ministry_id == ministry_id,
        MinistryMember.person_id == person_id,
    ).first()

    if member is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ministry member not found",
        )

    if not member.is_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ministry membership is already inactive",
        )

    member.is_active = False
    db.commit()
    db.refresh(member)
    return member


# ==========================================
# POLL MANAGEMENT
# ==========================================


@app.post(
    "/ministries/{ministry_id}/polls",
    response_model=PollDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_poll(
    ministry_id: int,
    poll_data: PollCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ministry = db.query(Ministry).filter(
        Ministry.id == ministry_id
    ).first()

    if ministry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ministry not found",
        )

    check_ministry_access(ministry, current_user)

    # Prevent duplicate option labels.
    normalized_options = [
        option.strip() for option in poll_data.options
    ]

    if any(not option for option in normalized_options):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Poll options cannot be empty",
        )

    if len({option.lower() for option in normalized_options}) != len(normalized_options):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Poll options must be unique",
        )

    # Create the poll.
    new_poll = Poll(
        ministry_id=ministry_id,
        question=poll_data.question,
        status="open",
        created_by=current_user.id,
    )

    db.add(new_poll)
    db.flush()

    # Create the poll options.
    new_options = []

    for index, label in enumerate(normalized_options):
        option = PollOption(
            poll_id=new_poll.id,
            label=label,
            sort_order=index + 1,
        )
        new_options.append(option)

    db.add_all(new_options)

    # Get all active members of this ministry.
    active_members = db.query(MinistryMember).join(
        Person,
        MinistryMember.person_id == Person.id,
    ).filter(
        MinistryMember.ministry_id == ministry_id,
        MinistryMember.is_active == True,
        Person.status == "active",
    ).all()

    # Save a snapshot of the poll recipients.
    recipients = [
        PollRecipient(
            poll_id=new_poll.id,
            person_id=member.person_id,
        )
        for member in active_members
    ]

    db.add_all(recipients)

    db.commit()
    db.refresh(new_poll)

    return {
        "id": new_poll.id,
        "ministry_id": new_poll.ministry_id,
        "question": new_poll.question,
        "status": new_poll.status,
        "created_by": new_poll.created_by,
        "created_at": new_poll.created_at,
        "options": new_options,
    }


@app.get(
    "/ministries/{ministry_id}/polls",
    response_model=list[PollResponse],
)
def get_ministry_polls(
    ministry_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ministry = db.query(Ministry).filter(
        Ministry.id == ministry_id
    ).first()

    if ministry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ministry not found",
        )

    check_ministry_access(ministry, current_user)

    return db.query(Poll).filter(
        Poll.ministry_id == ministry_id
    ).order_by(Poll.id.desc()).all()


@app.get(
    "/polls/{poll_id}",
    response_model=PollDetailResponse,
)
def get_poll(
    poll_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    poll = db.query(Poll).filter(
        Poll.id == poll_id
    ).first()

    if poll is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Poll not found",
        )

    ministry = db.query(Ministry).filter(
        Ministry.id == poll.ministry_id
    ).first()

    check_ministry_access(ministry, current_user)

    options = db.query(PollOption).filter(
        PollOption.poll_id == poll_id
    ).order_by(PollOption.sort_order).all()

    return {
        "id": poll.id,
        "ministry_id": poll.ministry_id,
        "question": poll.question,
        "status": poll.status,
        "created_by": poll.created_by,
        "created_at": poll.created_at,
        "options": options,
    }


@app.post("/polls/{poll_id}/close", response_model=PollResponse)
def close_poll(
    poll_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    poll = db.query(Poll).filter(
        Poll.id == poll_id
    ).first()

    if poll is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Poll not found",
        )

    ministry = db.query(Ministry).filter(
        Ministry.id == poll.ministry_id
    ).first()

    check_ministry_access(ministry, current_user)

    if poll.status == "closed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Poll is already closed",
        )

    poll.status = "closed"

    db.commit()
    db.refresh(poll)

    return poll


# =========================
# POLL RESPONSES & RESULTS
# =========================

@app.post("/polls/{poll_id}/responses", status_code=status.HTTP_201_CREATED)
def submit_poll_response(
    poll_id: int,
    response: PollAnswerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    poll = db.query(Poll).filter(Poll.id == poll_id).first()

    if poll is None:
        raise HTTPException(
            status_code=404,
            detail="Poll not found",
        )

    ministry = db.query(Ministry).filter(
        Ministry.id == poll.ministry_id
    ).first()

    check_ministry_access(ministry, current_user)

    if poll.status == "closed":
        raise HTTPException(
            status_code=409,
            detail="This poll is closed",
        )

    recipient = db.query(PollRecipient).filter(
        PollRecipient.poll_id == poll_id,
        PollRecipient.person_id == response.person_id,
    ).first()

    if recipient is None:
        raise HTTPException(
            status_code=422,
            detail="This person is not a recipient of this poll",
        )

    option = db.query(PollOption).filter(
        PollOption.id == response.option_id,
        PollOption.poll_id == poll_id,
    ).first()

    if option is None:
        raise HTTPException(
            status_code=422,
            detail="This option does not belong to this poll",
        )

    existing_response = db.query(PollResponseModel).filter(
        PollResponseModel.poll_id == poll_id,
        PollResponseModel.person_id == response.person_id,
    ).first()

    if existing_response:
        existing_response.option_id = response.option_id
        existing_response.responded_at = datetime.now(UTC)
        message = "Response updated successfully"
    else:
        new_response = PollResponseModel(
            poll_id=poll_id,
            person_id=response.person_id,
            option_id=response.option_id,
        )
        db.add(new_response)
        message = "Response recorded successfully"

    db.commit()

    return {"message": message}


@app.get(
    "/polls/{poll_id}/results",
    response_model=PollResultsResponse,
)
def get_poll_results(
    poll_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    poll = db.query(Poll).filter(Poll.id == poll_id).first()

    if poll is None:
        raise HTTPException(
            status_code=404,
            detail="Poll not found",
        )

    ministry = db.query(Ministry).filter(
        Ministry.id == poll.ministry_id
    ).first()

    check_ministry_access(ministry, current_user)

    recipients = db.query(PollRecipient).filter(
        PollRecipient.poll_id == poll_id
    ).all()

    responses = db.query(PollResponseModel).filter(
        PollResponseModel.poll_id == poll_id
    ).all()

    options = db.query(PollOption).filter(
        PollOption.poll_id == poll_id
    ).order_by(PollOption.sort_order).all()

    response_by_person = {
        item.person_id: item for item in responses
    }

    option_results = []

    for option in options:
        people_who_voted = []

        for recipient in recipients:
            person_response = response_by_person.get(
                recipient.person_id
            )

            if (
                person_response
                and person_response.option_id == option.id
            ):
                person = db.query(Person).filter(
                    Person.id == recipient.person_id
                ).first()

                if person:
                    people_who_voted.append(person.name)

        option_results.append(
            PollOptionResult(
                option_id=option.id,
                label=option.label,
                votes=len(people_who_voted),
                people=people_who_voted,
            )
        )

    awaiting_people = []

    for recipient in recipients:
        if recipient.person_id not in response_by_person:
            person = db.query(Person).filter(
                Person.id == recipient.person_id
            ).first()

            if person:
                awaiting_people.append(person.name)

    return PollResultsResponse(
        poll_id=poll.id,
        question=poll.question,
        status=poll.status,
        total_recipients=len(recipients),
        responded=len(responses),
        awaiting=len(recipients) - len(responses),
        options=option_results,
        awaiting_people=awaiting_people,
    )
