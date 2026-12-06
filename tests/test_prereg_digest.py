"""The preregistration digest record must match the file it describes.

Accept bar B8 says the 2026-11-17 bytes keep their own digest, and that later
deviations append to the log instead of replacing it. These tests pin both
halves: the working copy hashes to the recorded value, and the frozen digest is
still present in the history.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / "PREREGISTRATION.sha256"
TARGET = ROOT / "PREREGISTRATION.md"

# Frozen 2026-11-17 bytes: commit 818ccf9, blob d33c2f1.
FROZEN_DIGEST = "c4b6c25326ba45c560edbd7d30bb5025f1b04c142e5b1b0d995fb8bd1b6ac688"


def _checksum_lines() -> list[str]:
    lines = RECORD.read_text(encoding="utf-8").splitlines()
    return [line for line in lines if line.strip() and not line.lstrip().startswith("#")]


def test_recorded_digest_matches_the_working_copy() -> None:
    lines = _checksum_lines()
    assert len(lines) == 1, "the record must carry exactly one sha256sum line"
    expected, name = lines[0].split()
    assert name == "PREREGISTRATION.md"
    actual = hashlib.sha256(TARGET.read_bytes()).hexdigest()
    assert actual == expected, (
        "PREREGISTRATION.md changed. Add the new digest to the history, then "
        "update the sha256sum line. Do not delete the frozen entry."
    )


def test_frozen_digest_is_still_recorded() -> None:
    assert FROZEN_DIGEST in RECORD.read_text(encoding="utf-8")
