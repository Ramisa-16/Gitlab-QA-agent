"""
Miscellaneous utility helpers.
"""

from __future__ import annotations

import re
from typing import Optional


def truncate(text: str, max_chars: int = 500) -> str:
    """Truncate a string and append ellipsis if needed."""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "…"


def slugify(text: str) -> str:
    """Convert a string to a safe filename slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    text = re.sub(r"^-+|-+$", "", text)
    return text


def estimate_tokens(text: str) -> int:
    """Very rough token estimate (1 token ≈ 4 chars)."""
    return len(text) // 4


def chunk_files(
    files: list[dict],
    max_tokens: int = 60_000,
    chars_per_token: int = 4,
) -> list[list[dict]]:
    """
    Split a list of {path, content} dicts into chunks that fit within a
    token budget. Useful for very large repos.
    """
    max_chars = max_tokens * chars_per_token
    chunks: list[list[dict]] = []
    current: list[dict] = []
    current_size = 0

    for f in files:
        size = len(f["path"]) + len(f["content"])
        if current and current_size + size > max_chars:
            chunks.append(current)
            current = []
            current_size = 0
        current.append(f)
        current_size += size

    if current:
        chunks.append(current)

    return chunks
