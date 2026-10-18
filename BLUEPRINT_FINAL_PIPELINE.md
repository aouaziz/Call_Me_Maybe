# Blueprint — Final Function-Calling Pipeline

**Purpose:** This document defines the proposed implementation from project setup to final verification. It is a design specification, not source code. Each stage can be reviewed or changed independently.

**Source of truth:** `en.subject.md` is the authority for assignment requirements. This document also contains design recommendations. If a recommendation conflicts with the subject, follow the subject and record the reason for the change.

## 1. Goal and acceptance criteria

Build a Python program that converts each natural-language prompt into a function call using the function definitions supplied at runtime.

The program must:

- use the LLM to choose the function;
- use constrained decoding, not prompting alone, to restrict generated tokens;
- extract every required parameter with its declared type;
- produce one valid JSON array containing one result per input prompt;
- use the exact top-level result fields `prompt`, `name`, and `parameters`;
- work with changed prompts and function definitions, without hardcoded examples;
- handle invalid or missing inputs with clear errors;
- meet the assignment's target of 90% or greater function-and-argument accuracy;
- produce 100% valid JSON output for successful results; and
- process the test set in under five minutes on standard hardware.

The targets above must be measured. Do not claim that they are met until test results support the claim.

## 2. Final high-level flow

1. Start the command-line interface.
2. Resolve the input and output paths.
3. Read and validate the function definitions and test prompts.
4. Initialize the public LLM SDK interface.
5. Load and index the vocabulary once.
6. Build the function-name token trie and reusable decoding data.
7. For each prompt, build a routing context.
8. Select a function through LLM logits constrained by the function-name trie.
9. validate the selected function name against the loaded definitions.
10. Build a compact extraction context for the selected function.
11. Decode each required argument with a type-specific constrained decoder.
12. Assemble the result as a native Python object.
13. Validate the object against the output model and the selected function's dynamic schema.
14. Collect all successful results for the batch.
15. Serialize and safely write the output JSON file.
16. Run correctness, error-handling, lint, type-check, and performance tests.
17. Document the algorithm, design decisions, measured results, and limitations in the README.
18. Verify the submission layout and practice explaining or modifying the implementation.

## 3. Stage-by-stage process

### Stage 0 — Project setup and CLI

**Goal:** Make the project easy to install, run, test, and review.

**Process:**

- Use Python 3.10 or later.
- Use `uv` for the required environment and dependency workflow.
- Ensure the reviewer can run `uv sync` from the repository root.
- Provide the required `src` package entry point so the program runs with `uv run python -m src`.
- Support `--functions_definition`, `--input`, and `--output` options.
- Use the subject's default input and output locations when options are omitted.
- Add the required Makefile targets: `install`, `run`, `debug`, `clean`, and `lint`. Add `lint-strict` if practical.
- Add `.gitignore` entries for Python and tool caches.

**Expected result:** The command-line interface starts, resolves paths, and reports invalid arguments or setup failures clearly.

### Stage 1 — Load and validate input files

**Goal:** Reject invalid inputs before model inference begins.

**Inputs:**

- `functions_definition.json`
- `function_calling_tests.json`

**Process:**

1. Open each file with a context manager.
2. Catch file access and JSON parsing errors.
3. Validate parsed data with Pydantic models.
4. Validate each function's name, description, parameters, parameter types, and return definition according to the subject's format.
5. Validate each test item and its `prompt` string.
6. Reject duplicate function names because a selected name must identify one function unambiguously.
7. Reject or clearly report unsupported parameter types. The mandatory subject defines `number`, `string`, and `boolean` parameter types.
8. Do not hardcode the sample functions or expected answers.

**Expected result:** Validated function definitions and validated prompts, or a clear error with no unexpected crash.

### Stage 2 — Initialize the SDK and prepare reusable decoding data

**Goal:** Pay startup costs once and prepare accurate token constraints.

**Process:**

1. Use the provided `llm_sdk` public interface. Do not access its private methods or attributes.
2. Use `get_path_to_vocab_file()` to locate the vocabulary file.
3. Load and validate the vocabulary file once.
4. Build the reverse mapping from token IDs to their vocabulary representations.
5. Verify how token representations map to actual text. Do not assume a simple replacement of markers such as `Ġ` or `Ċ` is always sufficient.
6. Use the public `encode()` and optional `decode()` methods when allowed by the selected design. If pursuing the tokenizer bonus, implement and test the requested public behavior without using forbidden dependencies.
7. Build a trie from the actual token sequences of all valid function names, including the correct string boundary. Handle names that share prefixes.
8. Prepare reusable token indexes for numbers, string-safe contributions, escape-related states, Boolean literals, and relevant delimiters.
9. Keep static vocabulary information separate from state-dependent grammar checks.

**Important rule:** A reusable mask is not necessarily a complete grammar. The allowed token set must depend on the current decoding state.

**Expected result:** A vocabulary index, a function-name trie, and reusable type-decoding data that are ready for all prompts.

### Stage 3 — Build the routing context

**Goal:** Give the LLM enough information to identify the function that best matches the user's request.

**Process:**

1. Keep the original prompt unchanged.
2. Include the available function names and descriptions in the routing context.
3. Include parameter names and types when they help distinguish similar functions.
4. Do not replace the semantic decision with keyword matching, a hardcoded mapping, alphabetical order, binary search, or other deterministic routing heuristics.
5. Keep the catalog as compact as possible without removing information the model needs.

**Expected result:** A routing context that presents the request and the available choices.

### Stage 4 — Select the function with constrained LLM decoding

**Goal:** Make a model-driven selection while allowing only a valid function-name token sequence.

**Process:**

1. Start from the root of the function-name trie.
2. Inspect the valid child token IDs at the current trie node.
3. If there is exactly one valid child, append that token without a model call. There is no choice for the model to make at this point.
4. If there are multiple valid children, call the public `get_logits_from_input_ids()` method using the correct current token sequence.
5. Set all logits outside the valid child set to negative infinity.
6. Select the highest-scoring permitted token, append its token ID, and continue.
7. Stop only when a complete function name has been reached.
8. Preserve the actual selected token IDs as model context. Do not modify the visible text in a way that makes it disagree with the token sequence.
9. Verify that the completed name is an exact valid function name.

**Trie versus binary search:** Use a trie for constrained token-by-token function-name generation. A trie represents shared token prefixes and gives the permitted continuations at each position. Binary search is for finding an item in an ordered collection; it does not determine which function is semantically appropriate. Use a dictionary for a direct lookup of the selected function definition after the LLM has selected the name.

**Important distinction:** The trie guarantees a valid function name, not a semantically correct choice. Semantic accuracy must be measured separately.

**Expected result:** One valid selected function name.

### Stage 5 — Retrieve and validate the selected function

**Goal:** Get the exact schema that controls extraction.

**Process:**

- Look up the selected name in the validated definition index.
- Retrieve its description and full parameter schema.
- Stop this prompt with a controlled error if the name cannot be resolved.
- Do not silently replace an invalid name with a different function.

**Expected result:** The selected function definition and its declared parameters.

### Stage 6 — Build the extraction context

**Goal:** Give the model only the context needed to extract the selected function's arguments.

**Include:**

- the original user prompt;
- the selected function name and description;
- its parameter names and types;
- the parameter currently being extracted; and
- previously extracted values when they help interpret the remaining arguments.

**Process:**

- Remove the full routing catalog after selection.
- Keep the meaning of the request and the selected function's full relevant schema.
- Do not force a fixed context length if doing so removes necessary information.
- Measure whether context reduction improves total runtime without lowering accuracy.
- Because the documented SDK call receives input token IDs, provide the correct full sequence on every call. Do not assume that a persistent model cache exists unless the public SDK explicitly provides one.

**Expected result:** A compact but sufficient extraction context.

### Stage 7 — Decode each argument with a type-specific grammar

**Goal:** Extract the value and enforce the value type at every generation step.

Process parameters in a stable order based on the selected function definition. For each parameter, select the appropriate decoder.

#### 7A. Number decoder

Use a state machine that follows the JSON number grammar. Do not rely on a digit-only mask.

The decoder must handle:

- an optional leading minus sign;
- integer digits;
- fractional parts;
- exponent notation, if supported by the grammar; and
- a valid decision to end the value.

At each step, determine which tokens are legal in the current state. Mask all illegal tokens. Permit termination only after a complete number exists.

Reject incomplete or invalid forms such as a bare minus sign, an incomplete decimal, an invalid leading zero, or an incomplete exponent.

Do not restrict values to digits that literally appear in the user's prompt. Such a restriction could reject a valid extraction when a number is written as words or represented by different tokens. A prompt-derived logit bias can be an optional experiment, but it must not replace the grammar or guarantee claims.

#### 7B. String decoder

Use a state machine for JSON strings. Track whether the decoder is inside a string and whether it is processing an escape sequence.

Support ordinary text, empty strings, escaped quotation marks, backslashes, permitted escape sequences, special characters, and Unicode.

A closing quotation mark is valid even if the string is empty. An escaped quotation mark is content, not a terminator.

Evaluate the complete text contribution of a candidate token. Never select a token that crosses a boundary and then trim its trailing characters while retaining the original token ID in the model context. That would make the decoded text and actual token sequence inconsistent.

Permit a token only if its entire contribution is legal in the current decoding state. If a vocabulary token crosses a structural boundary and cannot be handled consistently, mask it.

#### 7C. Boolean decoder

The valid JSON literals are `true` and `false`.

Do not assume that either literal always corresponds to one token ID. If a literal takes multiple tokens, use a small trie or equivalent state machine for its valid continuations.

At branching states, apply the model's logits to the permitted continuations. At single-child states, append the only valid continuation. Complete the literal before advancing to the next parameter.

#### 7D. Move to the next parameter

After a value is complete, record it as a typed Python value. Advance to the next parameter using the selected schema.

Retain prior values in the context only when they help interpret later arguments. Do not let one argument consume the next argument.

If the function has no parameters, skip value generation and use an empty parameter object.

#### 7E. Limits and failures

Set a reasonable maximum number of generated tokens per value to prevent an endless loop. Make the limit configurable where useful.

If no valid token remains, treat it as a decoder, vocabulary, or state error. Do not remove the constraints to force a result.

A retry can be used for recoverable model errors, but it must keep the same schema constraints. Use a finite retry policy. If decoding still fails, report a clear error and do not save an invalid result.

**Expected result:** A value for every required parameter, decoded under the parameter's type constraints.

### Stage 8 — Assemble the result in Python (Decision B)

**Goal:** Use Python for deterministic output structure while keeping function selection and argument extraction model-driven and constrained.

**Process:**

- Build a native Python object containing exactly `prompt`, `name`, and `parameters`.
- Store the original prompt unchanged.
- Store the exact selected function name.
- Store the extracted argument values as native Python values, not as unparsed JSON fragments.
- Let the standard JSON library handle quotes, backslashes, newlines, and other serialization details.

Python should not invent or repair argument values. Post-processing must not replace incorrect semantic output with a guessed answer.

**Compliance caveat:** The subject requires constrained decoding and schema-compliant JSON, but it does not explicitly state whether every punctuation token must be generated by the LLM. Python-side assembly is a defensible design when the LLM's decisions and values are constrained. If a reviewer interprets the subject as requiring token-by-token constrained generation of the complete JSON document, the stricter alternative is to apply the grammar to the entire output sequence. Document the choice and be prepared to explain it.

**Expected result:** A native Python object with the required three fields.

### Stage 9 — Validate against both the output model and the selected schema

**Goal:** Check both the fixed output structure and the selected function's dynamic requirements.

**Validation layer 1 — Common result model:**

- exactly the required top-level fields;
- correct top-level types;
- no extra fields.

**Validation layer 2 — Selected function schema:**

- selected name exists in the loaded definitions;
- every required argument is present;
- no extra argument is present;
- names match exactly;
- values have the required types.

Account for Python type behavior. In particular, a Boolean must not be accepted as a number merely because `bool` is a subclass of `int`. Reject non-finite numeric values that cannot be represented as valid JSON numbers.

Do not assume a single generic Pydantic model proves that parameter names and types match every runtime function definition. Perform a separate dynamic-schema check.

If validation fails, do not mark the result as successful and do not write it as a valid function call.

**Expected result:** A validated function-call result.

### Stage 10 — Serialize and write the result file

**Goal:** Write the batch output in the exact required format.

**Process:**

1. Collect the validated results in input order.
2. Serialize them as a JSON array with the standard JSON library.
3. Ensure each result contains exactly the three required keys.
4. Write through a context manager.
5. Use the custom output path when supplied; otherwise use `data/output/function_calling_results.json`.
6. Avoid comments, trailing commas, prose, or debug output in the JSON file.
7. Prefer a safe write strategy: write and validate a temporary file, then replace the target after the complete batch is valid. Do not leave a truncated file if writing fails.
8. Keep console diagnostics separate from the JSON file.

**Batch failure policy:** Define the behavior clearly. A failed prompt must not be represented as a fake valid function call. For a strict batch output, either fail the batch before replacing the prior complete file, or use an explicitly documented error report outside the required result format. Do not add extra keys to successful result objects.

**Expected result:** A valid JSON array at the required path.

### Stage 11 — Test accuracy, correctness, and performance

**Goal:** Prove that the implementation meets the subject's targets.

Maintain separate metrics for:

- semantic accuracy: correct function and argument values;
- structural validity: valid JSON and exact schema;
- reliability: graceful behavior under invalid inputs and decoding failures; and
- performance: elapsed time and model-call/token costs.

Test at least:

- function names with shared token prefixes;
- similar or ambiguous function descriptions;
- changed function catalogs;
- zero-, one-, and multi-parameter functions;
- positive, negative, decimal, large, and zero numbers;
- empty strings, quotes, backslashes, Unicode, and special characters;
- both Boolean values;
- wrong types and extra or missing parameters;
- missing files and malformed JSON;
- a token that contains more than one character or crosses a structural boundary;
- a decoding loop with no valid token or one that reaches its token limit; and
- a complete batch that approaches the five-minute target.

Track model forward calls, total input tokens processed, routing time, extraction time, and total batch time. Model-call count alone is not a sufficient performance measure because each call can process a different amount of context.

Compare measurements before and after each optimization. Do not state a fixed speed improvement unless the benchmark supports it.

### Stage 12 — Documentation and final submission check

Complete the README in English. It must contain the required first-line curriculum statement and the required sections. Explain the algorithm, design decisions, performance analysis, challenges, tests, and example usage.

Include the resources used and describe how AI assisted with specific tasks. Do not claim tests or performance results that were not measured.

Verify the submission tree contains the required project files and does not contain the generated output directory. Confirm that `uv sync`, the required CLI command, lint, and mypy checks work from a clean setup.

Finally, practise explaining the trie, constrained decoding, each type grammar, validation, and Decision B. Be ready to make a small change during peer review.

## 4. Recommended module boundaries

Use a small number of modules with clear responsibilities. Names can be changed if the final design remains simple and compliant.

| Module | Responsibility |
|---|---|
| `src/__main__.py` | CLI, path resolution, top-level error handling, orchestration, and output. |
| `src/models.py` | Pydantic models for input definitions, prompts, configuration, and output structure. |
| `src/vocab_cache.py` | Vocabulary loading, verified token data, reusable masks, and the function-name trie. |
| `src/decoder.py` | LLM-driven constrained routing and type-specific value decoding. |
| `tests/` | Unit and integration tests; tests are for development and need not be submitted unless desired. |

This is a recommendation, not a required file layout. Keep the number of modules small enough to understand and demonstrate. Respect the subject's Pydantic rule for validation in every class-based design.

## 5. Decisions to keep explicit

### Trie versus binary search

- Use a token trie to represent valid function-name prefixes.
- Use the model logits at trie branches to make the semantic choice.
- Fast-forward through a single valid child only when there is no choice.
- Use a dictionary for the exact post-selection schema lookup.
- Do not use binary search or alphabetical order to decide the function.

### Python-side assembly versus full JSON token generation

The chosen design is Python-side assembly after constrained function selection and argument extraction. It reduces generation of deterministic punctuation. It must not be used as an excuse to skip constrained decoding for the LLM-generated decisions or values.

Because the subject does not explicitly settle this implementation detail, document the decision and retain the option to use whole-output constrained decoding if the reviewer requires the strictest literal interpretation.

### Deterministic scaffolding

Python may insert fixed keys, separators, and braces in the assembled object. It must not select the function or guess argument values.

### Prompt-derived token restrictions

Do not use a whitelist containing only tokens found in the user prompt as a correctness guarantee. It can reject legitimate values and transformations. Treat prompt-token bias as an experiment only, measure its effect, and never let it override the valid type grammar.

### Performance claims

The estimate of fewer model calls is a hypothesis until measured. Benchmark real prompts, real token sequences, and the actual SDK behavior.

## 6. Completion checklist

- [ ] The required CLI works with default and custom paths.
- [ ] Input files are validated and errors are clear.
- [ ] The model is the source of the function-selection decision.
- [ ] Invalid function-name tokens are masked at each decoding step.
- [ ] Trie fast-forwarding occurs only at single-child nodes.
- [ ] The number decoder has explicit state and termination rules.
- [ ] The string decoder correctly handles escapes and token boundaries.
- [ ] The Boolean decoder does not assume one token per literal.
- [ ] No decoding loop runs without a defined token limit.
- [ ] The result is assembled with exactly the required fields.
- [ ] The selected function's dynamic schema is validated.
- [ ] JSON is serialized and written safely.
- [ ] Tests cover the subject's stated edge cases.
- [ ] Accuracy, JSON validity, and runtime are measured separately.
- [ ] The Makefile, `.gitignore`, README, `pyproject.toml`, and `uv.lock` are present.
- [ ] A clean `uv sync` and the required run command succeed.
- [ ] The generated output directory is not committed.
- [ ] The author can explain each component and make a small change without relying on AI.
