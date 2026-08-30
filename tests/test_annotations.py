from __future__ import annotations

from writer_md.annotations import strip_annotations


def test_strips_trailing_annotation_block() -> None:
    text = (
        "# Title\n\nBody\n\n---\n"
        "Annotations: 0,12 SHA-256 1132bf5e376a605f5beed4b204456114\n"
        "@Human: 0,4\n&AI <ChatGPT>: 4,4\n*Reference: 8,4\n...\n"
    )
    assert strip_annotations(text) == "# Title\n\nBody\n\n"


def test_strips_a_translated_label() -> None:
    text = (
        "Included text\n\n---\n"
        "Anmerkungen: 0,13 SHA-256 ABCDEF0123456789ABCDEF0123456789\n"
        "@Human: 0,13\n...\n"
    )
    assert strip_annotations(text) == "Included text\n\n"


def test_leaves_a_genuine_trailing_rule_alone() -> None:
    text = "Body\n\n---\nNotes: keep me\n...\n"
    assert strip_annotations(text) == text


def test_leaves_a_too_short_hash_alone() -> None:
    text = "Body\n\n---\nAnnotations: 0,4 SHA-256 too-short\n@Human: 0,4\n...\n"
    assert strip_annotations(text) == text


def test_requires_the_trailing_ellipsis_line() -> None:
    text = "Body\n\n---\nAnnotations: 0,4 SHA-256 1132bf5e376a605f5beed4b204456114\n@Human: 0,4\n"
    assert strip_annotations(text) == text


def test_leaves_text_with_no_trailing_block_alone() -> None:
    assert strip_annotations("Just body text.\n") == "Just body text.\n"
