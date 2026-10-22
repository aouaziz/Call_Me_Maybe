"""Data models for validating function catalogs and test prompts."""

import keyword
from typing import Dict, List, Literal

from pydantic import BaseModel, ConfigDict, field_validator

SupportedType = Literal["string", "number", "integer", "boolean"]


def _check_identifier(name: str) -> str:
    """Verify that a string is a valid, non-keyword Python identifier."""
    if not name.isidentifier() or keyword.iskeyword(name):
        raise ValueError(f"'{name}' is not a valid Python identifier.")
    return name


class StrictModel(BaseModel):
    """Base model that forbids any extra/unknown JSON fields."""

    model_config = ConfigDict(extra="forbid")


class TypeSchema(StrictModel):
    """Schema for parameter and return value types."""

    type: SupportedType


class FunctionDef(StrictModel):
    """Definition of a single callable function."""

    name: str
    description: str
    parameters: Dict[str, TypeSchema]
    returns: TypeSchema

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate the function name identifier."""
        return _check_identifier(v)

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: str) -> str:
        """Ensure the description is not empty or whitespace."""
        if not v.strip():
            raise ValueError("Description cannot be empty.")
        return v

    @field_validator("parameters")
    @classmethod
    def validate_params(
        cls, v: Dict[str, TypeSchema]
    ) -> Dict[str, TypeSchema]:
        """Validate all parameter names."""
        for key in v:
            _check_identifier(key)
        return v


class FunctionCatalog(StrictModel):
    """Top-level container for a list of function definitions."""

    functions: List[FunctionDef]

    @field_validator("functions")
    @classmethod
    def validate_catalog(cls, v: List[FunctionDef]) -> List[FunctionDef]:
        """Ensure the catalog is non-empty and has no duplicate names."""
        if not v:
            raise ValueError("Function catalog cannot be empty.")
        seen: set[str] = set()
        for fn in v:
            if fn.name in seen:
                raise ValueError(f"Duplicate function name: {fn.name}")
            seen.add(fn.name)
        return v


class PromptItem(StrictModel):
    """A single test prompt."""

    prompt: str

    @field_validator("prompt")
    @classmethod
    def validate_prompt(cls, v: str) -> str:
        """Ensure the prompt is not empty or whitespace."""
        if not v.strip():
            raise ValueError("Prompt cannot be empty.")
        return v


class PromptTestSuite(StrictModel):
    """Top-level container for test prompts."""

    items: List[PromptItem]

    @field_validator("items")
    @classmethod
    def validate_suite(cls, v: List[PromptItem]) -> List[PromptItem]:
        """Ensure the prompt suite is not empty."""
        if not v:
            raise ValueError("Prompt test suite cannot be empty.")
        return v
