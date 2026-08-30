from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from writer_md.errors import WriterMdError


def normalize_metadata(metadata: Mapping[str, Any]) -> dict[str, Any]:
    """Lowercase and strip metadata keys for case-insensitive lookup."""
    return {str(key).strip().lower(): value for key, value in metadata.items()}


def metadata_list(metadata: Mapping[str, Any], key: str) -> list[str]:
    """Read a metadata value as a list of strings.

    Accepts either a scalar (treated as a single-item list) or a list of
    scalars; raises if any item is itself a mapping or list.
    """
    normalized = normalize_metadata(metadata)
    value = normalized.get(key)
    if value is None:
        return []
    values = value if isinstance(value, list) else [value]
    if any(isinstance(item, (dict, list)) for item in values):
        raise WriterMdError(f"Front matter {key!r} must be a string or list of strings")
    return [str(item).strip() for item in values if str(item).strip()]
