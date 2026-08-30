from __future__ import annotations

from typing import Any

import yaml

from writer_md.errors import WriterMdError

FENCE = "---"


def split_front_matter(
    text: str,
    *,
    source: object = "<markdown>",
    required: bool = False,
) -> tuple[dict[str, Any], str]:
    """Split raw Markdown text into (front matter dict, body).

    If `required` is False (the default) and the text has no leading `---`
    fence, returns `({}, text)` unchanged -- useful when front matter is
    optional decoration. If `required` is True, a missing fence raises
    `WriterMdError` instead, for callers that treat front matter fields as
    mandatory.

    `source` is only used to identify the document in error messages.
    """
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != FENCE:
        if required:
            raise WriterMdError(f"{source}: missing YAML front matter (no leading '---')")
        return {}, text

    closing = next(
        (index for index in range(1, len(lines)) if lines[index].strip() == FENCE),
        None,
    )
    if closing is None:
        raise WriterMdError(f"{source}: front matter is never closed with '---'")

    raw = "".join(lines[1:closing])
    body = "".join(lines[closing + 1 :]).lstrip("\n")

    try:
        parsed = yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        raise WriterMdError(f"{source}: front matter is not valid YAML: {exc}") from exc

    if parsed is None:
        parsed = {}
    if not isinstance(parsed, dict):
        raise WriterMdError(
            f"{source}: front matter must be a mapping, got {type(parsed).__name__}"
        )

    return {str(key): value for key, value in parsed.items()}, body
