"""Reproducible diagnostic & qualitative analysis for Phase 3 LLM & Neuro-Symbolic results."""

from __future__ import annotations

import collections
import json
import statistics
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = REPO_ROOT / "results"
GOLD_DATASET = REPO_ROOT / "benchmarks" / "anonymized_gold" / "dataset.json"
POPPER_DATASET = REPO_ROOT / "benchmarks" / "popper_pi" / "dataset.json"


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    r7 = _load_json(RESULTS_DIR / "phase3_ollama_qwen2.5-coder_7b.json")
    r14 = _load_json(RESULTS_DIR / "phase3_ollama_qwen2.5-coder_14b.json")
    gold_items = {it["id"]: it for it in _load_json(GOLD_DATASET)["items"]}
    popper_items = {it["id"]: it for it in _load_json(POPPER_DATASET)["items"]}

    print("=" * 96)
    print("1. MASTER COMPARISON & KEMP-REGIER COMPLEXITY VS COMMUNICATIVE EFFICIENCY")
    print("=" * 96)
    rows_spec = [
        ("zero_llm", r14, "raw_ilp"),
        ("zero_llm", r14, "symbolic_relational"),
        ("7b", r7, "predicate_only"),
        ("7b", r7, "joint_lexical"),
        ("7b", r7, "joint_relational"),
        ("7b", r7, "neuro_symbolic_guarded"),
        ("14b", r14, "predicate_only"),
        ("14b", r14, "joint_lexical"),
        ("14b", r14, "joint_relational"),
        ("14b", r14, "neuro_symbolic_guarded"),
    ]
    for tag, rep, s in rows_spec:
        names_b = [d["predicted_name"] for d in rep["benchmark_b"][s]["details"]]
        non_art_b = [n for n in names_b if not n.startswith("artifact_")]
        toks_b = statistics.mean(len(n.split("_")) for n in non_art_b) if non_art_b else 0.0
        chars_b = statistics.mean(len(n) for n in non_art_b) if non_art_b else 0.0
        names_a = [d["predicted"] for d in rep["benchmark_a"][s]["predicate_details"]]
        toks_a = statistics.mean(len(n.split("_")) for n in names_a) if names_a else 0.0

        ba = rep["benchmark_a"][s]
        bb = rep["benchmark_b"][s]
        rt_b = rep["tier2_roundtrip_b"][s]["summary"]
        rt_a = rep["tier2_roundtrip_a"][s]["summary"]
        print(
            f"{tag:8s} {s:23s} | "
            f"TokA={toks_a:4.2f} TokB={toks_b:4.2f} ChrB={chars_b:4.1f} | "
            f"BestF1={ba['predicates']['mean_best_f1']:.4f} RelF1={ba['predicates']['mean_f1_relational']:.4f} "
            f"LexF1={ba['predicates']['mean_f1_lexical']:.4f} VarF1={ba['variables']['mean_subtoken_f1']:.4f} "
            f"SngF1={ba['variables']['singleton_f1']:.4f} | "
            f"SwpA={ba['argument_swap_stress']['directional_flip_rate']:.4f} "
            f"SwpB={bb['argument_swap_stress']['directional_flip_rate']:.4f} "
            f"VSwpB={bb['argument_swap_stress']['head_var_swap_rate']:.4f} | "
            f"RT_B={rt_b['mean_f1']:.4f}(Ex={rt_b['exact_match_rate']:.3f},DE={rt_b['direction_error_rate']:.3f}) "
            f"RT_A={rt_a['mean_f1']:.4f}(Ex={rt_a['exact_match_rate']:.3f},DE={rt_a['direction_error_rate']:.3f})"
        )

    print("\n" + "=" * 96)
    print("2. RQ2 SIGNAL ABLATIONS (7B)")
    print("=" * 96)
    for s in [
        "ablation_intension_only",
        "ablation_intension_types",
        "ablation_intension_types_calls",
        "joint_relational",
        "neuro_symbolic_guarded",
    ]:
        ba = r7["benchmark_a"][s]
        bb = r7["benchmark_b"][s]
        print(
            f"{s:32s} | PredBestF1={ba['predicates']['mean_best_f1']:.4f} "
            f"RelF1={ba['predicates']['mean_f1_relational']:.4f} "
            f"VarF1={ba['variables']['mean_subtoken_f1']:.4f} "
            f"SngF1={ba['variables']['singleton_f1']:.4f} "
            f"SwpA={ba['argument_swap_stress']['directional_flip_rate']:.4f} "
            f"SwpB={bb['argument_swap_stress']['directional_flip_rate']:.4f}"
        )

    print("\n" + "=" * 96)
    print("3. ARTIFACT HALLUCINATIONS VS BFO ABSTENTION ON BENCHMARK B")
    print("=" * 96)
    for art_id in [
        "popper_pi/builtin_zendo1_pi_split",
        "popper_pi/artifact_overfit_kinship_sparse",
    ]:
        print(f"\n--- {art_id} ---")
        for tag, rep, s in rows_spec[1:]:
            rt = next(
                d for d in rep["tier2_roundtrip_b"][s]["details"] if d["item_id"] == art_id
            )
            f1 = (rt["roundtrip"] or {}).get("f1")
            print(
                f"  {tag:8s} {s:23s} | sig={rt['signature']:44s} | "
                f"abstained={rt['flagged_as_artifact']!s:5s} | rt_f1={f1}"
            )

    print("\n" + "=" * 96)
    print("4. DISSECTING 14B NEURO-SYMBOLIC BENCH B TIER 2 DIRECTION ERRORS")
    print("=" * 96)
    for rt in r14["tier2_roundtrip_b"]["neuro_symbolic_guarded"]["details"]:
        if rt["roundtrip"] and rt["roundtrip"]["direction_error_detected"]:
            item = popper_items[rt["item_id"]]
            sym_rt = next(
                d
                for d in r14["tier2_roundtrip_b"]["symbolic_relational"]["details"]
                if d["item_id"] == rt["item_id"] and d["symbol"] == rt["symbol"]
            )
            jr_rt = next(
                d
                for d in r14["tier2_roundtrip_b"]["joint_relational"]["details"]
                if d["item_id"] == rt["item_id"] and d["symbol"] == rt["symbol"]
            )
            code_ns = rt.get("reconstructed_code", "").replace("\n", " | ")
            print(f"\n  Item: {rt['item_id'].split('/')[-1]} (domain={item['domain']})")
            print(f"    True prog: {item['program_abc'].replace(chr(10), ' | ')}")
            print(f"    NS-14B sig:  {rt['signature']} -> blind wrote: {code_ns}")
            print(f"    JR-14B sig:  {jr_rt['signature']} (f1={(jr_rt['roundtrip'] or {}).get('f1')})")
            print(
                f"    SYM sig:     {sym_rt['signature']} "
                f"(f1={(sym_rt['roundtrip'] or {}).get('f1')}, "
                f"dir_err={(sym_rt['roundtrip'] or {}).get('direction_error_detected')})"
            )

    print("\n" + "=" * 96)
    print("5. SIDE-BY-SIDE QUALITATIVE SAMPLES ON BENCHMARK B (14B vs ZERO-LLM)")
    print("=" * 96)
    showcase = [
        "popper_pi/builtin_kinship_pi",
        "popper_pi/commerce_reversed_sale",
        "popper_pi/rbac_reversed_perm",
        "popper_pi/artifact_flat_rule_split_graph",
        "popper_pi/artifact_flat_rule_split_commerce",
        "popper_pi/builtin_zendo1_pi_split",
        "popper_pi/artifact_overfit_kinship_sparse",
    ]
    for iid in showcase:
        if iid not in popper_items:
            continue
        print(f"\n--- {iid.split('/')[-1]} ---")
        print(f"  Raw: {popper_items[iid]['program_abc'].replace(chr(10), ' | ')}")
        for s in [
            "symbolic_relational",
            "predicate_only",
            "joint_lexical",
            "joint_relational",
            "neuro_symbolic_guarded",
        ]:
            rows = [d for d in r14["tier2_roundtrip_b"][s]["details"] if d["item_id"] == iid]
            summary_strs = [
                f"{r['signature']} [RT_F1={'ABSTAIN' if r['flagged_as_artifact'] else round((r['roundtrip'] or {}).get('f1', 0.0), 2)}]"
                for r in rows
            ]
            print(f"  {s:23s}: " + " ; ".join(summary_strs))

    print("\n" + "=" * 96)
    print("6. BENCHMARK A DOMAIN-BY-DOMAIN PREDICATE BEST F1 (14B vs ZERO-LLM)")
    print("=" * 96)
    domains = sorted({it["domain"] for it in gold_items.values()})
    hdr = f"{'Domain':16s} | {'N':3s} | {'SYM':6s} | {'PO-14B':6s} | {'JL-14B':6s} | {'JR-14B':6s} | {'NS-14B':6s}"
    print(hdr)
    print("-" * len(hdr))
    for dom in domains:
        vals: dict[str, list[float]] = collections.defaultdict(list)
        for s in [
            "symbolic_relational",
            "predicate_only",
            "joint_lexical",
            "joint_relational",
            "neuro_symbolic_guarded",
        ]:
            for d in r14["benchmark_a"][s]["predicate_details"]:
                if gold_items[d["item_id"]]["domain"] == dom:
                    vals[s].append(d["best_f1"])
        n = len(vals["symbolic_relational"])
        print(
            f"{dom:16s} | {n:3d} | "
            f"{statistics.mean(vals['symbolic_relational']):6.3f} | "
            f"{statistics.mean(vals['predicate_only']):6.3f} | "
            f"{statistics.mean(vals['joint_lexical']):6.3f} | "
            f"{statistics.mean(vals['joint_relational']):6.3f} | "
            f"{statistics.mean(vals['neuro_symbolic_guarded']):6.3f}"
        )

    print("\n" + "=" * 96)
    print("7. INSPECT REMAINING NON-FLIP SWAPS IN 14B NEURO-SYMBOLIC (BENCH A & B)")
    print("=" * 96)
    non_flips_a = [
        s for s in r14["benchmark_a"]["neuro_symbolic_guarded"]["swap_details"] if not s["directional_flip"]
    ]
    print(f"Bench A non-flips ({len(non_flips_a)}/31):")
    for s in non_flips_a:
        print(
            f"  {s['item_id'].split('/')[-1]:30s}: {s['orig_pred']} -> {s['swap_pred']} "
            f"(vars: {s['orig_head_vars']} -> {s['swap_head_vars']})"
        )
    non_flips_b = [
        s for s in r14["benchmark_b"]["neuro_symbolic_guarded"]["swap_details"] if not s["directional_flip"]
    ]
    print(f"Bench B non-flips ({len(non_flips_b)}/17):")
    for s in non_flips_b:
        print(
            f"  {s['item_id'].split('/')[-1]:30s}: {s['orig_pred']} -> {s['swap_pred']} "
            f"(vars: {s['orig_head_vars']} -> {s['swap_head_vars']})"
        )


if __name__ == "__main__":
    main()
