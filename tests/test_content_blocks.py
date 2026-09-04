from __future__ import annotations

from pathlib import Path

import pytest

from writer_md.content_blocks import expand_content_blocks
from writer_md.errors import WriterMdError


def expand(body: str, source: Path, root: Path) -> str:
    return expand_content_blocks(body, current_file=source, root=root, stack=(source,))


def test_expands_a_text_block_with_variable_substitution(tmp_path: Path) -> None:
    (tmp_path / "section.md").write_text("Hello, [%audience]!", encoding="utf-8")
    source = tmp_path / "post.md"
    body = "/section.md\nAudience: friends\n"
    source.write_text(body, encoding="utf-8")

    assert "Hello, friends!" in expand(body, source, tmp_path)


def test_expands_a_csv_block_into_a_table(tmp_path: Path) -> None:
    (tmp_path / "scores.csv").write_text("Name,Score\nAda,10\n", encoding="utf-8")
    source = tmp_path / "post.md"
    body = "/scores.csv\n"
    source.write_text(body, encoding="utf-8")

    result = expand(body, source, tmp_path)
    assert "| Name | Score |" in result
    assert "| Ada | 10 |" in result


def test_image_block_becomes_markdown_image_syntax(tmp_path: Path) -> None:
    (tmp_path / "cover photo.png").write_bytes(b"cover")
    source = tmp_path / "post.md"
    body = '/cover photo.png "A caption"\n'
    source.write_text(body, encoding="utf-8")

    assert expand(body, source, tmp_path) == '![A caption](<cover photo.png> "A caption")'


def test_unrecognized_extension_becomes_a_fenced_code_block(tmp_path: Path) -> None:
    (tmp_path / "example.py").write_text("print('hello')\n", encoding="utf-8")
    source = tmp_path / "post.md"
    body = "/example.py\n"
    source.write_text(body, encoding="utf-8")

    assert expand(body, source, tmp_path) == "```py\nprint('hello')\n```"


def test_relative_root_resolves_correctly(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A caller may pass a relative `root` (e.g. a site invoked as `.`
    from its own directory) -- it must be resolved before being compared
    against the resolved candidate path, or every reference would appear
    to escape it.
    """
    (tmp_path / "photo.jpg").write_bytes(b"image")
    source = tmp_path / "post.md"
    body = 'photo.jpg "A caption"\n'
    source.write_text(body, encoding="utf-8")

    monkeypatch.chdir(tmp_path)
    assert expand(body, source, Path(".")) == '![A caption](photo.jpg "A caption")'


def test_nested_content_block_images_are_rebased_to_root(tmp_path: Path) -> None:
    parts = tmp_path / "parts"
    parts.mkdir()
    (parts / "photo.jpg").write_bytes(b"image")
    (parts / "section.md").write_text("![Nested](photo.jpg)", encoding="utf-8")
    source = tmp_path / "post.md"
    body = "/parts/section.md\n"
    source.write_text(body, encoding="utf-8")

    assert "![Nested](parts/photo.jpg)" in expand(body, source, tmp_path)


def test_included_text_has_annotations_stripped(tmp_path: Path) -> None:
    (tmp_path / "section.md").write_text(
        "Included text\n\n---\n"
        "Anmerkungen: 0,13 SHA-256 ABCDEF0123456789ABCDEF0123456789\n"
        "@Human: 0,13\n...\n",
        encoding="utf-8",
    )
    source = tmp_path / "post.md"
    body = "/section.md\n"
    source.write_text(body, encoding="utf-8")

    result = expand(body, source, tmp_path)
    assert result.strip() == "Included text"
    assert "SHA-256" not in result


def test_recursive_content_blocks_are_rejected(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("/b.md\n", encoding="utf-8")
    (tmp_path / "b.md").write_text("/a.md\n", encoding="utf-8")
    source = tmp_path / "post.md"
    body = "/a.md\n"
    source.write_text(body, encoding="utf-8")

    with pytest.raises(WriterMdError, match="Recursive content block"):
        expand(body, source, tmp_path)


def test_content_blocks_cannot_escape_root(tmp_path: Path) -> None:
    outside = tmp_path.parent / "writer_md_outside_test.md"
    outside.write_text("Outside", encoding="utf-8")
    source = tmp_path / "post.md"
    body = "/../writer_md_outside_test.md\n"
    source.write_text(body, encoding="utf-8")

    try:
        with pytest.raises(WriterMdError, match="escapes the document folder"):
            expand(body, source, tmp_path)
    finally:
        outside.unlink()


def test_missing_explicit_content_block_is_rejected(tmp_path: Path) -> None:
    source = tmp_path / "post.md"
    body = "/missing.md\n"
    source.write_text(body, encoding="utf-8")

    with pytest.raises(WriterMdError, match="does not exist"):
        expand(body, source, tmp_path)


def test_bare_path_without_a_matching_file_is_left_as_text(tmp_path: Path) -> None:
    source = tmp_path / "post.md"
    body = "Notes.txt\n"
    source.write_text(body, encoding="utf-8")

    assert expand(body, source, tmp_path) == "Notes.txt"


def test_content_block_syntax_inside_a_code_fence_is_left_alone(tmp_path: Path) -> None:
    source = tmp_path / "post.md"
    body = "```markdown\n/missing.md\n![Example](missing.png)\n```\n"
    source.write_text(body, encoding="utf-8")

    assert expand(body, source, tmp_path) == body.rstrip("\n")


def test_content_block_metadata_yaml_block_sets_alt_and_caption(tmp_path: Path) -> None:
    (tmp_path / "body.jpg").write_bytes(b"body")
    source = tmp_path / "post.md"
    body = "/body.jpg\n---\nalt: Accessible description\ncaption: Visible caption\n---\n"
    source.write_text(body, encoding="utf-8")

    result = expand(body, source, tmp_path)
    assert result == '![Accessible description](body.jpg "Visible caption")'


def test_unclosed_content_block_metadata_raises(tmp_path: Path) -> None:
    (tmp_path / "body.jpg").write_bytes(b"body")
    source = tmp_path / "post.md"
    body = "/body.jpg\n---\nalt: Accessible description\n"
    source.write_text(body, encoding="utf-8")

    with pytest.raises(WriterMdError, match="Unclosed content block metadata"):
        expand(body, source, tmp_path)


def test_unresolvable_image_reference_is_left_untouched(tmp_path: Path) -> None:
    """A plain `![]()` destination that isn't a local file under `root` is
    left as-is rather than erroring -- unlike an explicit content block,
    it isn't a clear enough signal that a local file was intended, and the
    consuming application may resolve it another way (e.g. a shared asset
    directory outside this document's own folder).
    """
    source = tmp_path / "post.md"
    body = "![shared](shared.png)\n"
    source.write_text(body, encoding="utf-8")

    assert expand(body, source, tmp_path) == "![shared](shared.png)"


def test_absolute_referenced_paths_are_rejected(tmp_path: Path) -> None:
    source = tmp_path / "post.md"
    body = "//evil.txt\n"
    source.write_text(body, encoding="utf-8")

    # The leading "/" is the explicit-block marker; the remaining "/evil.txt" is
    # itself an absolute path once parsed.
    with pytest.raises(WriterMdError, match="Absolute referenced paths"):
        expand(body, source, tmp_path)
