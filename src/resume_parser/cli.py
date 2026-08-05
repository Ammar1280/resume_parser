"""CLI entry point.

Usage:
    resume-parser <input_dir> <output_dir>

Reads every .txt file in input_dir, parses it, and writes one JSON file per
CV into output_dir. Any files that fail to parse (after the single retry
inside parser.py) are collected into output_dir/failures.json instead of
being silently dropped, and the process exits with status 1 so this is
visible in scripts/CI.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv

from resume_parser.parser import parse_cv_file


def run(input_dir: Path, output_dir: Path) -> int:
    load_dotenv()

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print(
            "ERROR: ANTHROPIC_API_KEY is not set. Add it to your environment "
            "or to a .env file (see .env.example).",
            file=sys.stderr,
        )
        return 2

    if not input_dir.is_dir():
        print(f"ERROR: input directory not found: {input_dir}", file=sys.stderr)
        return 2

    output_dir.mkdir(parents=True, exist_ok=True)
    client = Anthropic(api_key=api_key)

    cv_files = sorted(input_dir.glob("*.txt"))
    if not cv_files:
        print(f"No .txt files found in {input_dir}", file=sys.stderr)
        return 2

    failures = []
    ok_count = 0

    for path in cv_files:
        result = parse_cv_file(client, path)
        if result.error is not None:
            print(f"[FAIL] {path.name}: {result.error}", file=sys.stderr)
            failures.append({"file": path.name, "error": result.error})
            continue

        out_path = output_dir / f"{path.stem}.json"
        out_path.write_text(
            result.resume.model_dump_json(indent=2), encoding="utf-8"
        )
        ok_count += 1
        print(f"[OK]   {path.name} -> {out_path.name}")

    if failures:
        failures_path = output_dir / "failures.json"
        failures_path.write_text(json.dumps(failures, indent=2), encoding="utf-8")
        print(
            f"\n{ok_count} succeeded, {len(failures)} failed. "
            f"See {failures_path} for details.",
            file=sys.stderr,
        )
        return 1

    print(f"\n{ok_count} succeeded, 0 failed.")
    return 0


def main() -> None:
    if len(sys.argv) != 3:
        print("Usage: resume-parser <input_dir> <output_dir>", file=sys.stderr)
        sys.exit(2)

    input_dir = Path(sys.argv[1])
    output_dir = Path(sys.argv[2])
    sys.exit(run(input_dir, output_dir))


if __name__ == "__main__":
    main()
