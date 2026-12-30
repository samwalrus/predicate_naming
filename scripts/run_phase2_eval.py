"""Run Phase 2 evaluation comparing Raw ILP vs. Zero-LLM Symbolic baselines on Benchmarks A & B."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from predicate_naming.eval_harness import (
    evaluate_benchmark_a,
    evaluate_benchmark_b_diagnostics,
    make_symbolic_namer,
    raw_ilp_namer,
)
from predicate_naming.gold_specs_part1 import GOLD_SPECS_PART1
from predicate_naming.gold_specs_part2 import GOLD_SPECS_PART2
from predicate_naming.prolog import verify_program_examples
from predicate_naming.schema import load_benchmark_items
from predicate_naming.symbolic_namer import name_program_symbolically

REPO_ROOT = Path(__file__).resolve().parents[1]
GOLD_DATASET = REPO_ROOT / "benchmarks" / "anonymized_gold" / "dataset.json"
POPPER_DATASET = REPO_ROOT / "benchmarks" / "popper_pi" / "dataset.json"
OUT_REPORT = REPO_ROOT / "results" / "phase2_symbolic_report.json"


def verify_semantic_preservation_benchmark_a(style: str = "relational") -> dict[str, Any]:
    """Verify in SWI-Prolog that every symbolically renamed Benchmark A program preserves exact semantics."""
    gold_items = {it.id: it for it in load_benchmark_items(GOLD_DATASET)}
    all_specs = GOLD_SPECS_PART1 + GOLD_SPECS_PART2
    passed = 0
    failures: list[dict[str, Any]] = []

    for spec in all_specs:
        item_id = f"anonymized_gold/{spec['id']}"
        it = gold_items[item_id]
        exts = {f"{inv.symbol}/{inv.arity}": inv.sampled_pos_tuples for inv in it.invented_predicates}
        res = name_program_symbolically(it.program_abc, it.bias_pl, exts, style=style)
        check = verify_program_examples(
            bk_code=spec["bk"].strip(),
            program_code=res.program_renamed,
            pos_examples=spec["pos_exs"],
            neg_examples=spec["neg_exs"],
        )
        if check["fn"] == 0 and check["fp"] == 0:
            passed += 1
        else:
            failures.append({"item_id": item_id, "check": check, "program": res.program_renamed})

    return {
        "total": len(all_specs),
        "passed": passed,
        "equivalence_rate": round(passed / len(all_specs), 4),
        "failures": failures,
    }


def main() -> None:
    gold_items = load_benchmark_items(GOLD_DATASET)
    popper_items = load_benchmark_items(POPPER_DATASET)

    systems = [
        ("raw_ilp", raw_ilp_namer),
        ("symbolic_relational", make_symbolic_namer("relational")),
        ("symbolic_compositional", make_symbolic_namer("compositional")),
    ]

    bench_a_results: dict[str, Any] = {}
    bench_b_results: dict[str, Any] = {}

    for sys_name, fn in systems:
        bench_a_results[sys_name] = evaluate_benchmark_a(gold_items, fn, sys_name)
        bench_b_results[sys_name] = evaluate_benchmark_b_diagnostics(popper_items, fn, sys_name)

    sem_rel = verify_semantic_preservation_benchmark_a("relational")
    sem_comp = verify_semantic_preservation_benchmark_a("compositional")

    report = {
        "benchmark_a": bench_a_results,
        "benchmark_b": bench_b_results,
        "swipl_semantic_preservation_benchmark_a": {
            "symbolic_relational": sem_rel,
            "symbolic_compositional": sem_comp,
        },
    }
    OUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    # Pretty console summary
    print("=== BENCHMARK A (60 gold programs, 64 helpers, 440 variable slots, 31 swaps) ===")
    header = (
        f"{'System':24s} {'PredBestF1':>10s} {'PredRelF1':>10s} {'VarF1':>8s} "
        f"{'SingleF1':>9s} {'SwapSens':>9s} {'DirFlip':>9s} {'VarSwap':>9s}"
    )
    print(header)
    print("-" * len(header))
    for sys_name, _ in systems:
        a = bench_a_results[sys_name]
        p = a["predicates"]
        v = a["variables"]
        s = a["argument_swap_stress"]
        print(
            f"{sys_name:24s} {p['mean_best_f1']:10.4f} {p['mean_f1_relational']:10.4f} "
            f"{v['mean_subtoken_f1']:8.4f} {v['singleton_f1']:9.4f} "
            f"{s['name_sensitivity_rate']:9.4f} {s['directional_flip_rate']:9.4f} "
            f"{s['head_var_swap_rate']:9.4f}"
        )

    print("\n=== SWI-PROLOG SEMANTIC PRESERVATION (Benchmark A) ===")
    print(f"  symbolic_relational   : {sem_rel['passed']}/{sem_rel['total']} ({sem_rel['equivalence_rate']*100:.1f}%)")
    print(f"  symbolic_compositional: {sem_comp['passed']}/{sem_comp['total']} ({sem_comp['equivalence_rate']*100:.1f}%)")

    print("\n=== BENCHMARK B (26 real Popper PI programs, 27 invented predicates, 14 swaps) ===")
    b_rel = bench_b_results["symbolic_relational"]
    b_raw = bench_b_results["raw_ilp"]
    print("  Ontological artifact detection (meta_analyzer):", b_rel["artifact_detection"])
    print("  Directional reversal detection (meta_analyzer):", b_rel["reversal_detection_directional"])
    print("  Argument-Swap Stress (raw_ilp)                :", b_raw["argument_swap_stress"])
    print("  Argument-Swap Stress (symbolic_relational)    :", b_rel["argument_swap_stress"])
    print(f"\nSaved full report to {OUT_REPORT}")


if __name__ == "__main__":
    main()
