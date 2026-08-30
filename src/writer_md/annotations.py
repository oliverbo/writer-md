from __future__ import annotations

import re

_ANNOTATION_HASH_RE = re.compile(
    r"^[ \t]*(?:\\:|[^:\r\n])+[ \t]*:[ \t]*"
    r"\d+(?:,\d+)?[ \t]+SHA-256[ \t]+[0-9A-Fa-f]{20,64}[ \t]*$"
)


def strip_annotations(text: str) -> str:
    """Remove a trailing iA Writer Markdown Annotations block, if present.

    iA Writer appends annotations as a `---`-fenced block ending in a lone
    `...` line, with a hash line proving the annotated ranges match the
    document (`<label>: <range> SHA-256 <hash>` -- the label is whatever
    iA Writer's locale calls "Annotations", so it isn't checked literally).
    Only a block matching that exact shape is stripped; a trailing `---`
    that's just a genuine horizontal rule is left alone.
    """
    lines = text.splitlines(keepends=True)
    if not lines or lines[-1].strip() != "...":
        return text

    for index in range(len(lines) - 2, -1, -1):
        if lines[index].strip() != "---":
            continue
        hash_annotation = lines[index + 1].rstrip("\r\n")
        if _ANNOTATION_HASH_RE.fullmatch(hash_annotation):
            return "".join(lines[:index])
    return text
