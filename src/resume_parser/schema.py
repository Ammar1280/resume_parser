"""Strict schema for parsed resumes.

This is the single source of truth for what a "valid" parsed resume looks
like. Every field that might legitimately be absent from a CV is Optional
and defaults to None (or an empty list for repeated fields) rather than
being required — the model is instructed to use null instead of guessing,
and this schema is what makes that guarantee enforceable.

`model_config = ConfigDict(extra="forbid")` means any field the model
invents that isn't in this schema will fail validation instead of silently
passing through.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Experience(BaseModel):
    model_config = ConfigDict(extra="forbid")

    company: str | None = None
    title: str | None = None
    location: str | None = None
    start_date: str | None = Field(
        default=None,
        description="Normalized to YYYY-MM or YYYY if only a year is given. Null if unknown.",
    )
    end_date: str | None = Field(
        default=None,
        description="Normalized to YYYY-MM, YYYY, or the literal string 'Present'. Null if unknown.",
    )
    description: str | None = None


class Education(BaseModel):
    model_config = ConfigDict(extra="forbid")

    institution: str | None = None
    degree: str | None = None
    field_of_study: str | None = None
    start_date: str | None = None
    end_date: str | None = None


class Resume(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    summary: str | None = None
    skills: list[str] = Field(default_factory=list)
    work_experience: list[Experience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)


# JSON schema handed to the model as a tool definition. Built once at import
# time so parser.py and any tests reference the exact same schema that
# validation runs against.
RESUME_JSON_SCHEMA = Resume.model_json_schema()
