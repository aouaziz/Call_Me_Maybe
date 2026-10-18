# Implementation Guide: Step 0 and Step 1
**Standard:** ISO 24495-1:2023 (Plain Language)  
**Project:** Call Me Maybe (Function-Calling System)  
**Authority:** [en.subject.md](file:///home/aouaziz/Desktop/Call_Me_Maybe/en.subject.md) | [AI_DEVELOPMENT_RULES.md](file:///home/aouaziz/Desktop/Call_Me_Maybe/AI_DEVELOPMENT_RULES.md) | [BLUEPRINT_FINAL_PIPELINE.md](file:///home/aouaziz/Desktop/Call_Me_Maybe/BLUEPRINT_FINAL_PIPELINE.md)

---

## Document Overview and Plain Language Principles

This document explains **Step 0 (Project Setup & CLI)** and **Step 1 (Input Ingestion & Validation)**. In accordance with ISO 24495-1:2023, this guide adheres to four core principles:
1. **Relevant**: Contains only what is needed to implement and verify Steps 0 and 1 without external distractions.
2. **Findable**: Uses clear structural hierarchy, visual tables, and explicit checklists.
3. **Understandable**: Written in direct, active voice without ambiguous jargon.
4. **Usable**: Provides actionable, conceptual blueprints without ready-made source code, enabling you to build and understand the system yourself.

---

## Table of Contents
1. [Step 0: Project Setup, Environment, and CLI](#step-0-project-setup-environment-and-cli)
   - [0.1 Purpose and Definition of Done](#01-purpose-and-definition-of-done)
   - [0.2 Required Directory Structure](#02-required-directory-structure)
   - [0.3 Technical Rules and Constraints](#03-technical-rules-and-constraints)
   - [0.4 Component Specifications (Makefile, Environment, CLI)](#04-component-specifications)
   - [0.5 Implementation Workflow](#05-implementation-workflow-step-0)
   - [0.6 Verification Checklist for Step 0](#06-verification-checklist-for-step-0)
2. [Step 1: Input Ingestion, Parsing, and Validation](#step-1-input-ingestion-parsing-and-validation)
   - [1.1 Purpose and Definition of Done](#11-purpose-and-definition-of-done)
   - [1.2 Input File Specifications](#12-input-file-specifications)
   - [1.3 Error Handling Architecture](#13-error-handling-architecture)
   - [1.4 Pydantic Modeling Strategy](#14-pydantic-modeling-strategy)
   - [1.5 Implementation Workflow](#15-implementation-workflow-step-1)
   - [1.6 Verification Checklist for Step 1](#16-verification-checklist-for-step-1)
3. [Transition: Hand-off to Step 2](#transition-hand-off-to-step-2)

---

# Step 0: Project Setup, Environment, and CLI

## 0.1 Purpose and Definition of Done
The objective of Step 0 is to create the operational scaffolding of the repository.

**Definition of Done:**
- A clean virtual environment can be initialized at any time by running `uv sync`.
- The application executes using the required CLI shape: `uv run python -m src`.
- The CLI accepts default paths and optional custom file path flags.
- All mandatory `Makefile` targets exist, execute properly, and produce no syntax or execution errors.
- Strict static analysis (`flake8` and `mypy` with subject flags) passes with zero errors and zero warnings.

---

## 0.2 Required Directory Structure
Create the following layout in your workspace:

```text
Call_Me_Maybe/
├── .gitignore
├── Makefile
├── pyproject.toml
├── README.md
├── llm_sdk/                  # Pre-existing local SDK package
│   ├── llm_sdk/
│   ├── pyproject.toml
│   └── uv.lock
├── data/
│   ├── input/
│   │   ├── functions_definition.json
│   │   └── function_calling_tests.json
│   └── output/               # Created at runtime (do not commit)
└── src/
    ├── __init__.py           # Declares 'src' as a Python package
    ├── __main__.py           # Package entry point for 'python -m src'
    └── [your modules].py     # Logic, CLI parser, and configuration
```

---

## 0.3 Technical Rules and Constraints

### Language and Packages
- **Python Version**: Minimum Python 3.10.
- **Package Manager**: Use `uv` exclusively.
- **Allowed Project Dependencies**: `pydantic` and `numpy`.
- **Allowed Standard Libraries**: `json`, `sys`, `pathlib`, `argparse`, `typing`.
- **Forbidden Packages**: Do not add `torch`, `transformers`, `huggingface-hub`, `dspy`, or `outlines` as direct project dependencies. Model inference is strictly accessed via the local `llm_sdk` package.
- **SDK Usage**: Access only public methods of `Small_LLM_Model` in `llm_sdk`. Never access private methods or attributes.

---

## 0.4 Component Specifications

### A. Environment Configuration (`pyproject.toml`)
- Configure standard project metadata (name, version, required Python version `>=3.10`).
- Specify runtime dependencies: `pydantic>=2.0` and `numpy`.
- Specify development dependencies: `flake8`, `mypy`, and `pytest`.
- Declare `llm_sdk` as a local directory dependency so that `uv sync` links it automatically into the virtual environment.

### B. Build Automation (`Makefile`)
The `Makefile` must implement the following exact targets:

| Target Name | Purpose | Underlying Command / Behavior |
| :--- | :--- | :--- |
| `install` | Install project dependencies | Run `uv sync` |
| `run` | Run default application entry point | Run `uv run python -m src` |
| `debug` | Run main script with Python debugger | Run `uv run python -m pdb -m src` |
| `clean` | Remove temporary cache files | Delete `__pycache__`, `.mypy_cache`, `.pytest_cache`, and build files |
| `lint` | Static analysis and type checking | Run: `flake8 .` and `mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs` |
| `lint-strict` | *(Optional)* Strict linting | Run: `flake8 .` and `mypy . --strict` |

> [!IMPORTANT]
> The flags for `mypy` under the `lint` target are mandatory per the subject requirements. Do not alter or omit any flag.

### C. Command Line Interface (CLI)
The CLI must conform to the subject's exact execution format:
```bash
uv run python -m src [--functions_definition <file>] [--input <file>] [--output <file>]
```

- **Option `--functions_definition`**: Path to function definitions JSON.  
  *Default value:* `data/input/functions_definition.json`
- **Option `--input`**: Path to test prompts JSON.  
  *Default value:* `data/input/function_calling_tests.json`
- **Option `--output`**: Path where the result JSON array will be written.  
  *Default value:* `data/output/function_calling_results.json`

---

## 0.5 Implementation Workflow (Step 0)

1. **Set Up Version Control Exclusions**:
   - Create `.gitignore`. Add `.venv/`, `__pycache__/`, `*.pyc`, `.mypy_cache/`, `.pytest_cache/`, and the output folder `data/output/`.
2. **Author `pyproject.toml`**:
   - Define project metadata, required dependencies (`pydantic`, `numpy`), dev tools (`flake8`, `mypy`), and the local dependency path to `./llm_sdk`.
   - Run `uv sync` to lock dependencies and create the `.venv` directory.
3. **Author `Makefile`**:
   - Define all required targets (`install`, `run`, `debug`, `clean`, `lint`, `lint-strict`).
   - Use `.PHONY` declarations for non-file targets.
4. **Implement CLI and Entry Point**:
   - In `src/`, create a dedicated argument parser module using Python's standard `argparse` library.
   - Configure the parser to accept the three optional flags with their default paths.
   - Create `src/__main__.py`. Have it invoke the argument parser, resolve file paths, and print startup confirmation or errors.
5. **Add Code Documentation and Types**:
   - Ensure every module, class, and function has a PEP 257 docstring.
   - Add explicit type annotations to all parameters, variables, and return types.

---

## 0.6 Verification Checklist for Step 0
Verify each item manually before proceeding to Step 1:
- [ ] Running `make clean` deletes all cache directories.
- [ ] Running `make install` completes with `uv sync` without warnings.
- [ ] Running `make lint` passes with 0 flake8 errors and 0 mypy issues.
- [ ] Running `uv run python -m src --help` prints the three supported flags and their default paths.
- [ ] Running `uv run python -m src` runs cleanly and exits with status code 0.

---

# Step 1: Input Ingestion, Parsing, and Validation

## 1.1 Purpose and Definition of Done
The objective of Step 1 is to safely load and validate the input JSON files before any model inference or token processing occurs.

**Definition of Done:**
- The program safely opens and parses both input files using context managers.
- File access errors (missing files, bad permissions) and JSON syntax errors (corrupted or malformed files) are intercepted gracefully without unhandled tracebacks.
- Every function definition and prompt is validated using strict Pydantic models.
- Duplicate function names and unsupported parameter types are detected and rejected.
- Validated definitions are transformed into structured, in-memory objects ready for downstream stages.

---

## 1.2 Input File Specifications

### 1. Function Definitions (`functions_definition.json`)
Contains a JSON array of function definition objects. Each object must have:
- `name` *(string)*: Unique identifier of the function.
- `description` *(string)*: Clear description of what the function performs.
- `parameters` *(object)*: Map where each key is a parameter name and each value specifies its type.
  - Allowed types per the subject: `"number"`, `"string"`, and `"boolean"`.
- `returns` *(object)*: Object containing the return type specification (e.g. `{"type": "number"}`).

### 2. Test Prompts (`function_calling_tests.json`)
Contains a JSON array of test cases. Each object must have:
- `prompt` *(string)*: A non-empty natural language query to be translated into a function call.

---

## 1.3 Error Handling Architecture
Per assignment rules, the application must **never crash unexpectedly** due to bad input files. All errors must be handled gracefully with meaningful error messages.

Implement a 4-tier error handling defense:

```
+-------------------------------------------------------------+
| Tier 1: Filesystem Errors                                   |
| (Catch FileNotFoundError, PermissionError, IsADirectoryError)|
+------------------------------+------------------------------+
                               |
                               v
+-------------------------------------------------------------+
| Tier 2: JSON Syntax Errors                                  |
| (Catch json.JSONDecodeError - line/column details)          |
+------------------------------+------------------------------+
                               |
                               v
+-------------------------------------------------------------+
| Tier 3: Schema Structural Errors                            |
| (Catch pydantic.ValidationError - missing keys, bad types)  |
+------------------------------+------------------------------+
                               |
                               v
+-------------------------------------------------------------+
| Tier 4: Domain Semantic Violations                          |
| (Reject duplicate names, unsupported types, empty prompts)  |
+-------------------------------------------------------------+
```

### Actionable Rule for Each Tier:
- **Filesystem Errors**: Intercept `OSError` / `FileNotFoundError`. Emit a message to standard error explaining which file is missing and exit cleanly.
- **JSON Syntax Errors**: Intercept `json.JSONDecodeError`. Emit a message indicating the exact file and invalid JSON syntax position.
- **Schema Errors**: Intercept Pydantic's `ValidationError`. Format the issues into clean, readable explanations without dumping raw Python stack traces.
- **Domain Errors**: Ensure function names are unique and parameters use only supported types. Raise a custom application error if violations occur.

---

## 1.4 Pydantic Modeling Strategy
Rule IV.3.1 mandates: *"All classes must use pydantic for validation."*

Design the following Pydantic models in your validation module:

1. **Parameter Schema Model**:
   - Attributes: `type` (Literal or Enum containing `"number"`, `"string"`, `"boolean"`).
   - Validates that no unsupported types are accepted.
2. **Function Definition Model**:
   - Attributes: `name` (string), `description` (string), `parameters` (dict mapping parameter name string to Parameter Schema Model), `returns` (object defining return type).
   - Validates: `name` is a non-empty string and a valid identifier.
3. **Function Catalog Model**:
   - Attributes: `functions` (list of Function Definition Models).
   - Validates: Checks for duplicate names across all functions in the catalog. If a duplicate is detected, validation fails.
   - Helper methods: Provides dictionary lookup by function name to retrieve its schema instantly.
4. **Prompt Item Model**:
   - Attributes: `prompt` (string).
   - Validates: `prompt` must be stripped of whitespace and must not be empty.
5. **Prompt Test Suite Model**:
   - Attributes: `items` (list of Prompt Item Models).
   - Validates: List contains at least one test prompt.

---

## 1.5 Implementation Workflow (Step 1)

1. **Create Custom Application Exceptions**:
   - Define clear domain exceptions (e.g., `InputFileError`, `SchemaValidationError`) in a separate module to cleanly separate error states.
2. **Build Pydantic Schema Models**:
   - Implement the models described in Section 1.4.
   - Use strict typing and PEP 257 docstrings on every model and field.
3. **Build the Safe File Reading Utility**:
   - Write a helper function that takes a `Path` argument.
   - Use a `with open(..., mode="r", encoding="utf-8")` context manager.
   - Wrap operations in a `try...except` block covering `OSError` and `json.JSONDecodeError`.
4. **Build the High-Level Loaders**:
   - Implement `load_function_catalog(path)`: reads JSON, validates against `FunctionCatalogModel`, and returns the catalog.
   - Implement `load_test_prompts(path)`: reads JSON, validates against `PromptTestSuiteModel`, and returns the prompt list.
5. **Connect Ingestion to the CLI Entry Point**:
   - In `src/__main__.py`, call the loaders using the paths resolved by the CLI argument parser.
   - Catch application exceptions at the top level. Print a clean error message to `sys.stderr` and exit with an error code (such as `1`) without printing a raw traceback.

---

## 1.6 Verification Checklist for Step 1
Perform these tests to verify your implementation:
- [ ] **Valid Data Test**: Load the default `data/input/functions_definition.json` and `data/input/function_calling_tests.json`. Ensure all 5 functions and 11 prompts load successfully.
- [ ] **Missing File Test**: Run with `--functions_definition nonexistent.json`. Verify the program prints a user-friendly error and exits cleanly.
- [ ] **Corrupt JSON Test**: Point `--input` to a file with invalid JSON (e.g. missing closing brace `}`). Verify the program catches `JSONDecodeError` and reports it clearly.
- [ ] **Duplicate Function Test**: Test a file with two functions having the same `name`. Verify that validation detects and rejects the duplicate.
- [ ] **Invalid Type Test**: Test a file with a parameter typed as `"list"` or `"dictionary"`. Verify validation rejects the unsupported type.
- [ ] **Empty Prompt Test**: Test a prompt file with `{"prompt": ""}`. Verify validation rejects empty prompts.
- [ ] **Static Quality Check**: Run `make lint`. Confirm zero flake8 warnings and zero mypy errors.

---

# Transition: Hand-off to Step 2
Once Steps 0 and 1 are complete, your application will have:
1. A fully functioning CLI and validated environment.
2. An in-memory, validated function catalog containing verified function names, parameter names, and argument types.
3. A validated array of test prompts.

You will then be prepared for **Step 2**: Initializing `llm_sdk.Small_LLM_Model`, reading `get_path_to_vocab_file()`, building token-to-text mappings, and constructing the function-name token trie.

