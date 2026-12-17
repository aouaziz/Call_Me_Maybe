"""vocab turn each token id into real text """

import json
import time

from llm_sdk import Small_LLM_Model

def get_token(model: Small_LLM_Model) -> tuple[list[str], list[int]]:
    """Decode every token ID of the vocab into its real text.

    Returns (texts, unsafe_ids): texts[i] is the decoded text of token ID i
    (empty string for unused IDs). unsafe_ids lists the IDs whose decoded
    text contains the replacement character, meaning the token is only a
    partial UTF-8 sequence; their slot in texts stays empty.
    """
    vocab_file_path = model.get_path_to_vocab_file()
    with open(vocab_file_path, "r", encoding="utf-8") as file:
        tokens: dict[str, int] = json.load(file)

    max_id = max(tokens.values(), default=-1)
    data: list[str] = [""] * (max_id + 1)
    unsafe_ids: list[int] = []

    start_time = time.perf_counter()
    for token_id in tokens.values():
        text = model.decode([token_id])
        if "\ufffd" in text:
            unsafe_ids.append(token_id)
        else:
            data[token_id] = text

    total_time = time.perf_counter() - start_time
    print(
        f"decoded {len(tokens)} tokens in {total_time:.2f}s, "
        f"{len(unsafe_ids)} unsafe"
    )
    return data, unsafe_ids


