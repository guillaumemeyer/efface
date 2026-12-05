import pytest

from efface.release import (
    format_version,
    next_version,
    parse_version,
    update_citation,
    update_pyproject,
)


def test_parse_version_accepts_a_tag_prefix():
    assert parse_version("v0.1.0") == (0, 1, 0)
    assert parse_version("1.2.3") == (1, 2, 3)


def test_parse_version_rejects_junk():
    with pytest.raises(ValueError):
        parse_version("v0.1")


def test_next_version_defaults_to_a_minor_bump():
    assert next_version((0, 1, 0)) == (0, 2, 0)


def test_next_version_resets_the_lower_parts():
    assert next_version((0, 1, 4), "minor") == (0, 2, 0)
    assert next_version((0, 1, 4), "major") == (1, 0, 0)
    assert next_version((0, 1, 4), "patch") == (0, 1, 5)


def test_next_version_rejects_an_unknown_bump():
    with pytest.raises(ValueError):
        next_version((0, 1, 0), "huge")


def test_format_version():
    assert format_version((1, 0, 0)) == "1.0.0"


def test_update_pyproject_changes_only_the_version_line():
    text = '[project]\nname = "efface"\nversion = "0.1.0"\ndescription = "x"\n'
    new = update_pyproject(text, "0.2.0")
    assert 'version = "0.2.0"' in new
    assert 'name = "efface"' in new


def test_update_pyproject_requires_a_version_line():
    with pytest.raises(ValueError):
        update_pyproject("[project]\nname = 'x'\n", "0.2.0")


def test_update_citation_sets_version_and_date():
    text = "cff-version: 1.2.0\nversion: 0.1.0\ndate-released: 2026-11-17\ntype: software\n"
    new = update_citation(text, "0.2.0", "2026-12-06")
    assert "version: 0.2.0" in new
    assert "date-released: 2026-12-06" in new
    assert "cff-version: 1.2.0" in new


def test_update_citation_requires_a_date_line():
    with pytest.raises(ValueError):
        update_citation("version: 0.1.0\n", "0.2.0", "2026-12-06")
