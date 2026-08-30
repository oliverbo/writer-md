from __future__ import annotations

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
