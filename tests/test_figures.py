"""Figure guard: no missing and no placeholder figures (W4.2 follow-up)."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from check_figures import check, include_paths, is_pending  # noqa: E402

PAPER = Path(__file__).resolve().parents[1] / "paper"


def write_tex(root: Path, body: str) -> None:
    (root / "sections").mkdir(parents=True, exist_ok=True)
    (root / "main.tex").write_text(body, encoding="utf-8")


def test_include_paths_reads_sections_and_deduplicates(tmp_path):
    write_tex(tmp_path, "\\input{sections/a}\n")
    (tmp_path / "sections" / "a.tex").write_text(
        "\\includegraphics[width=\\linewidth]{figures/one.pdf}\n"
        "\\includegraphics{figures/two.pdf}\n"
        "\\includegraphics[width=\\linewidth]{figures/one.pdf}\n",
        encoding="utf-8",
    )
    assert include_paths(tmp_path) == [
        (tmp_path / "figures" / "one.pdf").resolve(),
        (tmp_path / "figures" / "two.pdf").resolve(),
    ]


def test_check_reports_a_missing_figure(tmp_path):
    write_tex(tmp_path, "\\includegraphics{figures/gone.pdf}\n")
    problems = check(tmp_path)
    assert any("missing figure" in problem for problem in problems)


def test_check_reports_a_placeholder_pdf(tmp_path):
    if shutil.which("pdftotext") is None:
        pytest.skip("pdftotext is not installed")
    write_tex(tmp_path, "\\includegraphics{figures/frontier.pdf}\n")
    figures = tmp_path / "figures"
    figures.mkdir()
    source = Path(__file__).resolve().parent / "fixtures" / "figure-pending.pdf"
    (figures / "frontier.pdf").write_bytes(source.read_bytes())
    problems = check(tmp_path)
    assert any("placeholder figure" in problem for problem in problems)


def test_placeholder_detection_ignores_real_figures():
    if shutil.which("pdftotext") is None:
        pytest.skip("pdftotext is not installed")
    assert not is_pending(PAPER / "figures" / "frontier-g1.pdf")


def test_every_referenced_figure_exists_in_the_paper():
    if shutil.which("pdftotext") is None:
        pytest.skip("pdftotext is not installed")
    assert check(PAPER) == []


def test_script_exits_non_zero_on_a_placeholder(tmp_path):
    if shutil.which("pdftotext") is None:
        pytest.skip("pdftotext is not installed")
    write_tex(tmp_path, "\\includegraphics{figures/frontier.pdf}\n")
    figures = tmp_path / "figures"
    figures.mkdir()
    fixture = Path(__file__).resolve().parent / "fixtures" / "figure-pending.pdf"
    (figures / "frontier.pdf").write_bytes(fixture.read_bytes())
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "check_figures.py"), "--paper", str(tmp_path)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert "placeholder figure" in result.stderr
