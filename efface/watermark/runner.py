"""Corpus generation: prompts crossed with keys, one record per document."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

from efface.config import digest
from efface.watermark.base import Generator
from efface.watermark.records import (
    build_manifest,
    record_for,
    requests_for_row,
)


def generate_corpus(
    *,
    prompts: Iterable[dict[str, Any]],
    row: dict[str, Any],
    generator: Generator,
    config_path: str | Path | None = None,
    markllm_dir: str | Path | None = None,
    model_revision: str | None = None,
    seed: int = 0,
    batch_size: int = 1,
) -> Iterator[dict[str, Any]]:
    """Yield one record per prompt per key.

    ``row`` is a generator row from `configs/generators.yaml`. The record's
    ``key`` is the generation key and the detection key.

    Documents are generated in batches that share one key, because the SynthID
    processor is per key. ``batch_size`` is recorded in the manifest: a
    document's text is conditional on its batch position, so the batch size is
    part of the run definition.
    """
    manifest = build_manifest(
        config_path=config_path,
        config_digest=digest(config_path) if config_path else None,
        markllm_dir=markllm_dir,
        model_revision=model_revision,
        backend_metadata=getattr(generator, "metadata", lambda: {})(),
    )
    manifest["batch_size"] = batch_size

    pairs: list[tuple[str, Any]] = []
    for prompt in prompts:
        prompt_id = str(prompt["prompt_id"])
        for request in requests_for_row(
            prompt_id=prompt_id,
            prompt=str(prompt["prompt"]),
            domain=str(prompt.get("domain", "")),
            row=row,
            seed=seed,
        ):
            pairs.append((prompt_id, request))

    for key in row["keys"]:
        group = [(prompt_id, request) for prompt_id, request in pairs if request.key == key]
        for start in range(0, len(group), max(1, batch_size)):
            chunk = group[start : start + max(1, batch_size)]
            requests = [request for _, request in chunk]
            if batch_size > 1 and hasattr(generator, "generate_many"):
                documents = generator.generate_many(requests)
            else:
                documents = [generator.generate(request) for request in requests]
            for (prompt_id, _), document in zip(chunk, documents, strict=True):
                yield record_for(
                    document,
                    manifest=manifest,
                    prompt_id=prompt_id,
                    seed=seed,
                )
