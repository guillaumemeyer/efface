#!/usr/bin/env python3
"""Build the prompt sets (W2.10).

Three domains are self-authored from the templates below and a public topic
list; the fourth is loaded from the MarkMyWords release. Every prompt carries
its source and licence, and the split is assigned once by the preregistered
hash so that a prompt stays on one side.

The MarkMyWords task text is third-party content (CC-BY 4.0). It is not
redistributed: the derived file and the downloaded source are git-ignored, and
`data/manifest.json` records the loader URL and checksums so the file can be
rebuilt.

Usage:
    python scripts/build_prompts.py --markmywords-source data/sources/markmywords-tasks.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from efface.evaluate.splits import split_documents

SEED = 20261117
SPLIT_FRACTION = 0.6
TARGET_TOKENS = 400

SELF_AUTHORED_LICENCE = "CC-BY-4.0 (authored for this study)"

NEWS_TOPICS = [
    "a city council vote to rezone the waterfront",
    "a regional drought and its effect on farmers",
    "a new public transit line opening",
    "a hospital nurses' strike",
    "a university dropping standardized test scores",
    "a wildfire evacuation in a mountain town",
    "a central bank interest-rate decision",
    "a coastal town banning single-use plastics",
    "a legal ruling on gig-worker classification",
    "a semiconductor plant opening",
    "a school district's phone-free policy",
    "a museum returning looted artefacts",
    "a ferry service cut to an island community",
    "a measles outbreak and vaccination rates",
    "a city's housing affordability plan",
    "a record heat wave and power demand",
    "a union vote at a warehouse",
    "a river cleanup settlement",
    "a state audit of a job-training program",
    "a library's expanded evening hours",
    "a brewery's water-reuse permit",
    "a county's switch to ranked-choice voting",
    "a rail freight derailment and chemical spill",
    "a university hospital merger",
    "a rural broadband subsidy",
]

NEWS_FRAMES = [
    "Write a factual news report of about {n} words about {topic}.",
    "Write the opening of a newspaper article covering {topic}. Aim for about "
    "{n} words, and attribute at least two claims to named or institutional sources.",
    "Draft a wire-service dispatch of about {n} words on {topic}, with a dateline "
    "and a short background paragraph.",
    "Write an explainer of about {n} words for a general newspaper readership about "
    "{topic}.",
]

QA_QUESTIONS = [
    "How does the Electoral College work, and why was it designed that way?",
    "What causes inflation, and how do central banks respond to it?",
    "How do mRNA vaccines work?",
    "Why do some cities have housing shortages?",
    "What is quantum error correction?",
    "How does the water cycle interact with agriculture?",
    "What are the main theories for the extinction of the dinosaurs?",
    "How does the immune system distinguish self from non-self?",
    "What is the difference between a recession and a depression?",
    "How do antiretroviral drugs suppress HIV?",
    "Why is the sky blue?",
    "How does the power grid balance supply and demand?",
    "What caused the collapse of the Bronze Age civilizations?",
    "How does machine translation handle idioms?",
    "What is the history of the modern Olympic Games?",
    "How do coral reefs bleach?",
    "Why do antibiotics stop working?",
    "What is the difference between weather and climate?",
    "How are national constitutions amended?",
    "What is the role of a central bank in financial stability?",
    "How does photosynthesis convert light into chemical energy?",
    "Why do sleep patterns change with age?",
    "How does a vaccine trial establish efficacy?",
    "What is the origin of the modern calendar?",
    "How do cities manage wastewater?",
]

QA_FRAMES = [
    "Answer this question in about {n} words: {q}",
    "A reader writes: {q} Write a careful answer of about {n} words.",
    "Explain the background and significance of this question in about {n} words: {q}",
    "Write an encyclopedia-style answer of about {n} words to the following "
    "question: {q}",
]

CREATIVE_PREMISES = [
    "a lighthouse keeper who receives a letter addressed to her in her own handwriting",
    "two rival bookbinders competing for a royal commission",
    "a cartographer who discovers a town missing from every map",
    "a night-shift baker who hears the city breathing",
    "siblings reuniting to sell their childhood home",
    "a translator who begins dreaming in a language she does not speak",
    "a retired astronaut teaching a driving lesson",
    "a violinist losing her hearing",
    "a courier delivering a parcel to an empty address",
    "a gardener growing plants from seeds found in a demolished house",
    "a clockmaker whose clocks run backward",
    "a ferry passenger who misses the last boat",
    "an archivist cataloguing letters from a war",
    "a beekeeper and a neighbouring farmer in a dispute",
    "a student returning to a village after ten years",
    "a piano tuner visiting a house he remembers",
    "a radio host taking a final call",
    "a museum guard who talks to a painting",
    "a fisherman finding a message in a bottle",
    "two strangers snowed in at a railway station",
    "a sign-language interpreter at a press conference",
    "a bookseller hiding a banned book",
    "a gardener and a developer negotiating over a vacant lot",
    "a pilot landing in fog",
    "a chef recreating a recipe from memory",
]

CREATIVE_FRAMES = [
    "Write a short story of about {n} words about {premise}.",
    "Write the opening scene of a novel in which {premise}. Aim for about {n} words.",
    "Write a first-person narrative of about {n} words in which {premise}.",
    "Draft a fable of about {n} words whose plot turns on this situation: {premise}.",
]


def _frame_prompts(slug: str, topics: list[str], frames: list[str], key: str) -> list[dict]:
    if len(topics) != 25 or len(frames) != 4:
        raise ValueError("each self-authored domain needs 25 topics and 4 frames")
    prompts = []
    for index in range(100):
        topic = topics[index % len(topics)]
        frame = frames[index // len(topics)]
        prompts.append(
            {
                "prompt_id": f"{slug}-{index + 1:03d}",
                "domain": slug,
                "prompt": frame.format(n=TARGET_TOKENS, **{key: topic}),
                "target_tokens": TARGET_TOKENS,
                "source": "self-authored",
                "licence": SELF_AUTHORED_LICENCE,
            }
        )
    return prompts


def self_authored() -> dict[str, list[dict]]:
    return {
        "news": _frame_prompts("news", NEWS_TOPICS, NEWS_FRAMES, "topic"),
        "long_form_qa": _frame_prompts("long_form_qa", QA_QUESTIONS, QA_FRAMES, "q"),
        "creative_writing": _frame_prompts(
            "creative_writing", CREATIVE_PREMISES, CREATIVE_FRAMES, "premise"
        ),
    }


def markmywords(source: Path, *, count: int = 100) -> list[dict]:
    """Draw a balanced 100-prompt sample from the MarkMyWords release.

    The release holds 100 book-report, 96 story, and 100 fake-news tasks. The
    sample takes whole task types in alphabet order, round-robin, so the
    composition is reproducible and does not depend on file order.
    """
    raw = json.loads(source.read_text(encoding="utf-8"))
    by_type: dict[str, list[dict]] = {}
    for task in raw:
        by_type.setdefault(str(task["task_type"]), []).append(task)
    for tasks in by_type.values():
        tasks.sort(key=lambda task: task["user_message"])
    types = sorted(by_type)
    chosen: list[dict] = []
    cursor = {task_type: 0 for task_type in types}
    while len(chosen) < count:
        progressed = False
        for task_type in types:
            index = cursor[task_type]
            if index < len(by_type[task_type]) and len(chosen) < count:
                chosen.append(by_type[task_type][index])
                cursor[task_type] += 1
                progressed = True
        if not progressed:
            raise ValueError(f"MarkMyWords release holds only {len(chosen)} tasks")
    prompts = []
    for index, task in enumerate(chosen):
        prompts.append(
            {
                "prompt_id": f"markmywords-{index + 1:03d}",
                "domain": "markmywords",
                "task_type": str(task["task_type"]),
                "prompt": str(task["user_message"]),
                "system_message": str(task.get("system_message", "")),
                "target_tokens": TARGET_TOKENS,
                "source": "wagner-group/MarkMyWords-tasks",
                "licence": "CC-BY-4.0",
                "upstream_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            }
        )
    return prompts


def assign_split(prompts: list[dict], *, fraction: float, seed: int) -> None:
    """Split per domain, so every domain contributes to both sides."""
    by_domain: dict[str, list[dict]] = {}
    for prompt in prompts:
        by_domain.setdefault(prompt["domain"], []).append(prompt)
    for domain_prompts in by_domain.values():
        ids = [prompt["prompt_id"] for prompt in domain_prompts]
        search, _ = split_documents(ids, fraction=fraction, seed=seed)
        search_ids = set(search)
        for prompt in domain_prompts:
            prompt["split"] = "search" if prompt["prompt_id"] in search_ids else "holdout"


def write_jsonl(records: list[dict], path: Path) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--markmywords-source", default="data/sources/markmywords-tasks.json")
    parser.add_argument("--output-dir", default="data/prompts")
    parser.add_argument("--manifest", default="data/manifest.json")
    args = parser.parse_args()

    source = Path(args.markmywords_source)
    if not source.exists():
        raise SystemExit(
            f"missing {source}; fetch it from "
            "https://huggingface.co/datasets/wagner-group/MarkMyWords-tasks/resolve/main/tasks.json"
        )

    domains = self_authored()
    domains["markmywords"] = markmywords(source)
    ordered = [prompt for name in domains for prompt in domains[name]]
    assign_split(ordered, fraction=SPLIT_FRACTION, seed=SEED)

    output_dir = Path(args.output_dir)
    files: dict[str, dict] = {}
    for name, prompts in domains.items():
        digest = write_jsonl(prompts, output_dir / f"{name}.jsonl")
        files[name] = {
            "path": str(output_dir / f"{name}.jsonl"),
            "sha256": digest,
            "count": len(prompts),
            "search": sum(1 for prompt in prompts if prompt["split"] == "search"),
            "holdout": sum(1 for prompt in prompts if prompt["split"] == "holdout"),
            "source": prompts[0]["source"],
            "licence": prompts[0]["licence"],
        }
    combined = output_dir / "all.jsonl"
    write_jsonl(ordered, combined)

    split_text = "\n".join(
        f"{prompt['prompt_id']}\t{prompt['split']}"
        for prompt in sorted(ordered, key=lambda item: item["prompt_id"])
    )
    manifest = {
        "schema_version": 1,
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "builder": "scripts/build_prompts.py",
        "builder_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "seed": SEED,
        "split_fraction": SPLIT_FRACTION,
        "split_seed": SEED,
        "split_sha256": hashlib.sha256(split_text.encode()).hexdigest(),
        "target_tokens": TARGET_TOKENS,
        "prompt_count": len(ordered),
        "domains": files,
        "combined": {
            "path": str(combined),
            "sha256": hashlib.sha256(combined.read_bytes()).hexdigest(),
            "search": sum(1 for prompt in ordered if prompt["split"] == "search"),
            "holdout": sum(1 for prompt in ordered if prompt["split"] == "holdout"),
        },
        "markmywords": {
            "loader": (
                "https://huggingface.co/datasets/wagner-group/MarkMyWords-tasks/"
                "resolve/main/tasks.json"
            ),
            "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "redistributed": False,
            "composition": {
                task_type: sum(
                    1 for prompt in domains["markmywords"] if prompt["task_type"] == task_type
                )
                for task_type in sorted({p["task_type"] for p in domains["markmywords"]})
            },
        },
    }
    Path(args.manifest).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
