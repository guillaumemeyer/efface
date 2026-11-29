"""Configuration loading.

Configs are YAML files under ``configs/``. A run refuses to start without a
configuration, and every result records the configuration path and its hash.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import yaml


def load(path: str | Path) -> dict[str, Any]:
    """Load one YAML mapping and reject empty or non-mapping files."""
    config_path = Path(path)
    with config_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{config_path} must contain a YAML mapping")
    return data


def loads(text: str) -> dict[str, Any]:
    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        raise ValueError("configuration must be a YAML mapping")
    return data


def digest(path: str | Path) -> str:
    """SHA-256 of a config file, for the run manifest."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def attacker_manifest(attacker_id: str, entry: dict[str, Any]) -> dict[str, Any]:
    """The attacker fields every run summary must record."""
    return {
        "id": attacker_id,
        "model": entry["model"],
        "snapshot": entry.get("snapshot"),
        "precision": entry.get("precision"),
        "temperature": float(entry.get("temperature", 0.9)),
        "timeout": float(entry.get("timeout", 120.0)),
        "max_tokens": entry.get("max_tokens"),
        "extra_body": entry.get("extra_body"),
    }


def search_attacker(directory: str | Path = "configs") -> str:
    """The attacker id the search roles point at."""
    roles = load(Path(directory) / "attackers.yaml")["roles"]
    return str(roles["paraphrase"])


def load_all(directory: str | Path) -> dict[str, dict[str, Any]]:
    config_dir = Path(directory)
    return {path.stem: load(path) for path in sorted(config_dir.glob("*.yaml"))}
