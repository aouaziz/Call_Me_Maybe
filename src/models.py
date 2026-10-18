"""
Pydantic schema models for validating input JSON data.
"""

from typing import Dict, List, Literal, Any
from pydantic import BaseModel, Field, field_validator, model_validator

class ParameterSchema(BaseModel):
    """Schema for a single parameter's type."""
    type: Literal["number", "string", "boolean"]

class FunctionDefinition(BaseModel):
    """Schema defining a single function's structure."""
    name: str = Field(min_length=1)
    description: str
    parameters: Dict[str, ParameterSchema]
    returns: Dict[str, Any]

    @field_validator("name")
    @classmethod
    def check_valid_identifier(cls, value: str) -> str:
        """Ensure the function name is a valid identifier."""
        if not value.isidentifier():
            raise ValueError(f"Function name '{value}' must be a valid identifier.")
        return value

class FunctionCatalog(BaseModel):
    """Catalog containing a validated list of function definitions."""
    functions: List[FunctionDefinition]

    @model_validator(mode="after")
    def check_duplicate_names(self) -> "FunctionCatalog":
        """Verify that all function names in the catalog are unique."""
        seen_names = set()
        for func in self.functions:
            if func.name in seen_names:
                raise ValueError(f"Duplicate function name detected: '{func.name}'")
            seen_names.add(func.name)
        return self

    def get_function_map(self) -> Dict[str, FunctionDefinition]:
        """Return a dictionary lookup for instant schema retrieval by name."""
        return {func.name: func for func in self.functions}

class PromptItem(BaseModel):
    """Schema for a single test prompt."""
    prompt: str = Field(min_length=1)

    @field_validator("prompt")
    @classmethod
    def strip_whitespace(cls, value: str) -> str:
        """Strip whitespace and ensure the prompt is not empty."""
        stripped = value.strip()
        if not stripped:
            raise ValueError("Prompt cannot be empty or just whitespace.")
        return stripped

class PromptTestSuite(BaseModel):
    """Collection of test prompts to be executed."""
    items: List[PromptItem] = Field(min_length=1)