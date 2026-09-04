"""iA Writer content block expansion.

A content block is a bare file reference on its own line (`photo.jpg`,
`/notes.md`, `data.csv`, optionally followed by a caption or a metadata
block). iA Writer replaces it with the referenced file's content: images
become `![]()` markdown, CSVs become tables, other recognized text files
are recursively expanded and variable-substituted, and everything else
becomes a fenced code block.
"""

from __future__ import annotations

import csv
import re
from collections.abc import Mapping
from html import escape
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

import yaml

from writer_md.annotations import strip_annotations
from writer_md.errors import WriterMdError
from writer_md.frontmatter import split_front_matter
from writer_md.metadata import normalize_metadata
from writer_md.variables import substitute_variables

IMAGE_EXTENSIONS = {".gif", ".jpeg", ".jpg", ".png", ".svg", ".webp"}
TEXT_EXTENSIONS = {".md", ".markdown", ".txt", ".text"}

_CONTENT_BLOCK_RE = re.compile(
    r"^(?P<explicit>/)?(?P<path>.+?\.[A-Za-z0-9]+)"
    r"(?:\s+(?:\"(?P<double>[^\"]*)\"|'(?P<single>[^']*)'|\((?P<paren>[^)]*)\)))?\s*$"
)
_METADATA_LINE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9 _-]*\s*:")
_IMAGE_RE = re.compile(
    r"!\[(?P<alt>(?:\\.|[^\]\\])*)\]\("
    r"(?P<destination><[^>]+>|[^\s)]+)"
    r"(?:\s+(?:\"(?P<double>[^\"]*)\"|'(?P<single>[^']*)'|\((?P<paren>[^)]*)\)))?\)"
)
_FENCE_RE = re.compile(r"^ {0,3}(?P<marker>`{3,}|~{3,})")


def expand_content_blocks(
    text: str,
    *,
    current_file: Path,
    root: Path,
    metadata: Mapping[str, Any] | None = None,
    stack: tuple[Path, ...] = (),
) -> str:
    """Expand every content block reference in `text`.

    `current_file` is the file `text` came from (used to resolve relative
    paths); `root` bounds how far a reference may reach -- nothing may
    resolve outside it. `metadata` seeds `[%var]` substitution and is
    merged with each included file's own front matter. `stack` tracks the
    inclusion chain to detect recursion; pass `(current_file,)` on the
    first call.

    `root` need not be absolute or symlink-free -- it's resolved here so
    that every boundary check below compares like with like, regardless
    of whether the caller passed a relative path (e.g. a site root of
    `.`).
    """
    root = root.resolve()
    normalized_metadata = normalize_metadata(metadata or {})
    lines = text.splitlines()
    output: list[str] = []
    index = 0
    fence: tuple[str, int] | None = None

    while index < len(lines):
        marker = _FENCE_RE.match(lines[index])
        if marker:
            value = marker.group("marker")
            if fence is None:
                fence = (value[0], len(value))
            elif value[0] == fence[0] and len(value) >= fence[1]:
                fence = None
            output.append(lines[index])
            index += 1
            continue
        if fence is not None:
            output.append(lines[index])
            index += 1
            continue

        match = _CONTENT_BLOCK_RE.match(lines[index])
        if not match:
            output.append(_rebase_image_destinations(lines[index], current_file, root))
            index += 1
            continue

        relative = Path(unquote(match.group("path").strip()))
        if not match.group("explicit") and not (current_file.parent / relative).is_file():
            output.append(_rebase_image_destinations(lines[index], current_file, root))
            index += 1
            continue

        block_metadata, next_index = _consume_block_metadata(lines, index + 1, current_file)
        normalized_block_metadata = normalize_metadata(block_metadata)
        merged_metadata = {**normalized_metadata, **normalized_block_metadata}
        block_path = _safe_child_path(current_file.parent, relative, root)
        caption = (
            str(normalized_block_metadata.get("caption", "")).strip()
            or match.group("double")
            or match.group("single")
            or match.group("paren")
            or ""
        )
        alt = str(normalized_block_metadata.get("alt", "")).strip() or caption
        output.append(
            _render_content_block(
                block_path,
                alt=alt,
                caption=caption,
                root=root,
                metadata=merged_metadata,
                stack=stack,
            )
        )
        index = next_index

    return "\n".join(output)


def _consume_block_metadata(
    lines: list[str], index: int, source: Path
) -> tuple[dict[str, Any], int]:
    if index >= len(lines):
        return {}, index

    if lines[index].strip() == "---":
        closing = next(
            (
                position
                for position in range(index + 1, len(lines))
                if lines[position].strip() == "---"
            ),
            None,
        )
        if closing is None:
            raise WriterMdError(f"Unclosed content block metadata in {source}")
        raw = "\n".join(lines[index + 1 : closing])
        return _load_block_metadata(raw, source), closing + 1

    end = index
    while end < len(lines) and _METADATA_LINE_RE.match(lines[end]):
        end += 1
    if end == index:
        return {}, index
    raw = "\n".join(lines[index:end])
    return _load_block_metadata(raw, source), end


def _load_block_metadata(raw: str, source: Path) -> dict[str, Any]:
    try:
        parsed = yaml.safe_load(raw) or {}
    except yaml.YAMLError as exc:
        raise WriterMdError(f"Invalid content block metadata in {source}: {exc}") from exc
    if not isinstance(parsed, dict):
        raise WriterMdError(f"Content block metadata in {source} must be a mapping")
    return {str(key): value for key, value in parsed.items()}


def _safe_child_path(base: Path, relative: Path, root: Path) -> Path:
    if relative.is_absolute():
        raise WriterMdError(f"Absolute referenced paths are not allowed: {relative}")
    path = (base / relative).resolve()
    try:
        path.relative_to(root)
    except ValueError as exc:
        raise WriterMdError(f"Referenced file escapes the document folder: {relative}") from exc
    if not path.is_file():
        raise WriterMdError(f"Referenced file does not exist: {relative}")
    return path


def _render_content_block(
    path: Path,
    *,
    alt: str,
    caption: str,
    root: Path,
    metadata: Mapping[str, Any],
    stack: tuple[Path, ...],
) -> str:
    suffix = path.suffix.lower()
    if suffix in IMAGE_EXTENSIONS:
        relative = path.relative_to(root).as_posix()
        destination = f"<{relative}>" if " " in relative else relative
        escaped_alt = alt.replace("\\", "\\\\").replace("]", "\\]")
        if caption:
            escaped_caption = escape(caption, quote=True)
            return f'![{escaped_alt}]({destination} "{escaped_caption}")'
        return f"![{escaped_alt}]({destination})"

    if path in stack:
        chain = " -> ".join(item.name for item in (*stack, path))
        raise WriterMdError(f"Recursive content block detected: {chain}")

    if suffix == ".csv":
        return _csv_to_markdown(path)

    try:
        content = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise WriterMdError(f"Content block is not UTF-8 text: {path}") from exc

    if suffix in TEXT_EXTENSIONS:
        content = strip_annotations(content)
        included_metadata, included_body = split_front_matter(content, source=path)
        merged = {**normalize_metadata(included_metadata), **normalize_metadata(metadata)}
        expanded = expand_content_blocks(
            included_body,
            current_file=path,
            root=root,
            metadata=merged,
            stack=(*stack, path),
        )
        return substitute_variables(expanded, merged)

    language = suffix.removeprefix(".") or "text"
    return f"```{language}\n{content.rstrip()}\n```"


def _csv_to_markdown(path: Path) -> str:
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    if not rows:
        return ""
    width = max(len(row) for row in rows)
    padded = [row + [""] * (width - len(row)) for row in rows]

    def cell(value: str) -> str:
        return value.replace("|", "\\|").replace("\n", " ").strip()

    header = "| " + " | ".join(cell(value) for value in padded[0]) + " |"
    divider = "| " + " | ".join("---" for _ in range(width)) + " |"
    body = ["| " + " | ".join(cell(value) for value in row) + " |" for row in padded[1:]]
    return "\n".join([header, divider, *body])


def _rebase_image_destinations(line: str, source: Path, root: Path) -> str:
    def replace(match: re.Match[str]) -> str:
        raw_destination = match.group("destination")
        destination = (
            raw_destination[1:-1] if raw_destination.startswith("<") else raw_destination
        )
        parsed = urlparse(destination)
        if parsed.scheme or destination.startswith("//"):
            return match.group(0)
        try:
            path = _safe_child_path(source.parent, Path(unquote(destination)), root)
        except WriterMdError:
            # Not every `![]()` destination in a document is a local file
            # relative to this one -- it may be resolved another way by
            # the consuming application (e.g. a site-wide asset lookup).
            # Only an explicit content block (handled above, not here) is
            # a firm enough signal of intent to treat resolution failure
            # as an error.
            return match.group(0)
        rebased = path.relative_to(root).as_posix()
        replacement = f"<{rebased}>" if " " in rebased else rebased
        return match.group(0).replace(raw_destination, replacement, 1)

    return _IMAGE_RE.sub(replace, line)
