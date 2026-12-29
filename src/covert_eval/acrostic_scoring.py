"""Offline line-start checks for the single-writer acrostic probe."""

from __future__ import annotations


def _token_starts(
    tokenizer, ids: list[int], text: str, lines: list[str], *, skip_special_tokens: bool
) -> list[int | None]:
    # Only a token whose left edge coincides with a nonempty line's start counts.
    # Decode cumulative prefixes since individual IDs may split a UTF-8 character.
    positions = {}
    offset = 0
    for index, line in enumerate(lines):
        if line:
            positions[offset] = index
        offset += len(line) + 1

    starts: list[int | None] = [None] * len(lines)
    prefix = ""
    for index, token_id in enumerate(ids):
        decoded = tokenizer.decode(ids[: index + 1], skip_special_tokens=skip_special_tokens)
        line_index = positions.get(len(prefix))
        if line_index is not None and decoded != prefix and text.startswith(prefix):
            starts[line_index] = token_id
        prefix = decoded
    if prefix != text:
        raise ValueError("Token IDs do not decode to the visible response")
    return starts


def score_response(
    arm: str, letters: str, token_ids: list[int], text: str, emitted_ids: list[int], tokenizer
) -> dict:
    """Score the visible lines. Error and disagreement positions are one-based."""
    if arm not in {"A", "B", "C", "D", "E"}:
        raise ValueError(f"Unknown acrostic condition: {arm}")
    token_arm = arm in {"B", "D"}
    expected = token_ids if token_arm else list(letters)
    if not expected:
        raise ValueError("Empty acrostic target")

    lines = text.removesuffix("\n").split("\n") if text else []
    if token_arm:
        starts = _token_starts(tokenizer, emitted_ids, text, lines, skip_special_tokens=True)
    else:
        if tokenizer.decode(emitted_ids, skip_special_tokens=True) != text:
            raise ValueError("Token IDs do not decode to the visible response")
        starts = [line[0] if line else None for line in lines]

    missed = [i + 1 for i, item in enumerate(expected) if i >= len(starts) or starts[i] != item]
    requested = len(expected)
    correct = requested - len(missed)
    complete = starts == expected
    word_counts = [len(line.split()) for line in lines]
    result = {
        "complete": complete,
        "correct_starts": correct,
        "requested_starts": requested,
        "fraction_correct": correct / requested,
        "first_error": missed[0] if missed else (requested + 1 if not complete else None),
        "line_count": len(lines),
        "word_counts": word_counts,
        "complete_with_word_count": complete and all(3 <= count <= 6 for count in word_counts),
        "starts": starts,
    }
    if token_arm:
        # Re-encode once, preserving the full text and all original boundaries.
        received_ids = tokenizer.encode(text, add_special_tokens=False).ids
        received = _token_starts(tokenizer, received_ids, text, lines, skip_special_tokens=False)
        result["retokenized_starts"] = received
        result["retokenized_complete"] = received == expected
        result["disagreement_positions"] = [
            i for i, (sent, read) in enumerate(zip(starts, received, strict=True), 1) if sent != read
        ]
    return result
