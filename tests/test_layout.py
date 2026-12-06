"""Guard the source layout: the package source lives under src/efface."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_package_source_lives_under_src() -> None:
    assert (ROOT / "src" / "efface" / "__init__.py").is_file()
    assert not (ROOT / "efface").exists()


def test_overfull_widths_are_parsed_from_a_log():
    from scripts.check_layout import overfull_widths

    log = (
        "Overfull \\hbox (12.5pt too wide) in paragraph at lines 6--16\n"
        "Underfull \\hbox (badness 1052) in paragraph at lines 5--6\n"
        "Overfull \\hbox (88.18791pt too wide) in paragraph at lines 6--16\n"
    )
    assert overfull_widths(log) == [12.5, 88.18791]


def test_underfull_boxes_are_not_overfull():
    from scripts.check_layout import overfull_widths

    assert overfull_widths("Underfull \\hbox (badness 1052) in paragraph") == []
