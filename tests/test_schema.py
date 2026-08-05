from pydantic import ValidationError
import pytest

from resume_parser.schema import Resume


def test_minimal_resume_is_valid():
    r = Resume()
    assert r.full_name is None
    assert r.skills == []
    assert r.work_experience == []


def test_full_resume_round_trips():
    data = {
        "full_name": "Ada Lovelace",
        "email": "ada@example.com",
        "phone": None,
        "location": "London, UK",
        "summary": None,
        "skills": ["Mathematics", "Analytical Engines"],
        "work_experience": [
            {
                "company": "Analytical Engine Co",
                "title": "Programmer",
                "location": None,
                "start_date": "1843",
                "end_date": "Present",
                "description": None,
            }
        ],
        "education": [],
        "certifications": [],
        "languages": ["English", "French"],
    }
    r = Resume.model_validate(data)
    assert r.full_name == "Ada Lovelace"
    assert r.work_experience[0].company == "Analytical Engine Co"


def test_extra_fields_are_rejected():
    with pytest.raises(ValidationError):
        Resume.model_validate({"full_name": "X", "not_a_real_field": 123})


def test_missing_values_must_be_null_not_placeholder_strings():
    # The schema itself can't stop a model from writing "N/A" into a string
    # field -- that's a prompting concern -- but it does guarantee that
    # *unset* fields default to null/[] rather than requiring a value.
    r = Resume.model_validate({"full_name": "X"})
    assert r.email is None
    assert r.phone is None
    assert r.certifications == []
