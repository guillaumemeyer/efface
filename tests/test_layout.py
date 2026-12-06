"""Guard the source layout: the package source lives under src/efface."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_package_source_lives_under_src() -> None:
    assert (ROOT / "src" / "efface" / "__init__.py").is_file()
    assert not (ROOT / "efface").exists()
