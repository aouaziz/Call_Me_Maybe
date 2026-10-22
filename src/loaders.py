"""
Data loaders for reading and validating catalog schemas and test prompt suites.
"""

import sys
from typing import List

from pydantic import ValidationError
from src.cli import load_file
from src.models import FunctionCatalog, PromptItem, PromptTestSuite


def load_function_catalog(path: str) -> FunctionCatalog:
    """Load, validate, and return the function definitions catalog."""
    raw_data = load_file(path)
    try:
        return FunctionCatalog.model_validate({"functions": raw_data})
    except ValidationError as err:
        print(f"Validation Error in '{path}':\n{err}", file=sys.stderr)
        sys.exit(1)


def load_test_prompts(path: str) -> List[PromptItem]:
    """Load, validate, and return the test prompts."""
    raw_data = load_file(path)
    try:
        return PromptTestSuite.model_validate({"items": raw_data}).items
    except ValidationError as err:
        print(f"Validation Error in '{path}':\n{err}", file=sys.stderr)
        sys.exit(1)
