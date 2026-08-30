from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from writer_md.metadata import normalize_metadata

_VARIABLE_RE = re.compile(r"\[%([A-Za-z][A-Za-z0-9 _-]*)\]")


def substitute_variables(text: str, metadata: Mapping[str, Any]) -> str:
    """Replace `[%key]` placeholders with values from `metadata`.

    Keys match case-insensitively against normalized metadata keys. A
    placeholder with no matching key is left as-is rather than blanked, so a
    typo'd variable stays visible instead of silently disappearing.
    """
    normalized = normalize_metadata(metadata)

    def replace(match: re.Match[str]) -> str:
        key = match.group(1).strip().lower()
        value = normalized.get(key)
        if value is None:
            return match.group(0)
        if isinstance(value, list):
            return ", ".join(str(item) for item in value)
        return str(value)

    return _VARIABLE_RE.sub(replace, text)
