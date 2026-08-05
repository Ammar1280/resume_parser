"""Generates fixtures/cvs/*.txt and fixtures/expected/*.json as a matched
pair: each fixture's ground-truth data is used both to render the messy
plain-text CV and to write the expected JSON, so "expected" is correct by
construction rather than hand-transcribed.

Run with:  uv run python fixtures/generate_fixtures.py

Deterministic (fixed seed) so re-running regenerates identical files.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

random.seed(20260806)

HERE = Path(__file__).resolve().parent
CVS_DIR = HERE / "cvs"
EXPECTED_DIR = HERE / "expected"

FIRST_NAMES = [
    "Amara", "Diego", "Yuki", "Fatima", "Liam", "Priya", "Noah", "Chidi",
    "Elena", "Mateus", "Sofia", "Kwame", "Mei", "Ivan", "Zara", "Owen",
    "Layla", "Tomas", "Grace", "Hassan", "Nina", "Arjun", "Clara", "Femi",
    "Ingrid",
]
LAST_NAMES = [
    "Okafor", "Rivera", "Tanaka", "Al-Sayed", "Murphy", "Sharma", "Bennett",
    "Eze", "Petrova", "Costa", "Rossi", "Mensah", "Chen", "Volkov", "Haddad",
    "Wallace", "Farah", "Novak", "Kim", "Malik", "Larsen", "Rao", "Dubois",
    "Adeyemi", "Berg",
]
COMPANIES = [
    "Nimbus Systems", "Orchard Analytics", "Vertex Retail Group", "Blue Harbor Logistics",
    "Cinderpath Media", "Fjord Health Technologies", "Anchorline Financial", "Kestrel Robotics",
    "Meridian Public Schools", "Loom & Co.", "Basalt Energy", "Copperfield Consulting",
]
TITLES = [
    "Software Engineer", "Data Analyst", "Operations Manager", "Marketing Coordinator",
    "Registered Nurse", "Project Manager", "Financial Analyst", "UX Designer",
    "Customer Support Lead", "Mechanical Engineer", "Sales Associate", "Research Assistant",
]
SCHOOLS = [
    "State University", "Northfield College", "Riverside Institute of Technology",
    "Coastal University", "Ashgrove Polytechnic", "Bellmont University",
]
DEGREES = ["B.S.", "B.A.", "M.S.", "M.A.", "MBA", "Ph.D."]
FIELDS = [
    "Computer Science", "Business Administration", "Mechanical Engineering",
    "Nursing", "Marketing", "Economics", "Data Science", "Psychology",
]
SKILL_POOL = [
    "Python", "SQL", "Excel", "Project Management", "Salesforce", "AutoCAD",
    "Tableau", "Java", "Public Speaking", "Adobe Photoshop", "React",
    "Bookkeeping", "Spanish", "Conflict Resolution", "Docker", "AWS",
]
CERT_POOL = ["PMP", "CPA", "AWS Certified Solutions Architect", "Six Sigma Green Belt", "RN License"]
LANGUAGE_POOL = ["English", "Spanish", "Mandarin", "French", "Portuguese", "Arabic", "Yoruba"]


def rand_email(first, last):
    domain = random.choice(["gmail.com", "outlook.com", "yahoo.com", "protonmail.com"])
    sep = random.choice([".", "_", ""])
    return f"{first.lower()}{sep}{last.lower()}@{domain}"


def rand_phone():
    return f"({random.randint(200,999)}) {random.randint(200,999)}-{random.randint(1000,9999)}"


def rand_year(lo=2005, hi=2024):
    return random.randint(lo, hi)


def make_experience_entries(n):
    entries = []
    year_cursor = rand_year(2018, 2023)
    for i in range(n):
        start_year = year_cursor - random.randint(1, 3)
        is_current = i == 0 and random.random() < 0.4
        end_year = None if is_current else start_year + random.randint(1, 2)
        has_month = random.random() < 0.6
        start_month = random.randint(1, 12) if has_month else None
        end_month = random.randint(1, 12) if (has_month and end_year) else None

        entries.append({
            "company": random.choice(COMPANIES),
            "title": random.choice(TITLES),
            "location": random.choice([None, f"{random.choice(['Austin, TX', 'Portland, OR', 'Remote', 'Chicago, IL', 'Lagos, Nigeria', 'Berlin, Germany'])}"]),
            "start_year": start_year,
            "start_month": start_month,
            "end_year": end_year,
            "end_month": end_month,
            "is_current": is_current,
            "description": random.choice([
                "Led cross-functional projects and improved reporting workflows.",
                "Managed a team of 4 and reduced turnaround time by 20%.",
                "Built internal tools to streamline day-to-day operations.",
                None,
            ]),
        })
        year_cursor = start_year
    return entries


def fmt_date(year, month):
    if year is None:
        return None
    if month:
        return f"{year:04d}-{month:02d}"
    return f"{year:04d}"


def render_cv_text(person, style):
    """Render the same ground-truth `person` dict into one of several messy
    text layouts, and randomly omit a few optional fields."""
    lines = []
    name_line = person["full_name"]
    if style == "caps_header":
        name_line = name_line.upper()
    lines.append(name_line)

    contact_bits = []
    if person["include_email"]:
        contact_bits.append(person["email"])
    if person["include_phone"]:
        contact_bits.append(person["phone"])
    if person["include_location"]:
        contact_bits.append(person["location"])
    if contact_bits:
        sep = " | " if style != "compact" else " - "
        lines.append(sep.join(contact_bits))
    lines.append("")

    if person["include_summary"]:
        lines.append("SUMMARY" if style != "lowercase_headers" else "summary")
        lines.append(person["summary"])
        lines.append("")

    lines.append("EXPERIENCE" if style != "lowercase_headers" else "experience")
    for exp in person["experience"]:
        start_str = fmt_date(exp["start_year"], exp["start_month"]) or str(exp["start_year"])
        end_str = "Present" if exp["is_current"] else (fmt_date(exp["end_year"], exp["end_month"]) or str(exp["end_year"]))
        header = f"{exp['title']}, {exp['company']}"
        if exp["location"]:
            header += f" ({exp['location']})"
        lines.append(header)
        lines.append(f"{start_str} - {end_str}")
        if exp["description"]:
            lines.append(f"- {exp['description']}")
        lines.append("")

    if person["education"]:
        lines.append("EDUCATION" if style != "lowercase_headers" else "education")
        for edu in person["education"]:
            edu_line = f"{edu['degree']} in {edu['field']}, {edu['institution']}"
            lines.append(edu_line)
            if edu.get("end_year"):
                lines.append(str(edu["end_year"]))
        lines.append("")

    if person["skills"]:
        lines.append("SKILLS" if style != "lowercase_headers" else "skills")
        if style == "bulleted_skills":
            lines.extend(f"- {s}" for s in person["skills"])
        else:
            lines.append(", ".join(person["skills"]))
        lines.append("")

    if person["certifications"]:
        lines.append("CERTIFICATIONS")
        lines.append(", ".join(person["certifications"]))
        lines.append("")

    if person["languages"]:
        lines.append("LANGUAGES")
        lines.append(", ".join(person["languages"]))
        lines.append("")

    if style == "extra_whitespace":
        text = "\n\n".join(l for l in lines)
    else:
        text = "\n".join(lines)
    return text.strip() + "\n"


def build_person(idx):
    first = random.choice(FIRST_NAMES)
    last = random.choice(LAST_NAMES)
    full_name = f"{first} {last}"

    include_email = random.random() < 0.85
    include_phone = random.random() < 0.75
    include_location = random.random() < 0.6
    include_summary = random.random() < 0.6

    n_exp = random.randint(1, 3)
    experience = make_experience_entries(n_exp)

    n_edu = random.choice([0, 1, 1, 2])
    education = []
    for _ in range(n_edu):
        education.append({
            "institution": random.choice(SCHOOLS),
            "degree": random.choice(DEGREES),
            "field": random.choice(FIELDS),
            "end_year": rand_year(2003, 2023),
        })

    skills = random.sample(SKILL_POOL, k=random.randint(0, 6))
    certifications = random.sample(CERT_POOL, k=random.randint(0, 2))
    languages = random.sample(LANGUAGE_POOL, k=random.randint(0, 3))

    person = {
        "full_name": full_name,
        "email": rand_email(first, last) if include_email else None,
        "include_email": include_email,
        "phone": rand_phone() if include_phone else None,
        "include_phone": include_phone,
        "location": random.choice(["Austin, TX", "Portland, OR", "Chicago, IL", "Denver, CO", "Lagos, Nigeria"]) if include_location else None,
        "include_location": include_location,
        "summary": "Results-driven professional with a track record of delivering measurable impact." if include_summary else None,
        "include_summary": include_summary,
        "experience": experience,
        "education": education,
        "skills": skills,
        "certifications": certifications,
        "languages": languages,
    }
    return person


def person_to_expected(person):
    return {
        "full_name": person["full_name"],
        "email": person["email"] if person["include_email"] else None,
        "phone": person["phone"] if person["include_phone"] else None,
        "location": person["location"] if person["include_location"] else None,
        "summary": person["summary"] if person["include_summary"] else None,
        "skills": person["skills"],
        "work_experience": [
            {
                "company": exp["company"],
                "title": exp["title"],
                "location": exp["location"],
                "start_date": fmt_date(exp["start_year"], exp["start_month"]),
                "end_date": "Present" if exp["is_current"] else fmt_date(exp["end_year"], exp["end_month"]),
                "description": exp["description"],
            }
            for exp in person["experience"]
        ],
        "education": [
            {
                "institution": edu["institution"],
                "degree": edu["degree"],
                "field_of_study": edu["field"],
                "start_date": None,
                "end_date": str(edu["end_year"]) if edu.get("end_year") else None,
            }
            for edu in person["education"]
        ],
        "certifications": person["certifications"],
        "languages": person["languages"],
    }


STYLES = [
    "standard", "caps_header", "lowercase_headers", "compact",
    "bulleted_skills", "extra_whitespace",
]


def main(n=25):
    CVS_DIR.mkdir(parents=True, exist_ok=True)
    EXPECTED_DIR.mkdir(parents=True, exist_ok=True)

    for i in range(1, n + 1):
        person = build_person(i)
        style = STYLES[i % len(STYLES)]
        cv_text = render_cv_text(person, style)
        expected = person_to_expected(person)

        stem = f"cv_{i:03d}"
        (CVS_DIR / f"{stem}.txt").write_text(cv_text, encoding="utf-8")
        (EXPECTED_DIR / f"{stem}.json").write_text(
            json.dumps(expected, indent=2), encoding="utf-8"
        )

    print(f"Generated {n} fixtures into {CVS_DIR} and {EXPECTED_DIR}")


if __name__ == "__main__":
    main()
