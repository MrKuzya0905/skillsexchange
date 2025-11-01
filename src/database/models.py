from typing import Optional, List
import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Boolean, Enum, Text, func
from sqlalchemy.orm import relationship, Mapped, mapped_column

from src.database.db import Base, engine, Session

class SkillLevel(enum.StrEnum):
    begin = "beginner"
    medium = "medium"
    intermediate = "intermediate"
    high = "high"

class ReviewLevel(enum.IntEnum):
    one = 1
    two = 2
    three = 3
    four = 4
    five = 5

class ExchangeStatus(enum.StrEnum):
    pending = "pending"
    accepted = "accepted"
    rejected = "rejected"
    completed = "completed"

class UserSkillAssoc(Base):
    __tablename__ = "user_skill_assoc"

    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    skill_id = Column(Integer, ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True)

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(50))
    full_name: Mapped[str] = mapped_column(String(50))
    bio: Mapped[str] = mapped_column(Text())
    skills: Mapped[List["Skill"]] = relationship(secondary=UserSkillAssoc.__table__, back_populates="users", lazy="selectin")
    send_reviews: Mapped[List["Review"]] = relationship(back_populates="sender", foreign_keys='Review.sender_id', lazy="selectin")
    received_reviews: Mapped[List["Review"]] = relationship(back_populates="receiver", foreign_keys='Review.receiver_id', lazy="selectin")
    send_exchanges: Mapped[List["Exchange"]] = relationship(back_populates="sender", foreign_keys='Exchange.sender_id', lazy="selectin")
    received_exchanges: Mapped[List["Exchange"]] = relationship(back_populates="receiver", foreign_keys='Exchange.receiver_id', lazy="selectin")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), onupdate=func.now())
    is_active: Mapped[bool] = mapped_column(Boolean(), default=True)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(250), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(primary_key=True, active_history=True)
    name: Mapped[str] = mapped_column(String(50), index=True)
    description: Mapped[Optional[str]] = mapped_column(Text(), nullable=True)
    level: Mapped[SkillLevel] = mapped_column(Enum(SkillLevel), default=SkillLevel.begin)
    exchanges: Mapped[List["Exchange"]] = relationship(back_populates="skill", lazy="selectin")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), onupdate=func.now())
    users: Mapped[List["User"]] = relationship(secondary=UserSkillAssoc.__table__, back_populates="skills", lazy="selectin")
    can_teach: Mapped[bool] = mapped_column(Boolean(), default=False)
    want_learn: Mapped[bool] = mapped_column(Boolean(), default=False)


class Exchange(Base):
    __tablename__ = "exchanges"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    sender_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    receiver_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"))
    date_at_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    message: Mapped[str] = mapped_column(Text(1000))
    status: Mapped[ExchangeStatus] = mapped_column(Enum(ExchangeStatus), default=ExchangeStatus.pending)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), onupdate=func.now())
    skill: Mapped[Skill] = relationship(back_populates="exchanges", lazy="selectin")
    sender: Mapped[User] = relationship(back_populates="send_exchanges", foreign_keys=[sender_id], lazy="selectin")
    receiver: Mapped[User] = relationship(back_populates="received_exchanges", foreign_keys=[receiver_id], lazy="selectin")

class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    sender_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    receiver_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    rating: Mapped[ReviewLevel] = mapped_column(Enum(ReviewLevel), default=ReviewLevel.five)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), onupdate=func.now())
    comment: Mapped[Optional[str]] = mapped_column(String(250), default=None, nullable=True)
    sender: Mapped[User] = relationship(back_populates="send_reviews", foreign_keys=[sender_id], lazy="selectin")
    receiver: Mapped[User] = relationship(back_populates="received_reviews", foreign_keys=[receiver_id], lazy="selectin")
    exchange_id: Mapped[int] = mapped_column(ForeignKey("exchanges.id", ondelete="CASCADE"))
    exchange: Mapped[Exchange] = relationship(back_populates="review", lazy="selectin")

async def create_db():
    async with engine.connect() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        # await conn.run_sync(Base.metadata.create_all)

async def get_db():
    async with Session() as session:
        yield session