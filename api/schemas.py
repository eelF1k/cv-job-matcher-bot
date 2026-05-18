from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    status: str = "ok"


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    telegram_id: int
    name: str | None = None
    role: str | None = None
    level: str | None = None
    years_exp: int | None = None
    primary_stack: list[str] | None = None
    has_cv: bool = False


class CVParseResult(BaseModel):
    name: str | None = None
    role: str | None = None
    level: str | None = None
    years_exp: int | None = None
    languages: list[dict[str, str]] = []
    location: str | None = None
    relocation: str | None = None
    work_format: str | None = None
    timezone: str | None = None
    primary_stack: list[str] = []
    secondary_stack: list[str] = []
    domains: list[str] = []
    project_types: list[str] = []
    skills_json: dict[str, Any] = {}


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    site: str
    title: str
    company: str | None
    url: str
    parsed_at: datetime
