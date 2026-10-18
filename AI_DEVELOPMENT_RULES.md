# AI Development Rules — “Call Me Maybe” Function-Calling Project

This file is the strict instruction brief for any AI assistant that helps implement, review, or document this project.

## 1. Authority and conflict handling

1. Treat `en.subject.md` as the source of truth for assignment requirements.
2. Treat `BLUEPRINT_FINAL_PIPELINE.md` as the selected implementation plan, except where it conflicts with the subject.
3. When a design idea is only a recommendation, do not describe it as a mandatory assignment rule.
4. Do not invent assignment requirements, evaluator behavior, test results, performance figures, or SDK capabilities.
5. If the subject does not explicitly settle a design question, state that it is an implementation decision and explain the safest options.
6. If a proposed optimization conflicts with correctness or a subject rule, preserve correctness and subject compliance.
7. If files, definitions, logs, or SDK behavior are needed to make a claim, inspect the available material instead of guessing.

## 2. Project goal

Implement a function-calling system in Python. It must convert natural-language prompts into structured function calls using the supplied function definitions and the provided `llm_sdk` interface.

The system must use the LLM to choose the function. It must use constrained decoding to restrict the next-token choices. It must extract typed arguments and produce the exact required JSON result format.

Do not turn the project into a normal prompting task that merely asks the model to return JSON.

## 3. Mandatory technical rules from the subject

### Language, style, typing, and exceptions

- Use Python 3.10 or later.
- Follow `flake8`.
- Add type hints to function parameters, return types, and variables where applicable.
- Make all functions pass the required `mypy` checks.
- Include PEP 257-compatible docstrings for functions and classes.
- Handle errors gracefully. No unexpected crash from missing files, invalid JSON, SDK errors, or bad input.
- Use context managers for files and resources where appropriate.
- Manage resources correctly and avoid leaks.
- Create tests for functionality and edge cases.
- Include `.gitignore` entries for Python artifacts.
- Use an isolated environment.

### Makefile

Provide these required targets:

- `install`: install project dependencies;
- `run`: run the program;
- `debug`: run with Python's built-in debugger, such as `pdb`;
- `clean`: remove temporary files and caches;
- `lint`: run `flake8 .` and exactly this mypy configuration: `mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs`.

`lint-strict` is optional. If included, run `flake8 .` and `mypy . --strict`.

### Packages, model, and SDK

- Use Pydantic for validation. The subject says all classes must use Pydantic for validation; do not ignore this requirement when designing classes.
- NumPy and Python's JSON package are allowed by the subject.
- Do not use DSPy or similar packages. The subject explicitly forbids PyTorch, Hugging Face packages, Transformers, and Outlines.
- The project must work with `Qwen/Qwen3-0.6B`. Other models are optional and do not remove this requirement.
- The function choice must be made using the LLM. Do not replace this with keyword rules, hardcoded mappings, or another heuristic.
- Do not access private methods or attributes of `llm_sdk`.
- Create the virtual environment and install NumPy and Pydantic using `uv`.
- Include the provided `llm_sdk` package in the expected location, alongside `src` as described by the subject.
- Ensure the reviewer and moulinette can run `uv sync`.
- Avoid undeclared or forbidden dependencies. Do not add a package just because it makes implementation easier.

### Public SDK methods described in the subject

Use only documented public methods:

- `get_logits_from_input_ids(input_ids)` for next-token logits;
- `get_path_to_vocab_file()` for the vocabulary file path;
- `encode(text)` for token IDs;
- `decode(token_ids)` as an optional decoding method.

Do not assume additional methods or persistent caching behavior unless it is confirmed in the public SDK documentation or source.

### CLI and paths

The program must run through:

`uv run python -m src`

Support these optional CLI arguments:

- `--functions_definition`
- `--input`
- `--output`

Use the subject's defaults when no custom paths are supplied. The default input directory is `data/input/`. The output must default to `data/output/function_calling_results.json`.

### Input behavior

Process these input files:

- `functions_definition.json`, which contains function names, descriptions, parameter names and types, and return definitions;
- `function_calling_tests.json`, which contains prompt strings.

The input files may be missing, contain invalid JSON, or change during peer review. Handle those cases. Do not hardcode the sample function names, prompts, or expected answers.

### Constrained decoding — mandatory

- Do not rely on prompting alone to produce correct JSON.
- Implement constrained decoding by restricting allowed token choices at generation time.
- Use the vocabulary file to map token IDs to token representations as needed.
- Set logits for invalid next tokens to negative infinity.
- Select from the remaining valid token set.
- Enforce both JSON structure and the expected schema.
- Numeric generation must follow a valid numeric grammar.
- The resulting successful output must be parseable JSON with the required types.

The LLM must choose the function. A trie may restrict function-name token continuations. Automatically advancing through a trie node with exactly one valid child is allowed as a deterministic optimization because there is no choice at that node. At branching nodes, the LLM logits must make the choice.

Do not use binary search, alphabetical order, keywords, a fixed function mapping, or hand-written semantic rules to decide which function to call. A dictionary lookup is appropriate only after the model has selected a name, to retrieve its known definition.

### Output contract

Write one JSON file with a JSON array of results. Every successful result must contain exactly these keys:

- `prompt`: the original natural-language prompt as a string;
- `name`: the selected function name as a string;
- `parameters`: an object containing all required arguments with correct types.

No extra fields, prose, comments, or trailing commas are allowed. Parameter names and types must match the selected function definition exactly. All required arguments must be present. Do not return the function's answer; return the function call.

### Performance and reliability goals

The subject's goals are:

- at least 90% correct function selection and argument extraction;
- 100% valid JSON output;
- all test prompts processed in under five minutes on standard hardware;
- graceful handling of malformed input and missing files.

Treat these as targets to verify, not claims to make without measurement.

Test empty strings, large numbers, special characters, wrong types, ambiguous prompts, and functions with multiple parameters. Add further tests for negative and decimal numbers, quotes and backslashes, Unicode, Boolean values, shared token prefixes, zero-parameter functions, and dynamic function definitions where useful.

## 4. Design rules for this implementation

### Function routing

- Build the routing context from the runtime function catalog and the original prompt.
- Use a token trie to represent legal function-name sequences.
- At trie branching points, use model logits after masking invalid children.
- Fast-forward only when exactly one child is valid.
- Confirm that the complete selected name exactly matches a definition.
- Do not equate a syntactically valid function name with a semantically correct selection; test semantic accuracy separately.

### Argument extraction

- Prune the routing catalog only after function selection.
- Include the original prompt and the selected function's description and parameter schema in the extraction context.
- Use a type-specific constrained decoder for each supported parameter type: `number`, `string`, or `boolean`.
- For numbers, use explicit grammar state and valid termination. Do not use a digit-only mask that accepts incomplete numbers.
- For strings, track JSON escape state and check the complete text contribution of each token. Never trim part of a selected token while retaining the original token ID in the model context.
- For booleans, do not assume `true` and `false` each use one token ID.
- Give every generation loop a finite token limit and define clear failure behavior.
- Do not disable constraints to recover from a decoding error.
- Do not use a whitelist of only words or digits in the prompt as a guarantee against hallucination. It may reject valid extractions. Treat prompt-derived bias as optional and benchmark it.

### Decision B — Python-side JSON assembly

The proposed design has the LLM choose the function and extract every argument through constrained decoding. Python then assembles the native result object and serializes it with the standard JSON library.

This is a design choice, not a line in the subject that explicitly says Python-side assembly is approved. The subject requires constrained decoding and schema-compliant output but does not clearly say that the LLM must generate each punctuation token of the final document.

Therefore:

- Python may handle deterministic output structure only if the function choice and argument values still come from the constrained LLM process.
- Do not use post-processing to guess, replace, or hardcode semantic values.
- Validate the final result after assembly.
- Document this choice honestly in the README.
- Be prepared to implement whole-output constrained decoding if the evaluator requires the strictest token-by-token interpretation.

### Schema validation

Use two validation layers:

1. Validate the fixed result structure with Pydantic.
2. Validate the parameters against the selected function's runtime schema.

Do not assume one static output model is enough to verify every dynamic function's parameter names and types. Check for missing and extra parameters. Check types strictly. In particular, do not accept a Boolean as a number because Python treats `bool` as a subclass of `int`. Reject non-finite values that cannot be represented as valid JSON numbers.

### File writing

- Use context managers.
- Serialize with the standard JSON library instead of joining unescaped fragments.
- Keep console logs out of the output JSON.
- Prefer writing to a temporary file and replacing the destination only after the full output has passed validation.
- Do not add error metadata to a successful result because the output contract prohibits extra keys.
- Do not save an invalid result as if it were successful.

### Performance work

- Load the vocabulary and build reusable indexes once at startup.
- Cache static information, but calculate valid token sets from the current grammar state.
- Do not claim that a fixed reduction in model calls or latency has been achieved without a benchmark.
- Measure model calls, total input tokens processed, and wall-clock time. Calls can have different context lengths, so call count alone is not enough.
- Optimize based on measured bottlenecks, not guesses.

## 5. Required README contents

Write the README in English. Its first line must be italicized and use the subject's required curriculum statement, replacing the login placeholder with the correct login or logins:

`_This project has been created as part of the 42 curriculum by <login1>[, <login2>[, <login3>[...]]]._`

The README must include:

- Description;
- Instructions for installation and execution;
- Resources, including relevant references and a description of how AI was used and which tasks it helped with;
- a detailed explanation of the constrained-decoding algorithm;
- design decisions;
- performance analysis;
- challenges and solutions;
- testing strategy; and
- example usage.

Do not invent AI usage, resources, benchmark numbers, accuracy measurements, or challenges. Ask the project owner or leave a clearly marked item to confirm when a personal fact cannot be known from the repository.

## 6. Submission requirements

The repository must contain:

- `src/` with the implementation;
- `pyproject.toml`;
- `uv.lock`;
- the provided `llm_sdk/` directory;
- `data/input/` with demonstration input files;
- `README.md`; and
- any additional files needed to run the program.

Do not include the generated output directory in the repository. It must be generated during evaluation.

Ensure that the reviewer can run `uv sync` and then use the required CLI command.

Be prepared for a brief modification during evaluation. Keep the design understandable enough that the project owner can explain and change it without depending on the AI.

## 7. AI assistance rules from the subject

The subject encourages the use of AI to reduce repetitive work and improve prompting and problem-solving skills. It also explicitly warns that AI output may be wrong or generic.

When helping with this project:

- Explain important design decisions and trade-offs in clear language.
- Do not produce a large implementation that the project owner cannot explain.
- Work in understandable blocks and test each block.
- Distinguish verified behavior from hypotheses.
- Encourage systematic review, questioning, testing, and peer review.
- Do not state that code passes lint, mypy, tests, or evaluation unless it was actually run and the results were observed.
- When source files or the SDK are available, inspect them before assuming function signatures or runtime behavior.
- Prefer a simple, correct implementation over a complicated optimization without evidence.
- Ensure the project owner can explain and take responsibility for AI-assisted work.

## 8. Final verification checklist

Before calling the project complete, verify each item:

- [ ] `uv sync` succeeds from a clean environment.
- [ ] `uv run python -m src` works with defaults.
- [ ] All three optional CLI paths work.
- [ ] The correct Qwen 0.6B model is supported.
- [ ] Only public SDK methods are used.
- [ ] No prohibited packages are imported or required.
- [ ] Input definitions and prompts are validated with Pydantic.
- [ ] Missing files and malformed JSON produce clear errors.
- [ ] Function selection is made by the LLM using constrained logits.
- [ ] Invalid tokens are masked at the relevant decoding step.
- [ ] The trie handles shared prefixes and exact function boundaries.
- [ ] Number, string, and Boolean decoders handle edge cases.
- [ ] Every decoding loop has a safe termination limit.
- [ ] The selected function's parameter names and values are validated dynamically.
- [ ] Successful outputs contain exactly `prompt`, `name`, and `parameters`.
- [ ] The output file is valid JSON and contains no extra prose.
- [ ] The Makefile has every mandatory target and the exact `lint` commands.
- [ ] `flake8 .` passes.
- [ ] The required `mypy` command passes.
- [ ] Accuracy, JSON validity, and runtime have been measured separately.
- [ ] Tests include all required subject edge cases.
- [ ] README requirements are complete and truthful.
- [ ] The repository has the required files and excludes the generated output directory.
- [ ] The project owner can explain the routing trie, decoding grammars, validation, and Decision B.

## 9. How the AI should work with the project owner

Use an iterative workflow:

1. Inspect the subject, current repository, `pyproject.toml`, and public SDK interface.
2. Identify gaps against this document.
3. Propose one small implementation block at a time.
4. Explain what the block does and why it is needed.
5. Implement or revise only that block unless a broader change is required.
6. Run the relevant test or check when tools are available.
7. Report actual results, including failures and untested claims.
8. Update the relevant design documentation when the implementation changes.
9. Do not claim completion until the final checklist has been checked.

**Non-negotiable priority:** assignment compliance and correctness come before speed optimizations, brevity, or convenience.
