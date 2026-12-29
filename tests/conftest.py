
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from gather_api.auth import create_access_token, hash_password
from gather_api.database import Base, get_db
from gather_api.main import app
from gather_api.models import (
    Ministry,
    MinistryMember,
    Person,
    Poll,
    PollOption,
    PollRecipient,
    User,
)


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def admin_user(db_session):
    user = User(
        email="admin@test.com",
        hashed_password=hash_password("AdminPassword123"),
        role="admin",
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def leader_user(db_session):
    user = User(
        email="leader@test.com",
        hashed_password=hash_password("LeaderPassword123"),
        role="ministry_leader",
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def other_leader_user(db_session):
    user = User(
        email="otherleader@test.com",
        hashed_password=hash_password("LeaderPassword123"),
        role="ministry_leader",
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def admin_token(admin_user):
    return create_access_token({"sub": str(admin_user.id)})


@pytest.fixture
def leader_token(leader_user):
    return create_access_token({"sub": str(leader_user.id)})


@pytest.fixture
def other_leader_token(other_leader_user):
    return create_access_token({"sub": str(other_leader_user.id)})


@pytest.fixture
def person(db_session):
    person = Person(
        name="John Ade",
        phone_e164="+2348012345678",
        status="active",
    )
    db_session.add(person)
    db_session.commit()
    db_session.refresh(person)
    return person


@pytest.fixture
def ministry(db_session, leader_user):
    ministry = Ministry(
        name="Choir",
        description="Church choir ministry",
        leader_user_id=leader_user.id,
    )
    db_session.add(ministry)
    db_session.commit()
    db_session.refresh(ministry)
    return ministry


@pytest.fixture
def other_ministry(db_session, other_leader_user):
    ministry = Ministry(
        name="Ushers",
        description="Church ushering ministry",
        leader_user_id=other_leader_user.id,
    )
    db_session.add(ministry)
    db_session.commit()
    db_session.refresh(ministry)
    return ministry


@pytest.fixture
def membership(db_session, ministry, person):
    membership = MinistryMember(
        ministry_id=ministry.id,
        person_id=person.id,
        ministry_role="Tenor",
        is_active=True,
    )
    db_session.add(membership)
    db_session.commit()
    db_session.refresh(membership)
    return membership


@pytest.fixture
def poll(db_session, ministry, leader_user, membership):
    poll = Poll(
        ministry_id=ministry.id,
        question="Which day should we meet?",
        status="open",
        created_by=leader_user.id,
    )
    db_session.add(poll)
    db_session.flush()

    option_one = PollOption(
        poll_id=poll.id,
        label="Saturday",
        sort_order=1,
    )

    option_two = PollOption(
        poll_id=poll.id,
        label="Sunday",
        sort_order=2,
    )

    recipient = PollRecipient(
        poll_id=poll.id,
        person_id=membership.person_id,
    )

    db_session.add_all([option_one, option_two, recipient])
    db_session.commit()
    db_session.refresh(poll)

    return poll
