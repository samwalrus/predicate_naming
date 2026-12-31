"""Run Phase 3 LLM & Neuro-Symbolic naming experiments (Benchmarks A & B + Tier 2 Round-Trip)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

from predicate_naming.eval_harness import (
    evaluate_benchmark_a,
    evaluate_benchmark_b_diagnostics,
    make_symbolic_namer,
    raw_ilp_namer,
)
from predicate_naming.gold_specs_part1 import GOLD_SPECS_PART1
from predicate_naming.gold_specs_part2 import GOLD_SPECS_PART2
from predicate_naming.llm_clients import (
    BaseLLMClient,
    DiskLLMCache,
    GeminiClient,
    OllamaClient,
)
from predicate_naming.llm_namer import PRESET_CONFIGS, make_llm_namer
from predicate_naming.prolog import verify_program_examples
from predicate_naming.roundtrip import (
    run_blind_roundtrip_for_item,
    summarize_roundtrip_results,
)
from predicate_naming.schema import BenchmarkItem, load_benchmark_items

GOLD_DATASET = REPO_ROOT / "benchmarks" / "anonymized_gold" / "dataset.json"
POPPER_DATASET = REPO_ROOT / "benchmarks" / "popper_pi" / "dataset.json"
RESULTS_DIR = REPO_ROOT / "results"

MAIN_MODES = [
    "predicate_only",
    "joint_lexical",
    "joint_relational",
    "neuro_symbolic_guarded",
]
ABLATION_MODES = [
    "ablation_intension_only",
    "ablation_intension_types",
    "ablation_intension_types_calls",
]


def _make_client(
    provider: str,
    model: str,
    cache: DiskLLMCache,
    thinking_budget: int | None = 0,
    min_delay_sec: float = 0.25,
) -> BaseLLMClient:
    if provider == "gemini":
        return GeminiClient(
            model=model,
            temperature=0.0,
            max_output_tokens=1536,
            thinking_budget=thinking_budget,
            cache=cache,
            min_delay_sec=min_delay_sec,
        )
    if provider == "ollama":
        return OllamaClient(
            model=model,
            temperature=0.0,
            num_predict=1024,
            cache=cache,
        )
    raise ValueError(f"Unsupported provider: {provider!r}")


def _verify_swipl_equivalence(
    items: list[BenchmarkItem],
    specs_by_id: dict[str, dict[str, Any]],
    namer_fn: Any,
) -> dict[str, Any]:
    passed = 0
    total = 0
    failures: list[str] = []
    for it in items:
        spec = specs_by_id.get(it.id)
        if not spec:
            continue
        total += 1
        exts = {f"{inv.symbol}/{inv.arity}": inv.sampled_pos_tuples for inv in it.invented_predicates}
        out = namer_fn(it.program_abc, it.bias_pl, exts)
        try:
            check = verify_program_examples(
                bk_code=spec["bk"].strip(),
                program_code=out.program_renamed,
                pos_examples=spec["pos_exs"],
                neg_examples=spec["neg_exs"],
            )
            if check["fn"] == 0 and check["fp"] == 0:
                passed += 1
            else:
                failures.append(it.id)
        except Exception:  # noqa: BLE001
            failures.append(it.id)
    return {
        "passed": passed,
        "total": total,
        "rate": round(passed / total, 4) if total else 0.0,
        "failures": failures,
    }


def _run_roundtrip_suite(
    items: list[BenchmarkItem],
    bk_lookup: dict[str, str],
    namer_fn: Any,
    blind_client: BaseLLMClient,
    tag_prefix: str,
) -> dict[str, Any]:
    all_rows: list[dict[str, Any]] = []
    for it in items:
        bk_code = bk_lookup.get(it.id, "")
        exts = {f"{inv.symbol}/{inv.arity}": inv.sampled_pos_tuples for inv in it.invented_predicates}
        pred = namer_fn(it.program_abc, it.bias_pl, exts)
        rows = run_blind_roundtrip_for_item(
            item=it,
            bk_code=bk_code,
            prediction=pred,
            blind_client=blind_client,
            extra_tag=f"{tag_prefix}",
        )
        all_rows.extend(rows)
    return {
        "summary": summarize_roundtrip_results(all_rows),
        "details": all_rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=["gemini", "ollama"], required=True)
    parser.add_argument("--model", required=True, help="Model name (e.g. gemini-2.5-flash, qwen2.5-coder:7b)")
    parser.add_argument("--blind-provider", choices=["gemini", "ollama"], default=None)
    parser.add_argument("--blind-model", default=None)
    parser.add_argument("--modes", nargs="*", default=None, help="Specific modes to run")
    parser.add_argument("--include-ablations", action="store_true")
    parser.add_argument("--run-roundtrip", action="store_true")
    parser.add_argument("--include-symbolic-baselines", action="store_true")
    parser.add_argument("--limit-a", type=int, default=None, help="Limit Benchmark A items (for pilot runs)")
    parser.add_argument("--limit-b", type=int, default=None, help="Limit Benchmark B items (for pilot runs)")
    parser.add_argument("--thinking-budget", type=int, default=0)
    parser.add_argument("--min-delay", type=float, default=0.25)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()

    gold_items = load_benchmark_items(GOLD_DATASET)
    popper_items = load_benchmark_items(POPPER_DATASET)
    if args.limit_a is not None:
        gold_items = gold_items[: args.limit_a]
    if args.limit_b is not None:
        popper_items = popper_items[: args.limit_b]

    specs_by_id = {
        f"anonymized_gold/{s['id']}": s for s in (GOLD_SPECS_PART1 + GOLD_SPECS_PART2)
    }
    bk_lookup_a = {k: v["bk"].strip() for k, v in specs_by_id.items()}
    bk_lookup_b = {
        it.id: (REPO_ROOT / it.bk_path).read_text(encoding="utf-8")
        for it in popper_items
        if it.bk_path
    }

    cache = DiskLLMCache()
    client = _make_client(
        args.provider,
        args.model,
        cache=cache,
        thinking_budget=args.thinking_budget,
        min_delay_sec=args.min_delay,
    )

    blind_client = None
    if args.run_roundtrip:
        bp = args.blind_provider or args.provider
        bm = args.blind_model or args.model
        blind_client = _make_client(
            bp,
            bm,
            cache=cache,
            thinking_budget=0,
            min_delay_sec=args.min_delay,
        )

    # Preflight connectivity & billing check so fatal API errors fail fast
    preflight_clients: list[BaseLLMClient] = [client]
    if blind_client is not None and (
        blind_client.provider != client.provider or blind_client.model != client.model
    ):
        preflight_clients.append(blind_client)
    for pc in preflight_clients:
        probe = pc._call_live(
            system_prompt="Return ONLY valid JSON.",
            user_prompt='Reply with {"ok": true}',
            json_mode=True,
        )
        if probe.error:
            raise SystemExit(
                f"Preflight check failed for {pc.provider}:{pc.model} -> {probe.error}"
            )

    modes = list(args.modes) if args.modes else list(MAIN_MODES)
    if args.include_ablations:
        for m in ABLATION_MODES:
            if m not in modes:
                modes.append(m)

    systems: list[tuple[str, Any, bool]] = []
    if args.include_symbolic_baselines:
        systems.append(("raw_ilp", raw_ilp_namer, False))
        systems.append(("symbolic_relational", make_symbolic_namer("relational"), False))
    for mode in modes:
        if mode not in PRESET_CONFIGS:
            raise ValueError(f"Unknown mode: {mode}")
        systems.append((mode, make_llm_namer(client, mode), mode.startswith("ablation_")))

    bench_a_out: dict[str, Any] = {}
    bench_b_out: dict[str, Any] = {}
    swipl_equiv_a: dict[str, Any] = {}
    roundtrip_b: dict[str, Any] = {}
    roundtrip_a: dict[str, Any] = {}

    for sys_name, fn, is_ablation in systems:
        print(f"\n>>> Running system={sys_name} ({args.provider}:{args.model}) ...", flush=True)
        # Skip swap stress on reduced-signal ablations if desired? Keeping full eval is consistent & cached!
        res_a = evaluate_benchmark_a(gold_items, fn, sys_name)
        bench_a_out[sys_name] = res_a
        swipl_equiv_a[sys_name] = _verify_swipl_equivalence(gold_items, specs_by_id, fn)

        res_b = evaluate_benchmark_b_diagnostics(popper_items, fn, sys_name)
        bench_b_out[sys_name] = res_b

        p = res_a["predicates"]
        v = res_a["variables"]
        s_a = res_a["argument_swap_stress"]
        s_b = res_b["argument_swap_stress"]
        print(
            f"  [Bench A] PredBestF1={p['mean_best_f1']:.4f} RelF1={p['mean_f1_relational']:.4f} "
            f"LexF1={p['mean_f1_lexical']:.4f} VarF1={v['mean_subtoken_f1']:.4f} "
            f"SingleF1={v['singleton_f1']:.4f} SwapDirFlip={s_a['directional_flip_rate']:.4f} "
            f"SWIPL={swipl_equiv_a[sys_name]['passed']}/{swipl_equiv_a[sys_name]['total']}",
            flush=True,
        )
        print(
            f"  [Bench B] SwapDirFlip={s_b['directional_flip_rate']:.4f} "
            f"VarSwap={s_b['head_var_swap_rate']:.4f} ParseOK={res_b['parse_valid_rate']:.4f}",
            flush=True,
        )

        if args.run_roundtrip and blind_client is not None and not is_ablation:
            print(f"  [Tier 2 Round-Trip] Evaluating {sys_name} on Benchmark B...", flush=True)
            rt_b = _run_roundtrip_suite(popper_items, bk_lookup_b, fn, blind_client, "rt_b_v1")
            roundtrip_b[sys_name] = rt_b
            print(f"    Bench B RT: {rt_b['summary']}", flush=True)

            # Also evaluate Benchmark A items with non-empty ground BK (and ground neg tuples)
            rt_a_items = [
                it
                for it in gold_items
                if bk_lookup_a.get(it.id)
                and all(inv.sampled_pos_tuples and inv.sampled_neg_tuples for inv in it.invented_predicates)
            ]
            print(
                f"  [Tier 2 Round-Trip] Evaluating {sys_name} on {len(rt_a_items)} ground-BK Benchmark A items...",
                flush=True,
            )
            rt_a = _run_roundtrip_suite(rt_a_items, bk_lookup_a, fn, blind_client, "rt_a_v1")
            roundtrip_a[sys_name] = rt_a
            print(f"    Bench A RT: {rt_a['summary']}", flush=True)

    slug = re.sub(r"[^a-zA-Z0-9._-]+", "_", f"{args.provider}_{args.model}")
    out_path = args.out or (RESULTS_DIR / f"phase3_{slug}.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "provider": args.provider,
        "model": args.model,
        "blind_provider": args.blind_provider or args.provider if args.run_roundtrip else None,
        "blind_model": args.blind_model or args.model if args.run_roundtrip else None,
        "limit_a": args.limit_a,
        "limit_b": args.limit_b,
        "client_stats": client.stats,
        "blind_client_stats": blind_client.stats if blind_client else None,
        "benchmark_a": bench_a_out,
        "benchmark_b": bench_b_out,
        "swipl_semantic_preservation_a": swipl_equiv_a,
        "tier2_roundtrip_b": roundtrip_b,
        "tier2_roundtrip_a": roundtrip_a,
    }
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"\nClient stats: {client.stats}")
    if blind_client:
        print(f"Blind reconstructor stats: {blind_client.stats}")
    print(f"Saved report to {out_path}")


if __name__ == "__main__":
    main()
