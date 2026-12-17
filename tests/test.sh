#!/usr/bin/env bash
# Run from project root: bash tests/test_step1.sh

TMP_DIR="/tmp/cmm_test_$$"
mkdir -p "$TMP_DIR"

PASS=0
FAIL=0

expect_fail() {
    local desc="$1"
    shift
    # Run command, silence output, check exit code
    if "$@" >/dev/null 2>&1; then
        echo "❌ FAIL (Expected exit 1, got 0): $desc"
        ((FAIL++))
    else
        echo "✅ PASS (Caught error cleanly): $desc"
        ((PASS++))
    fi
}

expect_pass() {
    local desc="$1"
    shift
    if "$@" >/dev/null 2>&1; then
        echo "✅ PASS: $desc"
        ((PASS++))
    else
        echo "❌ FAIL (Expected exit 0, got 1): $desc"
        ((FAIL++))
    fi
}

echo "=== Running Step 1 Comprehensive Validation Suite ==="

# ---------------------------------------------------------
# CATEGORY 1: FILESYSTEM & IO ERRORS
# ---------------------------------------------------------
expect_pass "T01: Valid default files (Happy Path)" uv run python -m src

expect_fail "T02: Missing functions file" uv run python -m src --functions_definition "$TMP_DIR/nope.json"
expect_fail "T03: Missing input file" uv run python -m src --input "$TMP_DIR/nope.json"
expect_fail "T04: Unwritable output path" uv run python -m src --output /root/out.json
expect_fail "T17: Binary file as input (/bin/ls)" uv run python -m src --input /bin/ls
expect_fail "T18: Directory passed as input" uv run python -m src --input data/
expect_fail "T28: Empty string passed as file path" uv run python -m src --input ""

# ---------------------------------------------------------
# CATEGORY 2: RAW JSON ERRORS
# ---------------------------------------------------------
echo "{bad json" > "$TMP_DIR/corrupt.json"
expect_fail "T05: Corrupt JSON syntax" uv run python -m src --input "$TMP_DIR/corrupt.json"

touch "$TMP_DIR/empty.json"
expect_fail "T06: Completely empty file (0 bytes)" uv run python -m src --input "$TMP_DIR/empty.json"

echo '[{"prompt": NaN}]' > "$TMP_DIR/nan.json"
expect_fail "T26: JSON with NaN values" uv run python -m src --input "$TMP_DIR/nan.json"

# ---------------------------------------------------------
# CATEGORY 3: SCHEMA & TYPE COERCION
# ---------------------------------------------------------
echo '{}' > "$TMP_DIR/dict_root.json"
expect_fail "T07: Root JSON is dict instead of list" uv run python -m src --input "$TMP_DIR/dict_root.json"

echo '[]' > "$TMP_DIR/empty_list.json"
expect_fail "T13 & T15: Empty list []" uv run python -m src --input "$TMP_DIR/empty_list.json"

cat << 'EOF' > "$TMP_DIR/missing_keys.json"
[{"name": "fn", "parameters": {}, "returns": {"type": "string"}}]
EOF
expect_fail "T08: Missing required keys (description)" uv run python -m src --functions_definition "$TMP_DIR/missing_keys.json"

cat << 'EOF' > "$TMP_DIR/bad_type.json"
[{"name": "fn", "description": "desc", "parameters": {"x": {"type": "array"}}, "returns": {"type": "string"}}]
EOF
expect_fail "T09: Invalid parameter type 'array'" uv run python -m src --functions_definition "$TMP_DIR/bad_type.json"

echo '[{"prompt": 12345}]' > "$TMP_DIR/int_prompt.json"
expect_fail "T22: Integer instead of string prompt" uv run python -m src --input "$TMP_DIR/int_prompt.json"

echo '[{"prompt": "Hello", "unexpected_field": 123}]' > "$TMP_DIR/extra_field.json"
expect_fail "T21: Extra unknown field in JSON" uv run python -m src --input "$TMP_DIR/extra_field.json"

echo '[null]' > "$TMP_DIR/null.json"
expect_fail "T23: Explicit null value" uv run python -m src --input "$TMP_DIR/null.json"

# ---------------------------------------------------------
# CATEGORY 4: DOMAIN LOGIC & CONSTRAINTS
# ---------------------------------------------------------
cat << 'EOF' > "$TMP_DIR/dup_fn.json"
[
  {"name": "fn", "description": "d1", "parameters": {}, "returns": {"type": "string"}},
  {"name": "fn", "description": "d2", "parameters": {}, "returns": {"type": "string"}}
]
EOF
expect_fail "T10: Duplicate function names" uv run python -m src --functions_definition "$TMP_DIR/dup_fn.json"

cat << 'EOF' > "$TMP_DIR/bad_identifier.json"
[{"name": "123_bad", "description": "desc", "parameters": {}, "returns": {"type": "string"}}]
EOF
expect_pass "T11: Non-identifier function name is accepted" uv run python -m src --functions_definition "$TMP_DIR/bad_identifier.json"

cat << 'EOF' > "$TMP_DIR/keyword_fn.json"
[{"name": "return", "description": "desc", "parameters": {}, "returns": {"type": "string"}}]
EOF
expect_pass "T20: Python keyword as function name is accepted" uv run python -m src --functions_definition "$TMP_DIR/keyword_fn.json"

cat << 'EOF' > "$TMP_DIR/bad_param_name.json"
[{"name": "fn", "description": "desc", "parameters": {"bad-param": {"type": "string"}}, "returns": {"type": "string"}}]
EOF
expect_pass "T24: Non-identifier parameter key is accepted" uv run python -m src --functions_definition "$TMP_DIR/bad_param_name.json"

echo '[{"prompt": "   "}]' > "$TMP_DIR/empty_prompt.json"
expect_fail "T14: Whitespace-only prompt" uv run python -m src --input "$TMP_DIR/empty_prompt.json"

# ---------------------------------------------------------
# CATEGORY 5: CLI & LINTERS
# ---------------------------------------------------------
expect_fail "T27: Unknown CLI flag" uv run python -m src --not_a_real_flag

expect_pass "T16a: make lint" make lint
expect_pass "T16b: make lint-strict" make lint-strict

# ---------------------------------------------------------
# CLEANUP
# ---------------------------------------------------------
rm -rf "$TMP_DIR"
echo "======================================================="
echo "Results: $PASS passed, $FAIL failed"

if [ $FAIL -gt 0 ]; then
    exit 1
fi