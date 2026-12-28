from sqlalchemy import String, Boolean, ForeignKey, DateTime, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from datetime import datetime, timezone

from gather_api.database import Base

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False
    )
    hashed_password: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    role: Mapped[str] = mapped_column(
        String(30), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    ministries: Mapped[list["Ministry"]] = relationship(back_populates="leader",foreign_keys="Ministry.leader_user_id")
    created_polls: Mapped[list["Poll"]] = relationship(back_populates="creator",foreign_keys="Poll.created_by")


class Person(Base):
    __tablename__ = "people"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )
    phone_e164: Mapped[str] = mapped_column(
        String(20), unique=True, nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(20), default="active", nullable=False
    )
    memberships: Mapped[list["MinistryMember"]] = relationship(back_populates="person")
    poll_recipients: Mapped[list["PollRecipient"]] = relationship(back_populates="person")
    responses: Mapped[list["PollResponse"]] = relationship(back_populates="person")



class Ministry(Base):
    __tablename__ = "ministries"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False
    )
    description: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    leader_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )
    leader: Mapped["User"] = relationship(
        back_populates="ministries",
        foreign_keys=[leader_user_id]
    )

    memberships: Mapped[list["MinistryMember"]] = relationship(
        back_populates="ministry"
    )

    polls: Mapped[list["Poll"]] = relationship(
        back_populates="ministry"
)


class MinistryMember(Base):
    __tablename__ = "ministry_members"

    ministry_id: Mapped[int] = mapped_column(
        ForeignKey("ministries.id"), primary_key=True
    )
    person_id: Mapped[int] = mapped_column(
        ForeignKey("people.id"), primary_key=True
    )
    ministry_role: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
    ministry: Mapped["Ministry"] = relationship(
        back_populates="memberships"
    )

    person: Mapped["Person"] = relationship(
        back_populates="memberships"
    )


class Poll(Base):
    __tablename__ = "polls"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    ministry_id: Mapped[int] = mapped_column(
        ForeignKey("ministries.id"), nullable=False
    )
    question: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(20), default="open", nullable=False
    )
    created_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
    ministry: Mapped["Ministry"] = relationship(
        back_populates="polls"
    )

    creator: Mapped["User"] = relationship(
        back_populates="created_polls",
        foreign_keys=[created_by]
    )

    options: Mapped[list["PollOption"]] = relationship(
        back_populates="poll"
    )

    recipients: Mapped[list["PollRecipient"]] = relationship(
        back_populates="poll"
    )

    responses: Mapped[list["PollResponse"]] = relationship(
        back_populates="poll"
    )



class PollOption(Base):
    __tablename__ = "poll_options"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    poll_id: Mapped[int] = mapped_column(
        ForeignKey("polls.id"), nullable=False
    )
    label: Mapped[str] = mapped_column(
        String(100), nullable=False
    )
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    poll: Mapped["Poll"] = relationship(
        back_populates="options"
    )

    responses: Mapped[list["PollResponse"]] = relationship(
        back_populates="option"
    )


class PollRecipient(Base):
    __tablename__ = "poll_recipients"

    poll_id: Mapped[int] = mapped_column(
        ForeignKey("polls.id"), primary_key=True
    )
    person_id: Mapped[int] = mapped_column(
        ForeignKey("people.id"), primary_key=True
    )
    poll: Mapped["Poll"] = relationship(
        back_populates="recipients"
    )

    person: Mapped["Person"] = relationship(
        back_populates="poll_recipients"
    )

class PollResponse(Base):
    __tablename__ = "poll_responses"

    poll_id: Mapped[int] = mapped_column(
        ForeignKey("polls.id"), primary_key=True
    )
    person_id: Mapped[int] = mapped_column(
        ForeignKey("people.id"), primary_key=True
    )
    option_id: Mapped[int] = mapped_column(
        ForeignKey("poll_options.id"), nullable=False
    )
    responded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
    poll: Mapped["Poll"] = relationship(
        back_populates="responses"
    )

    person: Mapped["Person"] = relationship(
        back_populates="responses"
    )

    option: Mapped["PollOption"] = relationship(
        back_populates="responses"
    )