"""Command-line entry points.

Weeks 2 and 3 fill the run commands. ``smoke`` is live from Week 1 and is the
check used by CI.
"""

from __future__ import annotations

import argparse
import sys

from efface import __version__
from efface.evaluate import (
    auroc,
    clustered_rate,
    detection_check_pass,
    is_removed,
    paired_bootstrap_diff,
    removal_rate,
    tpr_at_fpr,
    wilson_interval,
)
from efface.evaluate.pareto import pareto_frontier
from efface.evaluate.splits import split_documents
from efface.search.strategy import parse_strategy, strategy_slug

COMMANDS = ("generate", "attack", "score", "run", "search", "report", "smoke")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="efface",
        description="Constrained search over meaning-preserving watermark removal chains.",
    )
    parser.add_argument("--version", action="version", version=f"efface {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    for name in COMMANDS:
        command = sub.add_parser(name, help=f"{name} (see PLAN.md)")
        command.add_argument("--config", default=None)
        command.add_argument("--input", default=None)
        command.add_argument("--output", default=None)
        if name == "search":
            command.add_argument("--depth", type=int, default=None)
            command.add_argument("--beam", type=int, default=None)
            command.add_argument(
                "--measurements", default=None, help="JSONL rows of strategy/removal/preservation"
            )
            command.add_argument("--log", default="results/search-log.jsonl")
            command.add_argument("--summary", default="results/search-summary.json")
        if name == "attack":
            command.add_argument("--tactic", default=None)
            command.add_argument("--strategy", default=None, help="tactic@intensity,...")
            command.add_argument("--intensity", type=float, default=None)
            command.add_argument("--attacker", default=None)
            command.add_argument("--seed", type=int, default=0)
            command.add_argument("--cache-dir", default="results/cache")
            command.add_argument(
                "--workers",
                type=int,
                default=1,
                help="documents attacked concurrently; keep 1 for mlm_infill",
            )
        if name == "score":
            command.add_argument("--alpha", type=float, default=0.05)
            command.add_argument("--row", default="g1", help="generator row key")
            command.add_argument("--markllm-dir", default="~/MarkLLM")
            command.add_argument("--null", default=None, help="calibrated null JSON")
        if name == "generate":
            command.add_argument("--row", default="g1", help="generator row key")
            command.add_argument("--prompts", default=None, help="prompt JSONL")
            command.add_argument("--markllm-dir", default="~/MarkLLM")
            command.add_argument("--seed", type=int, default=0)
            command.add_argument("--limit", type=int, default=None)
            command.add_argument(
                "--batch-size",
                type=int,
                default=None,
                help="documents generated per forward pass; default from the row",
            )
            command.add_argument(
                "--unwatermarked",
                action="store_true",
                help="ask the server for an unmarked control document",
            )
    return parser


def _smoke() -> int:
    checks = 0

    low, high = wilson_interval(50, 100)
    assert 0.40 < low < 0.41 and 0.59 < high < 0.60, (low, high)
    checks += 1

    rate = removal_rate([True] * 8 + [False] * 2)
    assert rate.n == 10 and rate.value == 0.8
    checks += 1

    assert is_removed(0.31) is True
    assert is_removed(0.01) is False
    assert clustered_rate([True, True, False], ["p1", "p2", "p3"], n_resamples=200).n == 3
    assert detection_check_pass([True] * 19 + [False]) is True
    checks += 1

    assert auroc([2.0, 3.0], [1.0]) == 1.0
    assert abs(auroc([1.0, 2.0], [2.0]) - 0.25) < 1e-12
    checks += 1

    assert tpr_at_fpr([99.0, 100.0, 50.0], list(map(float, range(100))), 0.01) == 2 / 3
    checks += 1

    observed, low, high, pvalue = paired_bootstrap_diff([1.0, 1.0], [1.0, 1.0], n_resamples=200)
    assert observed == 0.0 and low == high == 0.0 and pvalue == 1.0
    checks += 1

    assert pareto_frontier([(1.0, 1.0), (0.5, 0.5), (1.0, 0.9)]) == [0]
    checks += 1

    from efface.detect import NullModel, pvalue_from_score

    assert pvalue_from_score(0.55, 1000) < 0.05
    assert NullModel.fit([(0.49, 1000), (0.51, 1000)]).mean == 0.5
    checks += 1

    search, holdout = split_documents([f"doc-{i}" for i in range(10)], fraction=0.6, seed=7)
    assert (len(search), len(holdout)) == (6, 4)
    assert split_documents([f"doc-{i}" for i in range(10)], fraction=0.6, seed=7)[0] == search
    checks += 1

    chain = parse_strategy("instruction_paraphrase@0.7,typo_noise@0.05")
    assert strategy_slug(chain) == "instruction_paraphrase@0.7+typo_noise@0.05"
    checks += 1

    print(f"smoke: ok ({checks} checks)")
    return 0


def _build_generator(row: dict, args: argparse.Namespace):
    """Factory kept separate so tests can substitute a fake backend."""
    scheme = row["scheme"]
    if scheme == "markllm-synthid":
        from efface.watermark import MarkLLMBackend, WatermarkGenerator

        backend = MarkLLMBackend(
            markllm_dir=args.markllm_dir,
            model=row["model"],
            revision=row.get("revision"),
            key_seed=int(row.get("key_seed", 20261117)),
        )
        return WatermarkGenerator(backend)
    if scheme == "vllm-gumbel":
        from efface.attacks.client import OpenAICompatibleChat
        from efface.watermark.vllm_gumbel import VllmGumbelGenerator

        provider = row["provider"]
        chat = OpenAICompatibleChat.from_env(
            base_url_env=provider["base_url_env"],
            api_key_env=provider["api_key_env"],
            # vLLM serves the model under a short alias, not the hub id.
            model=row.get("served_model_name") or row["model"],
            temperature=float(row.get("temperature", 0.7)),
            timeout=float(row.get("timeout", 300.0)),
            max_tokens=row.get("max_new_tokens"),
            extra_body={
                "top_p": float(row.get("top_p", 0.9)),
                "min_tokens": int(row.get("min_new_tokens", 0)),
                "return_token_ids": True,
            },
        )
        return VllmGumbelGenerator(
            chat=chat, watermarking=not getattr(args, "unwatermarked", False)
        )
    if scheme == "mistral-keyrings":
        from efface.watermark.mistral_api import build_mistral_generator

        return build_mistral_generator(
            row, unwatermarked=bool(getattr(args, "unwatermarked", False))
        )
    raise ValueError(f"unknown generator scheme {scheme!r}")


def _generate(args: argparse.Namespace) -> int:
    from efface.config import load
    from efface.watermark import generate_corpus, read_jsonl, write_jsonl

    if not args.config or not args.prompts:
        print("generate needs --config and --prompts", file=sys.stderr)
        return 2
    config = load(args.config)
    try:
        row = config["rows"][args.row]
    except KeyError:
        print(f"unknown generator row {args.row!r}", file=sys.stderr)
        return 2

    prompts = list(read_jsonl(args.prompts))
    if args.limit is not None:
        prompts = prompts[: args.limit]
    if not prompts:
        print(f"no prompts in {args.prompts}", file=sys.stderr)
        return 2

    output = args.output or f"results/corpus-{args.row}.jsonl"
    count = write_jsonl(
        generate_corpus(
            prompts=prompts,
            row=row,
            generator=_build_generator(row, args),
            config_path=args.config,
            markllm_dir=(
                args.markllm_dir if row["scheme"] == "markllm-synthid" else None
            ),
            model_revision=row.get("revision"),
            seed=args.seed,
            batch_size=int(args.batch_size or row.get("batch_size", 1)),
        ),
        output,
    )
    print(f"generate: wrote {count} records to {output}")
    return 0


def _build_detector(args: argparse.Namespace):
    """Factory kept separate so tests can substitute a fake detector."""
    from efface.config import load

    config = load(args.config or "configs/generators.yaml")
    row = config["rows"][args.row]
    scheme = row["scheme"]

    if scheme == "markllm-synthid":
        from efface.detect import MarkLLMDetector, NullModel
        from efface.watermark import MarkLLMBackend

        backend = MarkLLMBackend(
            markllm_dir=args.markllm_dir,
            model=row["model"],
            revision=row.get("revision"),
            key_seed=int(row.get("key_seed", 20261117)),
        )
        null = None
        if getattr(args, "null", None):
            import json
            from pathlib import Path

            data = json.loads(Path(args.null).read_text(encoding="utf-8"))
            # Accept either the bare null or the calibration report that wraps it.
            null = NullModel.from_dict(data.get("null", data))
        return MarkLLMDetector(backend, null=null)

    if scheme == "vllm-gumbel":
        import os

        from efface.detect.vllm_gumbel import VllmGumbelDetector

        base_url = os.environ.get("VLLM_WM_DETECT_URL")
        if not base_url:
            raise RuntimeError("VLLM_WM_DETECT_URL must be set")
        return VllmGumbelDetector(
            base_url=base_url,
            expected_key=int(row["watermark_key"]),
        )

    if scheme == "mistral-keyrings":
        from efface.detect.mistral_api import build_mistral_detector

        return build_mistral_detector(row)

    raise ValueError(f"unknown generator scheme {scheme!r}")


def _score(args: argparse.Namespace) -> int:
    from efface.evaluate.stats import score_is_removed
    from efface.watermark import read_jsonl, write_jsonl

    if not args.input:
        print("score needs --input", file=sys.stderr)
        return 2
    detector = _build_detector(args)

    def results():
        for record in read_jsonl(args.input):
            score = detector.score(record["text"], int(record["key"]))
            yield {
                "doc_id": record["doc_id"],
                "prompt_id": record.get("prompt_id"),
                "domain": record.get("domain"),
                "key": score.key,
                "detector": score.detector,
                "score": score.score,
                "pvalue": score.pvalue,
                "n_eff": score.n_eff,
                "verdict": score.verdict,
                "alpha": args.alpha,
                "removed": score_is_removed(score, alpha=args.alpha),
                "manifest": record.get("manifest"),
            }

    output = args.output or "results/scores.jsonl"
    count = write_jsonl(results(), output)
    print(f"score: wrote {count} records to {output}")
    return 0


def _build_chat(attacker: str):
    """Chat client for an attacker id from configs/attackers.yaml."""
    from efface.attacks.client import OpenAICompatibleChat
    from efface.config import load

    config = load("configs/attackers.yaml")["attackers"][attacker]
    provider = config["provider"]
    return OpenAICompatibleChat.from_env(
        base_url_env=provider["base_url_env"],
        api_key_env=provider["api_key_env"],
        model=config["model"],
        temperature=float(config.get("temperature", 0.9)),
        timeout=float(config.get("timeout", 120.0)),
        max_tokens=config.get("max_tokens"),
        reasoning_effort=config.get("reasoning_effort"),
        extra_body=config.get("extra_body"),
    )


def _build_attack(args: argparse.Namespace, *, chat=None):
    from efface.attacks import build, needs_model
    from efface.attacks.mlm import RobertaFiller
    from efface.config import load

    settings = load("configs/tactics.yaml").get("tactics", {}).get(args.tactic, {})
    filler = RobertaFiller() if args.tactic == "mlm_infill" else None
    if needs_model(args.tactic) and chat is None:
        chat = _build_chat(args.attacker)
    return build(args.tactic, chat=chat, filler=filler, settings=settings)


def _attack(args: argparse.Namespace) -> int:
    from efface.attacks import get
    from efface.chains import ChainExecutor, DiskCache
    from efface.config import load, search_attacker
    from efface.search.strategy import parse_strategy
    from efface.watermark import read_jsonl, write_jsonl

    args.attacker = args.attacker or search_attacker()
    config = load("configs/attackers.yaml")["attackers"][args.attacker]

    if not args.input:
        print("attack needs --input", file=sys.stderr)
        return 2
    if args.strategy:
        steps = parse_strategy(args.strategy)
    elif args.tactic:
        try:
            tactic_class = get(args.tactic)
        except KeyError:
            print(f"unknown tactic {args.tactic!r}", file=sys.stderr)
            return 2
        intensity = (
            args.intensity
            if args.intensity is not None
            else tactic_class.default_intensity
        )
        if not 0.0 < intensity <= 1.0:
            print("--intensity must lie in (0, 1]", file=sys.stderr)
            return 2
        steps = ((args.tactic, intensity),)
    else:
        print("attack needs --tactic or --strategy", file=sys.stderr)
        return 2

    executor = ChainExecutor(
        lambda name: _build_attack(argparse.Namespace(**{**vars(args), "tactic": name})),
        cache=DiskCache(args.cache_dir),
        seed=args.seed,
        namespace=f"{config['model']}@{config.get('snapshot', 'unpinned')}",
    )

    def one(record: dict) -> dict:
        result = executor.run(record["text"], steps, doc_id=record.get("doc_id", ""))
        chain = list(record.get("chain", []))
        chain.extend(
            {
                "tactic": step.tactic,
                "intensity": step.intensity,
                "seed": args.seed,
                "edit_rate": round(step.edit_rate, 4),
            }
            for step in result.steps
        )
        return {
            **record,
            "text": result.text,
            "chain": chain,
            "resumed_at": result.resumed_at,
        }

    def attacked():
        records = list(read_jsonl(args.input))
        if args.workers <= 1:
            for record in records:
                yield one(record)
            return
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            yield from pool.map(one, records)

    output = args.output or "results/attacked.jsonl"
    count = write_jsonl(attacked(), output)
    print(f"attack: wrote {count} records to {output}")
    return 0


def _search(args: argparse.Namespace) -> int:
    import json
    from dataclasses import replace
    from pathlib import Path

    from efface.search import (
        SearchEngine,
        load_settings,
        measurements_from_jsonl,
        table_scorer,
        write_log,
    )

    if not args.measurements:
        print("search needs --measurements", file=sys.stderr)
        return 2
    settings = load_settings(args.config or "configs/search.yaml")
    if args.depth is not None:
        settings = replace(settings, max_depth=args.depth)
    if args.beam is not None:
        settings = replace(settings, beam_width=args.beam)
    table = measurements_from_jsonl(args.measurements)
    try:
        result = SearchEngine(settings, table_scorer(table)).run()
    except KeyError as error:
        print(f"search: {error.args[0]}", file=sys.stderr)
        return 2
    write_log(result.events, args.log)
    summary = result.summary()
    Path(args.summary).parent.mkdir(parents=True, exist_ok=True)
    Path(args.summary).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    recommended = summary["recommended"]
    print(
        f"search: wrote {len(result.events)} log records to {args.log}; "
        f"recommended {recommended['strategy'] if recommended else 'none'}"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "smoke":
        return _smoke()
    if args.command == "generate":
        return _generate(args)
    if args.command == "score":
        return _score(args)
    if args.command == "attack":
        return _attack(args)
    if args.command == "search":
        return _search(args)
    print(f"{args.command}: not implemented yet (planned in PLAN.md)", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
