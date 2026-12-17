"""
CLI entry point and input/output handlers for Call Me Maybe.
"""

import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from typing import Any


def parse_cli_args() -> argparse.Namespace:
    """Parse command line arguments with default paths."""
    parser = argparse.ArgumentParser(description="CLI for the application")
    parser.add_argument(
        "--functions_definition",
        type=str,
        default="data/input/functions_definition.json",
        help="Path to function definitions JSON.",
    )
    parser.add_argument(
        "--input",
        type=str,
        default="data/input/function_calling_tests.json",
        help="Path to test prompts JSON.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="data/output/function_calling_results.json",
        help="Path where the result JSON array will be written.",
    )
    return parser.parse_args()


def load_file(file_path: str) -> Any:
    """Safely load and parse a JSON file."""
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            return json.load(file)
    except OSError as e:
        print(
            f"Error: File {file_path} not found or cannot be opened. {e}",
            file=sys.stderr,
        )
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(
            f"Error: Invalid JSON in file '{file_path}': {e}",
            file=sys.stderr,
        )
        sys.exit(1)


def write_output_file(file_path: str, data: Any) -> None:
    """Write JSON to a temp file, then atomically swap it into place."""
    target = Path(file_path)
    tmp_path: str | None = None
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=target.parent,
            prefix=f".{target.name}.",
            suffix=".tmp",
            delete=False,
        ) as tmp:
            tmp_path = tmp.name
            json.dump(data, tmp, indent=2)
        os.replace(tmp_path, target)
    except OSError as e:
        if tmp_path is not None:
            Path(tmp_path).unlink(missing_ok=True)
        print(
            f"Filesystem Error: Cannot write output file '{file_path}'. "
            f"({e})",
            file=sys.stderr,
        )
        sys.exit(1)
