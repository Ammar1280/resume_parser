"""Tests the retry-once-then-report contract without hitting the real API.

We fake the bits of the Anthropic SDK response shape that parser.py reads
(response.content[i].type / .name / .input), and drive the fake client
with a queue of canned responses or exceptions per test.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from resume_parser.parser import TOOL_NAME, ParseFailure, parse_cv_text


def make_tool_use_response(input_dict: dict):
    block = SimpleNamespace(type="tool_use", name=TOOL_NAME, input=input_dict)
    return SimpleNamespace(content=[block])


class FakeMessages:
    def __init__(self, queue):
        # queue: list of either dicts (tool input to return) or Exception instances
        self._queue = list(queue)
        self.calls = 0

    def create(self, **kwargs):
        self.calls += 1
        item = self._queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return make_tool_use_response(item)


class FakeClient:
    def __init__(self, queue):
        self.messages = FakeMessages(queue)


VALID_MINIMAL = {"full_name": "Test Person"}
INVALID_EXTRA_FIELD = {"full_name": "Test Person", "not_in_schema": "oops"}


def test_succeeds_on_first_attempt():
    client = FakeClient([VALID_MINIMAL])
    resume = parse_cv_text(client, "some cv text", source_name="a.txt")
    assert resume.full_name == "Test Person"
    assert client.messages.calls == 1


def test_retries_once_then_succeeds():
    client = FakeClient([INVALID_EXTRA_FIELD, VALID_MINIMAL])
    resume = parse_cv_text(client, "some cv text", source_name="b.txt")
    assert resume.full_name == "Test Person"
    assert client.messages.calls == 2


def test_fails_after_one_retry_raises_parsefailure_not_silent():
    client = FakeClient([INVALID_EXTRA_FIELD, INVALID_EXTRA_FIELD])
    with pytest.raises(ParseFailure) as excinfo:
        parse_cv_text(client, "some cv text", source_name="c.txt")
    assert client.messages.calls == 2  # exactly one retry, not more
    assert "c.txt" in str(excinfo.value)


def test_api_error_is_retried_once_then_reported():
    client = FakeClient([ConnectionError("boom"), ConnectionError("boom again")])
    with pytest.raises(ParseFailure):
        parse_cv_text(client, "some cv text", source_name="d.txt")
    assert client.messages.calls == 2
