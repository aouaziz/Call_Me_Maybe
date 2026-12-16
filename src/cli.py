"""
CLI entry point and input/output handlers for Call Me Maybe.
"""

import argparse
import json
from pathlib import Path
import sys
from typing import Any, TextIO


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


def load_output_file(file_path: str) -> TextIO:
    """Ensure directory exists and open destination file for writing."""
    try:
        return open(file_path, "w", encoding="utf-8")
    except FileNotFoundError:
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        return open(file_path, "w", encoding="utf-8")
    except OSError as e:
        print(
            f"Filesystem Error: Cannot setup output file '{file_path}'. ({e})",
            file=sys.stderr,
        )
        sys.exit(1)
