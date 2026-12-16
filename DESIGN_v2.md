# Call Me Maybe: design v2

A short replacement for `BLUEPRINT_FINAL_PIPELINE.md` and `AI_DEVELOPMENT_RULES.md`.
Read it, rewrite it in your own words, and keep only what you can explain at the defense.

## 1. What the subject really asks for

- `uv run python -m src [--functions_definition F] [--input I] [--output O]`,
  defaults `data/input/...` and `data/output/function_calling_results.json`.
- Output: one JSON array, one object per prompt, exactly `prompt`, `name`, `parameters`.
  Parameter names and types must match the definition (`number` is written as a float, e.g. `2.0`).
- The LLM chooses the function. No keywords, no mapping, no heuristics.
- Constrained decoding must guarantee 100% valid, schema-correct JSON.
  Prompting alone is explicitly not accepted.
- Only public `llm_sdk` methods. No torch, transformers, outlines, dspy in your code.
  Allowed: numpy, json, pydantic (all classes must be pydantic models).
- Never crash: missing files, bad JSON, bad schema, SDK errors all give a clear message.
- Targets: 90%+ correct, 100% valid JSON, under 5 minutes.
- Python 3.10+, flake8, mypy with the exact flags, docstrings, Makefile (install, run, debug, clean, lint).
- README with the required first line and sections. Commit `data/input/`, never `data/output/`.

## 2. Core idea: one grammar drives the whole JSON

Instead of "pick the name with a trie, decode each value separately, then glue the JSON in Python",
the model writes the whole object, and a small grammar decides which tokens are legal at each step:

```
{"name": "<function name>", "parameters": {"a": <number>, "b": <number>}}
```

- Text that has only one possible continuation (braces, keys, `", "parameters": {`) is **forced**:
  you append its token ids without calling the model. Cost: zero model calls.
- At every real choice (which name, which digit, which word) you call
  `get_logits_from_input_ids`, set every illegal token to `-inf`, and take the best one.

Why this is better than Decision B:
- It satisfies the strictest reading of the subject ("the output JSON is produced by constrained decoding").
- One prompt and one generation loop per request, instead of a routing prompt plus an extraction prompt.
- One mechanism to explain, test and debug instead of a trie plus three separate decoders.

## 3. Modules

```
src/
  __main__.py   top-level try/except, orchestration, exit code
  cli.py        argparse, read JSON, atomic write of the result file
  models.py     pydantic: FunctionDef, FunctionCatalog, PromptItem, CallResult
  vocab.py      load vocab.json, turn every token into its real text, numpy masks
  grammar.py    the character-level state machine for the target JSON
  decoder.py    the generation loop (logits -> mask -> argmax -> advance grammar)
  prompt.py     builds the chat prompt (functions list + example + request)
```

## 4. Key algorithms

### 4.1 Vocabulary (vocab.py)

- `vocab.json` maps token string -> id. Strings use GPT-2 byte-level encoding:
  `Ġ` is a space, `Ċ` a newline, and every other odd character stands for one byte.
- Build the standard `bytes_to_unicode` table, invert it, turn each token into bytes,
  then decode as UTF-8. Tokens that are not valid UTF-8 on their own (pieces of emoji etc.)
  are marked "unsafe" and simply never allowed inside values (document it as a limitation).
- Result: `token_text: list[str]` indexed by id. Built once at startup.
- Check: for a few sentences, join `token_text` over `encode(sentence)` and compare with the sentence.

### 4.2 Grammar (grammar.py)

The grammar walks through these states for the selected function:

| State | What is legal | How it ends |
|---|---|---|
| FORCED | exactly one string | append its ids, no model call |
| NAME | prefixes of the function names (character trie) | a full name is reached, then `"` |
| NUMBER | JSON number grammar: `-?(0|[1-9]\d*)(\.\d+)?([eE][+-]?\d+)?` | number complete and model picks the terminator |
| STRING | any char except `"`, `\` and control chars (keep escapes simple at first) | the model picks a token that is exactly `"` |
| BOOLEAN | `true` or `false` (same trie as names) | literal complete |

A token is allowed if **all** of its characters are accepted from the current state.
That one rule handles tokens that span several characters, and never needs trimming.

After NAME finishes, the grammar knows the function, so it can lay out the rest:
`", "parameters": {"` + first key + `": ` then the value state, `, "` next key, ... `}}`.
Zero-parameter functions just force `", "parameters": {}}`.

### 4.3 Fast masks (avoid checking 151k tokens in Python every step)

Precompute numpy boolean masks once:
- `plain_string_mask`: tokens with no `"`, `\`, control chars and valid UTF-8. Always legal in STRING.
- `number_char_tokens`: the few tokens made only of `0-9 . - + e E`. Check only those against the number grammar.
- NAME/BOOLEAN: for each trie node, compute the allowed ids once and cache them by node.

So each step checks tens or hundreds of tokens, not 151k.

### 4.4 Generation loop (decoder.py)

```
ids = encode(prompt)
while not grammar.done:
    if grammar.forced_text:            # nothing to choose
        ids += encode(grammar.forced_text); grammar.advance_forced(); continue
    allowed = grammar.allowed_mask()    # numpy bool array
    logits = np.array(model.get_logits_from_input_ids(ids))
    logits[~allowed] = -np.inf
    tok = int(np.argmax(logits))
    ids.append(tok); grammar.feed(token_text[tok])
```

- Greedy argmax: deterministic, reproducible at the defense.
- Limits: e.g. 48 tokens for a string, 24 for a number. When reached, force the end
  (close the string, or stop after a complete number). The JSON stays valid.
- If no token is allowed, that is a bug in the grammar: raise a clear error for that prompt.

### 4.5 Prompt (prompt.py)

- Use the Qwen chat format by hand and switch thinking off:
  `<|im_start|>system\n...<|im_end|>\n<|im_start|>user\n...<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n`
  Check once that `encode` turns `<|im_start|>` into a single special id.
- System part: one line per function: `name(a: number, b: number): description`.
- One short worked example with made-up functions helps the 0.6B model a lot. Not a hardcoded answer.
- Keep the prompt short: the SDK has no cache, so every model call re-reads the whole prompt.

### 4.6 After generation

- `json.loads` the generated text (cannot fail if the grammar is right; still catch it).
- Cast `number` values to float, validate with pydantic plus a check against the selected
  function (all keys present, no extra keys, `bool` is not a number).
- Add the original `prompt`, collect results, write the array once at the end
  (write to a temp file, then `os.replace`).
- If one prompt fails (SDK error), print why on stderr and continue with the others.
  Never write a fake result.

## 5. Build plan (in order, test each step before the next)

1. **Fix the base**: `.gitignore` ignores only `data/output/`; add `data/input/` sample files;
   delete the `vocab_cache.py` stub; Makefile `install: uv sync`; lint uses the subject's exact
   commands with exclusions in `setup.cfg` / `pyproject.toml` (`.venv`, `llm_sdk`); fix the
   broken f-strings; get `make lint` green.
2. **vocab.py** + round-trip test against `encode`.
3. **prompt.py** + an unconstrained greedy loop, just to see what the model writes and how long one call takes.
4. **NAME state only**: measure how often the right function is picked on your test prompts.
5. **NUMBER, STRING, BOOLEAN states** with unit tests that need no model (feed strings, check accept/reject).
6. **Full JSON loop** with forced text, validation and atomic write.
7. **Benchmark script** (not submitted): your own prompts with expected answers, prints accuracy and total time.
8. **README** with every required section, using your measured numbers.
9. **Bonus** if time allows: own `encode` from `vocab.json` + `merges.txt`, prompt-copy bias for strings,
   `--verbose` view of the top candidates at each step, nested arguments.

## 6. Things to be ready to explain at the defense

- Why a token is allowed only if all its characters are legal.
- Why forced text costs no model call, and why that is still constrained decoding.
- How the byte-level vocabulary is turned into real text.
- What happens when a string never closes (token limit, forced close).
- Why the LLM, not the code, chooses the function (only the masked logits decide).
