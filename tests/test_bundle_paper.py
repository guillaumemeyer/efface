"""The paper bundle: shared sources, one thin layer per venue."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from bundle_paper import MissingVenue, build  # noqa: E402


def make_paper(root: Path) -> Path:
    """A miniature paper tree: shared sources plus one venue layer."""
    paper = root / "paper"
    (paper / "sections").mkdir(parents=True)
    (paper / "venues" / "arxiv").mkdir(parents=True)
    (paper / "venues" / "woot" / "sections").mkdir(parents=True)

    (paper / "body.tex").write_text("\\begin{document}\n\\end{document}\n")
    (paper / "refs.bib").write_text("@book{k, title={T}}\n")
    (paper / "sections" / "00-abstract.tex").write_text("shared abstract\n")
    (paper / "venues" / "arxiv" / "preamble.tex").write_text("% arxiv preamble\n")
    (paper / "venues" / "woot" / "preamble.tex").write_text("% woot preamble\n")
    (paper / "venues" / "woot" / "sections" / "00-abstract.tex").write_text(
        "woot abstract\n"
    )
    return paper


def test_venue_without_override_keeps_the_shared_files(tmp_path):
    paper = make_paper(tmp_path)

    out = build(paper, "arxiv", tmp_path / "build" / "arxiv").parent

    assert (out / "sections" / "00-abstract.tex").read_text() == "shared abstract\n"
    assert (out / "refs.bib").exists()
    assert (out / "body.tex").exists()


def test_venue_override_replaces_the_shared_file(tmp_path):
    paper = make_paper(tmp_path)

    out = build(paper, "woot", tmp_path / "build" / "woot").parent

    assert (out / "sections" / "00-abstract.tex").read_text() == "woot abstract\n"
    assert (out / "refs.bib").exists()


def test_main_tex_starts_with_the_venue_preamble(tmp_path):
    paper = make_paper(tmp_path)

    out = build(paper, "woot", tmp_path / "build" / "woot").parent

    main = (out / "main.tex").read_text()
    assert main.startswith("% woot preamble\n")
    assert "\\input{body}" in main
    assert not (out / "preamble.tex").exists()


def test_missing_venue_exits_with_code_2(tmp_path):
    paper = make_paper(tmp_path)

    with pytest.raises(MissingVenue):
        build(paper, "satml", tmp_path / "build" / "satml")


def test_figure_readme_stays_out_of_the_bundle(tmp_path):
    paper = make_paper(tmp_path)
    (paper / "figures").mkdir()
    (paper / "figures" / "README.md").write_text("repo notes\n")
    (paper / "figures" / "frontier-g1.pdf").write_bytes(b"%PDF-1.4\n")

    out = build(paper, "arxiv", tmp_path / "build" / "arxiv").parent

    assert not (out / "figures" / "README.md").exists()
    assert (out / "figures" / "frontier-g1.pdf").exists()
