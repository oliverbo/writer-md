from __future__ import annotations

from markdown_it import MarkdownIt

DEFAULT_RULES: tuple[str, ...] = ("table", "strikethrough")


def create_renderer(*, html: bool = True, rules: tuple[str, ...] = DEFAULT_RULES) -> MarkdownIt:
    """Build a MarkdownIt engine configured for iA Writer's Markdown flavor."""
    return MarkdownIt("commonmark", {"html": html}).enable(list(rules))


def render(text: str, *, renderer: MarkdownIt | None = None) -> str:
    return (renderer or create_renderer()).render(text)
