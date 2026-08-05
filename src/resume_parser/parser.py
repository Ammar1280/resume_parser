"""Core parsing logic: turn raw CV text into a validated Resume object.

Design notes:
- The prompt template lives in prompts/extract_resume_v1.md, not in this
  file, so it can be reviewed/versioned/diffed independently of code.
- The model is forced to answer via a tool call whose input_schema is
  generated directly from schema.Resume, so "the schema" only exists in
  one place.
- On any failure (bad tool call, JSON that doesn't validate, API error),
  we retry exactly once. If the retry also fails, we raise a
  ParseFailure with details rather than returning a partial/fabricated
  result or silently skipping the file — the caller (cli.py) is
  responsible for reporting that failure to the user.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from anthropic import Anthropic
from pydantic import ValidationError

from resume_parser.schema import RESUME_JSON_SCHEMA, Resume

PROMPT_PATH = Path(__file__).resolve().parents[2] / "prompts" / "extract_resume_v1.md"
MODEL_NAME = "claude-sonnet-4-6"
TOOL_NAME = "record_resume"


class ParseFailure(Exception):
    """Raised when a CV could not be parsed into a valid Resume after retrying."""

    def __init__(self, source: str, attempts: list[str]):
        self.source = source
        self.attempts = attempts
        super().__init__(
            f"Failed to parse '{source}' after {len(attempts)} attempt(s): "
            f"{attempts[-1]}"
        )


def _load_prompt(cv_text: str) -> str:
    template = PROMPT_PATH.read_text(encoding="utf-8")
    return template.replace("{cv_text}", cv_text)


def _call_model(client: Anthropic, prompt: str, error_feedback: str | None = None) -> dict:
    """Single API call. Returns the raw tool input dict (unvalidated)."""
    user_content = prompt
    if error_feedback:
        user_content += (
            "\n\nYour previous attempt was invalid for this reason:\n"
            f"{error_feedback}\n"
            "Please correct it and call record_resume again with valid data."
        )

    response = client.messages.create(
        model=MODEL_NAME,
        max_tokens=4096,
        tools=[
            {
                "name": TOOL_NAME,
                "description": "Record the structured fields extracted from a resume.",
                "input_schema": RESUME_JSON_SCHEMA,
            }
        ],
        tool_choice={"type": "tool", "name": TOOL_NAME},
        messages=[{"role": "user", "content": user_content}],
    )

    for block in response.content:
        if block.type == "tool_use" and block.name == TOOL_NAME:
            return block.input

    raise ValueError("Model response did not include the expected tool call")


def parse_cv_text(client: Anthropic, cv_text: str, source_name: str = "<in-memory>") -> Resume:
    """Parse one CV's raw text into a validated Resume, retrying once on failure."""
    prompt = _load_prompt(cv_text)
    attempts: list[str] = []

    for attempt_num in range(2):  # initial attempt + one retry
        error_feedback = attempts[-1] if attempts else None
        try:
            raw = _call_model(client, prompt, error_feedback=error_feedback)
            return Resume.model_validate(raw)
        except ValidationError as e:
            attempts.append(f"schema validation error: {e}")
        except (ValueError, json.JSONDecodeError) as e:
            attempts.append(f"malformed model response: {e}")
        except Exception as e:  # API-level errors (rate limit, connection, etc.)
            attempts.append(f"API error: {e}")

    raise ParseFailure(source_name, attempts)


@dataclass
class FileResult:
    source_path: Path
    resume: Resume | None
    error: str | None


def parse_cv_file(client: Anthropic, path: Path) -> FileResult:
    cv_text = path.read_text(encoding="utf-8", errors="replace")
    try:
        resume = parse_cv_text(client, cv_text, source_name=path.name)
        return FileResult(source_path=path, resume=resume, error=None)
    except ParseFailure as e:
        return FileResult(source_path=path, resume=None, error=str(e))
