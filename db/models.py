from __future__ import annotations

import enum
from datetime import datetime, time
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    Time,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class ExperienceLevel(str, enum.Enum):
    JUNIOR = "junior"
    MIDDLE = "middle"
    SENIOR = "senior"
    LEAD = "lead"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    alerts_paused: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    settings: Mapped[UserSettings | None] = relationship(back_populates="user", uselist=False)
    cv: Mapped[CV | None] = relationship(back_populates="user", uselist=False)
    improver_settings: Mapped[CVImproverSettings | None] = relationship(
        back_populates="user", uselist=False
    )


class UserSettings(Base):
    __tablename__ = "user_settings"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    sites: Mapped[list[str]] = mapped_column(ARRAY(String), default=["djinni", "dou"])
    roles: Mapped[list[str]] = mapped_column(
        ARRAY(String), default=["Python Developer", "AI Developer"]
    )
    min_match: Mapped[int] = mapped_column(Integer, default=65)
    salary_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    salary_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    currency: Mapped[str] = mapped_column(String(8), default="USD")
    schedule: Mapped[str] = mapped_column(String(32), default="every_6h")
    blacklist: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    stop_words: Mapped[list[str]] = mapped_column(ARRAY(String), default=["Java", "PHP", "Ruby"])
    lang_filter: Mapped[str] = mapped_column(String(16), default="any")
    min_experience: Mapped[str] = mapped_column(String(8), default="2+")
    employment_type: Mapped[str] = mapped_column(String(32), default="full-time")
    only_with_salary: Mapped[bool] = mapped_column(Boolean, default=False)
    parse_depth: Mapped[str] = mapped_column(String(16), default="new")
    quiet_from: Mapped[time | None] = mapped_column(Time, nullable=True, default=time(23, 0))
    quiet_to: Mapped[time | None] = mapped_column(Time, nullable=True, default=time(8, 0))
    quiet_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    alerts_per_day: Mapped[int] = mapped_column(Integer, default=10)
    group_alerts: Mapped[bool] = mapped_column(Boolean, default=False)
    group_interval: Mapped[str] = mapped_column(String(16), default="6h")
    priority_immediate: Mapped[bool] = mapped_column(Boolean, default=True)
    digest_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    digest_day: Mapped[int] = mapped_column(Integer, default=6)  # 0=Mon, 6=Sun
    digest_time: Mapped[time | None] = mapped_column(Time, nullable=True, default=time(10, 0))

    user: Mapped[User] = relationship(back_populates="settings")


class CV(Base):
    __tablename__ = "cvs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    skills_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    role: Mapped[str | None] = mapped_column(String(256), nullable=True)
    level: Mapped[str | None] = mapped_column(String(32), nullable=True)
    years_exp: Mapped[int | None] = mapped_column(Integer, nullable=True)
    languages_json: Mapped[list[dict[str, str]] | None] = mapped_column(JSONB, nullable=True)
    location: Mapped[str | None] = mapped_column(String(256), nullable=True)
    relocation: Mapped[str | None] = mapped_column(String(32), nullable=True)
    work_format: Mapped[str | None] = mapped_column(String(32), nullable=True)
    timezone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    primary_stack: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    secondary_stack: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    domains: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    project_types: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    user: Mapped[User] = relationship(back_populates="cv")


class CVImproverSettings(Base):
    __tablename__ = "cv_improver_settings"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    tone: Mapped[str] = mapped_column(String(32), default="moderate")
    rewrite_sections: Mapped[list[str]] = mapped_column(
        ARRAY(String), default=["summary", "experience"]
    )
    add_metrics: Mapped[bool] = mapped_column(Boolean, default=True)
    cover_style: Mapped[str] = mapped_column(String(32), default="friendly")
    output_lang: Mapped[str] = mapped_column(String(8), default="en")
    save_versions: Mapped[bool] = mapped_column(Boolean, default=True)
    max_versions: Mapped[int] = mapped_column(Integer, default=25)
    ats_mode: Mapped[str] = mapped_column(String(32), default="balanced")

    user: Mapped[User] = relationship(back_populates="improver_settings")


class CVVersion(Base):
    __tablename__ = "cv_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    job_id: Mapped[int | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True)
    cv_pdf: Mapped[bytes | None] = mapped_column(nullable=True)
    cv_markdown: Mapped[str | None] = mapped_column(Text, nullable=True)
    cover_letter: Mapped[str | None] = mapped_column(Text, nullable=True)
    ats_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    match_score_before: Mapped[float | None] = mapped_column(Float, nullable=True)
    match_score_after: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    site: Mapped[str] = mapped_column(String(64), index=True)
    url_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    url: Mapped[str] = mapped_column(Text)
    title: Mapped[str] = mapped_column(String(512))
    company: Mapped[str | None] = mapped_column(String(256), nullable=True)
    salary_text: Mapped[str | None] = mapped_column(String(256), nullable=True)
    salary_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    salary_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    currency: Mapped[str | None] = mapped_column(String(8), nullable=True)
    location: Mapped[str | None] = mapped_column(String(256), nullable=True)
    remote: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    parsed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Match(Base):
    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    score: Mapped[float] = mapped_column(Float)
    matched: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    missing: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    transferable: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (UniqueConstraint("user_id", "job_id", name="uq_user_job_match"),)


class SavedJob(Base):
    __tablename__ = "saved_jobs"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), primary_key=True)
    saved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AnalyticsEvent(Base):
    __tablename__ = "analytics_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    event_type: Mapped[str] = mapped_column(String(64))
    payload_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
