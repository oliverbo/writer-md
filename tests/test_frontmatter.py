from __future__ import annotations

import pytest

from writer_md.errors import WriterMdError
from writer_md.frontmatter import split_front_matter


def test_returns_metadata_and_body() -> None:
    metadata, body = split_front_matter("---\ntitle: Hi\n---\nBody text.\n")
    assert metadata == {"title": "Hi"}
    assert body == "Body text.\n"


def test_optional_by_default_when_fence_missing() -> None:
    metadata, body = split_front_matter("Body only\n")
    assert metadata == {}
    assert body == "Body only\n"


def test_required_raises_when_fence_missing() -> None:
    with pytest.raises(WriterMdError, match="missing YAML front matter"):
        split_front_matter("Body only\n", required=True)


def test_raises_when_unclosed() -> None:
    with pytest.raises(WriterMdError, match="never closed"):
        split_front_matter("---\ntitle: Hi\nBody\n")


def test_rejects_non_mapping() -> None:
    with pytest.raises(WriterMdError, match="must be a mapping"):
        split_front_matter("---\n- a\n- b\n---\nBody\n")


def test_rejects_invalid_yaml() -> None:
    with pytest.raises(WriterMdError, match="not valid YAML"):
        split_front_matter("---\nfoo: [1, 2\n---\nBody\n")


def test_strips_leading_blank_line_after_closing_fence() -> None:
    _, body = split_front_matter("---\ntitle: Hi\n---\n\nBody\n")
    assert body == "Body\n"


def test_source_appears_in_error_message() -> None:
    with pytest.raises(WriterMdError, match=r"post\.md: front matter is never closed"):
        split_front_matter("---\ntitle: Hi\nBody\n", source="post.md")
