from __future__ import annotations

from writer_md.variables import substitute_variables


def test_substitutes_a_known_variable() -> None:
    assert substitute_variables("Hello, [%audience]!", {"audience": "friends"}) == "Hello, friends!"


def test_matches_case_insensitively() -> None:
    assert substitute_variables("[%Audience]", {"audience": "friends"}) == "friends"


def test_leaves_an_unknown_variable_untouched() -> None:
    assert substitute_variables("[%missing]", {}) == "[%missing]"


def test_joins_list_values_with_commas() -> None:
    assert substitute_variables("[%tags]", {"tags": ["a", "b"]}) == "a, b"


def test_coerces_non_string_scalars() -> None:
    assert substitute_variables("[%count]", {"count": 3}) == "3"
