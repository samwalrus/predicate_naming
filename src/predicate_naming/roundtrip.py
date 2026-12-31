"""Tier 2 Blind Round-Trip Reconstruction pipeline (automated communicative efficiency).

Given ONLY:
  1. A predicted predicate signature (e.g. `child_parent(Child, Parent)` or `parent(A, B)`),
  2. The available background predicate vocabulary and `bias.pl` type signatures
     (WITHOUT showing the original invented clauses, call sites, or extensions),
prompts a blind LLM to reconstruct the Prolog clause(s) defining that predicate, then
verifies the reconstructed clauses in isolated SWI-Prolog against the true predicate's
ground-truth positive and negative tuples.
"""

from __future__ import annotations

import json
import re
from typing import Any

from predicate_naming.eval_harness import (
    NamerPrediction,
    RoundTripResult,
    evaluate_roundtrip_reconstruction,
)
from predicate_naming.llm_clients import BaseLLMClient
from predicate_naming.prolog import Compound, Var, parse_bias, parse_program
from predicate_naming.schema import BenchmarkItem


def extract_predicted_signature(
    renamed_program: str,
    pred_name: str,
    arity: int,
) -> str:
    """Extract the head signature `pred_name(Arg1, Arg2, ...)` from a renamed program."""
    try:
        prog = parse_program(renamed_program)
        for c in prog.clauses:
            if c.predicate == pred_name and c.arity == arity and isinstance(c.head, Compound):
                args = [a.name if isinstance(a, Var) else a.format() for a in c.head.args]
                return f"{pred_name}({', '.join(args)})"
    except (ValueError, TypeError):
        pass
    default_args = ", ".join(chr(ord("A") + i) for i in range(arity))
    return f"{pred_name}({default_args})"


def _format_bk_vocab(item: BenchmarkItem) -> str:
    bias = parse_bias(item.bias_pl)
    lines: list[str] = []
    seen: set[str] = set()
    for p, a in bias.body_preds:
        seen.add(p)
        t_str = f"  % types: ({', '.join(bias.types[p])})" if p in bias.types else ""
        lines.append(f"- {p}/{a}{t_str}")
    for p, ts in sorted(bias.types.items()):
        if p not in seen and p != item.target_pred.split("/")[0]:
            lines.append(f"- {p}/{len(ts)}  % types: ({', '.join(ts)})")
    if not lines:
        lines.append("- Standard Prolog built-ins (lists, arithmetic `is`, `mod`, comparisons `=`, `\\=`, `<`, `=<`, `>`, `>=`, `\\+`)")
    return "\n".join(lines)


def build_roundtrip_prompts(signature: str, bk_vocab: str) -> tuple[str, str]:
    system_prompt = (
        "You are a Prolog programmer participating in a blind reconstruction test. "
        "Given ONLY a predicate signature (name + variable names) and a list of available "
        "background predicates, write the most faithful, standard Prolog definition for that "
        "predicate using ONLY the listed background predicates (and standard Prolog built-ins "
        "if needed). Pay strict attention to exact argument order implied by the predicate name "
        "and variable names. Return ONLY valid JSON."
    )
    user_prompt = (
        f"### Target Predicate Signature to Reconstruct ###\n"
        f"{signature}\n\n"
        f"### Available Background Predicates ###\n"
        f"{bk_vocab}\n\n"
        f"### Task ###\n"
        f"Write the Prolog clause(s) defining `{signature}` using ONLY the available background "
        f"predicates above. Do not invent undefined helper predicates.\n"
        f"Return ONLY valid JSON with schema:\n"
        f'{{"prolog_clauses": "<one or more valid Prolog clauses ending with periods>"}}'
    )
    return system_prompt, user_prompt


def _clean_reconstructed_prolog(raw: str) -> str:
    s = raw.strip()
    fenced = re.search(r"```(?:prolog)?\s*([\s\S]*?)\s*```", s)
    if fenced:
        s = fenced.group(1).strip()
    return s


def run_blind_roundtrip_for_item(
    item: BenchmarkItem,
    bk_code: str,
    prediction: NamerPrediction,
    blind_client: BaseLLMClient,
    extra_tag: str = "rt_v1",
) -> list[dict[str, Any]]:
    """Run Tier 2 blind reconstruction for every invented predicate in `item`."""
    results: list[dict[str, Any]] = []
    bk_vocab = _format_bk_vocab(item)

    for inv in item.invented_predicates:
        pred_name = prediction.pred_map.get(inv.symbol, inv.symbol)
        sig = extract_predicted_signature(prediction.program_renamed, pred_name, inv.arity)

        # Track intentional artifact abstention separately
        is_flagged_artifact = pred_name.startswith("artifact_")
        if is_flagged_artifact:
            results.append(
                {
                    "item_id": item.id,
                    "symbol": f"{inv.symbol}/{inv.arity}",
                    "predicted_name": pred_name,
                    "signature": sig,
                    "flagged_as_artifact": True,
                    "gold_is_artifact": bool((inv.audit_category or "").startswith("artifact_")),
                    "roundtrip": None,
                }
            )
            continue

        sys_p, user_p = build_roundtrip_prompts(sig, bk_vocab)
        resp = blind_client.generate(
            system_prompt=sys_p,
            user_prompt=user_p,
            json_mode=True,
            extra_tag=extra_tag,
        )
        parsed = resp.parsed_json or {}
        clauses_raw = parsed.get("prolog_clauses", "")
        if isinstance(clauses_raw, list):
            clauses_raw = "\n".join(str(x) for x in clauses_raw)
        clauses_str = _clean_reconstructed_prolog(str(clauses_raw))

        rt: RoundTripResult = evaluate_roundtrip_reconstruction(
            bk_code=bk_code,
            reconstructed_code=clauses_str,
            reconstructed_pred=pred_name,
            arity=inv.arity,
            true_pos_tuples=inv.sampled_pos_tuples,
            true_neg_tuples=inv.sampled_neg_tuples,
        )
        results.append(
            {
                "item_id": item.id,
                "symbol": f"{inv.symbol}/{inv.arity}",
                "predicted_name": pred_name,
                "signature": sig,
                "flagged_as_artifact": False,
                "gold_is_artifact": bool((inv.audit_category or "").startswith("artifact_")),
                "reconstructed_code": clauses_str,
                "roundtrip": rt.to_dict(),
                "llm_error": resp.error,
            }
        )
    return results


def summarize_roundtrip_results(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate Tier 2 round-trip faithfulness metrics across evaluated predicates."""
    evaluated = [r for r in rows if not r["flagged_as_artifact"] and r["roundtrip"] is not None]
    flagged = [r for r in rows if r["flagged_as_artifact"]]
    n = len(evaluated)
    if n == 0:
        return {
            "total": len(rows),
            "evaluated": 0,
            "flagged_as_artifact": len(flagged),
            "syntax_valid_rate": 0.0,
            "mean_precision": 0.0,
            "mean_recall": 0.0,
            "mean_f1": 0.0,
            "exact_match_rate": 0.0,
            "direction_error_rate": 0.0,
        }

    binary_eval = [r for r in evaluated if r["roundtrip"]["arity"] == 2]
    dir_errs = sum(1 for r in binary_eval if r["roundtrip"]["direction_error_detected"])

    return {
        "total": len(rows),
        "evaluated": n,
        "flagged_as_artifact": len(flagged),
        "true_artifact_abstentions": sum(1 for r in flagged if r["gold_is_artifact"]),
        "syntax_valid_rate": round(
            sum(1 for r in evaluated if r["roundtrip"]["syntax_valid"]) / n, 4
        ),
        "mean_precision": round(sum(r["roundtrip"]["precision"] for r in evaluated) / n, 4),
        "mean_recall": round(sum(r["roundtrip"]["recall"] for r in evaluated) / n, 4),
        "mean_f1": round(sum(r["roundtrip"]["f1"] for r in evaluated) / n, 4),
        "exact_match_rate": round(
            sum(1 for r in evaluated if r["roundtrip"]["exact_match"]) / n, 4
        ),
        "binary_evaluated": len(binary_eval),
        "direction_error_count": dir_errs,
        "direction_error_rate": round(dir_errs / len(binary_eval), 4) if binary_eval else 0.0,
    }


def format_json_preview(obj: Any) -> str:
    return json.dumps(obj, indent=2)
