from __future__ import annotations

from markdown_it import MarkdownIt
from markdown_it.rules_block import StateBlock

DEFAULT_RULES: tuple[str, ...] = ("table", "strikethrough")


def _line_comment(state: StateBlock, start: int, end: int, silent: bool) -> bool:
    """Consume a // comment without producing output, while preserving code."""
    if state.is_code_block(start):
        return False
    position = state.bMarks[start] + state.tShift[start]
    if not state.src.startswith("//", position):
        return False
    if not silent:
        state.line = start + 1
    return True


def create_renderer(*, html: bool = True, rules: tuple[str, ...] = DEFAULT_RULES) -> MarkdownIt:
    """Build a MarkdownIt engine configured for iA Writer's Markdown flavor."""
    renderer = MarkdownIt("commonmark", {"html": html}).enable(list(rules))
    renderer.block.ruler.before(
        "paragraph", "line_comment", _line_comment, {"alt": ["paragraph", "reference"]}
    )
    return renderer


def render(text: str, *, renderer: MarkdownIt | None = None) -> str:
    return (renderer or create_renderer()).render(text)
