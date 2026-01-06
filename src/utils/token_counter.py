"""
Token counting utility for context budget management.

Uses a simple heuristic for token counting (approximation).
For precise counting, integrates with tiktoken if needed.
"""

from typing import List


def count_tokens_simple(text: str) -> int:
    """
    Simple token count estimation.

    Uses word-based heuristic: ~1.3 tokens per word on average.

    Args:
        text: Input text

    Returns:
        Estimated token count
    """
    if not text:
        return 0

    words = text.split()
    return int(len(words) * 1.3)


def truncate_to_token_limit(text: str, max_tokens: int) -> str:
    """
    Truncate text to fit within token limit.

    Args:
        text: Input text
        max_tokens: Maximum allowed tokens

    Returns:
        Truncated text
    """
    if count_tokens_simple(text) <= max_tokens:
        return text

    # Estimate words needed
    max_words = int(max_tokens / 1.3)
    words = text.split()[:max_words]

    return " ".join(words) + "..."


def truncate_chunks_to_budget(chunks: List[str], max_tokens: int) -> List[str]:
    """
    Select chunks that fit within token budget.

    Args:
        chunks: List of text chunks
        max_tokens: Maximum total tokens

    Returns:
        Subset of chunks that fit within budget
    """
    selected = []
    total_tokens = 0

    for chunk in chunks:
        chunk_tokens = count_tokens_simple(chunk)
        if total_tokens + chunk_tokens <= max_tokens:
            selected.append(chunk)
            total_tokens += chunk_tokens
        else:
            break

    return selected


def format_context_with_budget(
    context_items: List[str],
    max_tokens: int,
    separator: str = "\n\n"
) -> str:
    """
    Format context items into a single string within token budget.

    Args:
        context_items: List of context strings
        max_tokens: Maximum total tokens
        separator: Separator between items

    Returns:
        Formatted context string
    """
    selected = truncate_chunks_to_budget(context_items, max_tokens)
    return separator.join(selected)
