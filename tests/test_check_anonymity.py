"""The anonymity check: a build must not name its author."""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from check_anonymity import hits  # noqa: E402


def make_build(root: Path, body: str) -> Path:
    build = root / "build"
    (build / "sections").mkdir(parents=True)
    (build / "sections" / "01-introduction.tex").write_text(body)
    return build


def test_clean_build_reports_nothing(tmp_path):
    build = make_build(tmp_path, "The mark lives in the sampling step.\n")

    assert hits(build) == []


def test_author_name_is_a_hit(tmp_path):
    build = make_build(tmp_path, "Guillaume Meyer, independent researcher\n")

    found = hits(build)

    assert len(found) == 1
    assert "01-introduction.tex" in found[0]


def test_commented_line_is_ignored(tmp_path):
    build = make_build(tmp_path, "% Meyer wrote this note\nText follows.\n")

    assert hits(build) == []


def test_binary_files_are_skipped(tmp_path):
    build = make_build(tmp_path, "Text.\n")
    (build / "main.pdf").write_bytes(b"%PDF-1.4 Meyer\x00\x01")

    assert hits(build) == []


def test_cited_entry_names_the_author(tmp_path):
    build = make_build(tmp_path, "See \\citep{tool}.\n")
    (build / "refs.bib").write_text(
        "@misc{tool,\n  title = {a tool},\n  howpublished = {https://github.com/guillaumemeyer/x}\n}\n"
    )

    found = hits(build)

    assert any("refs.bib[tool]" in line for line in found)


def test_uncited_entry_is_ignored(tmp_path):
    build = make_build(tmp_path, "No citation here.\n")
    (build / "refs.bib").write_text(
        "@misc{tool,\n  title = {a tool},\n  howpublished = {https://github.com/guillaumemeyer/x}\n}\n"
    )

    assert hits(build) == []
