from __future__ import annotations

import pytest

from writer_md.markdown import create_renderer, render


def test_renders_commonmark() -> None:
    assert render("# Hi") == "<h1>Hi</h1>\n"


def test_tables_are_enabled() -> None:
    text = "| a | b |\n| --- | --- |\n| 1 | 2 |\n"
    assert "<table>" in render(text)


def test_strikethrough_is_enabled() -> None:
    assert "<s>gone</s>" in render("~~gone~~")


def test_raw_html_passes_through_by_default() -> None:
    assert "<div>" in render("<div>hi</div>")


def test_html_can_be_disabled() -> None:
    renderer = create_renderer(html=False)
    assert "<div>" not in render("<div>hi</div>", renderer=renderer)


@pytest.mark.parametrize("comment", ["//", "// hidden", "//hidden", "  // hidden"])
def test_line_comments_are_omitted(comment: str) -> None:
    assert render(comment) == ""


def test_line_comments_interrupt_paragraphs() -> None:
    assert render("Before\n// hidden\n// another\nAfter") == "<p>Before</p>\n<p>After</p>\n"


def test_line_comments_work_with_custom_renderer() -> None:
    assert create_renderer(html=False).render("// **hidden**\n# Visible") == "<h1>Visible</h1>\n"


@pytest.mark.parametrize("fence", ["```", "~~~"])
def test_line_comments_in_fenced_code_are_preserved(fence: str) -> None:
    assert "// visible" in render(f"{fence}\n// visible\n{fence}")


def test_line_comments_in_indented_code_are_preserved() -> None:
    assert render("    // visible") == "<pre><code>// visible\n</code></pre>\n"


def test_inline_slashes_are_preserved() -> None:
    assert (
        render("Text // visible and `// code`")
        == "<p>Text // visible and <code>// code</code></p>\n"
    )
