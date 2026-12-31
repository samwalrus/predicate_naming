"""Evaluate Tier 2 Blind Round-Trip Reconstruction for `Short Key + Deterministic LE Gloss`.

Tests whether pairing `neuro_symbolic_guarded`'s concise short key (`child_parent(Child, Parent)`)
with a 100% deterministic, zero-ontology Logical English gloss (compiled purely from the Prolog AST
+ `bias.pl` + joint variable names, with ZERO Prolog syntax shown) eliminates the remaining
compression and direction-ambiguity errors on real Popper-PI Benchmark B.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

from predicate_naming.eval_harness import evaluate_roundtrip_reconstruction
from predicate_naming.llm_clients import DiskLLMCache, OllamaClient
from predicate_naming.llm_namer import make_llm_namer
from predicate_naming.logical_english import compile_logical_english_entries
from predicate_naming.roundtrip import (
    _clean_reconstructed_prolog,
    _format_bk_vocab,
    summarize_roundtrip_results,
)
from predicate_naming.schema import load_benchmark_items

POPPER_DATASET = REPO_ROOT / "benchmarks" / "popper_pi" / "dataset.json"
OUT_PATH = REPO_ROOT / "results" / "phase3_key_plus_le_bench_b.json"


def build_key_plus_le_prompts(
    signature: str,
    logical_english: str,
    bk_vocab: str,
) -> tuple[str, str]:
    system_prompt = (
        "You are a Prolog programmer participating in a blind reconstruction test. "
        "Given a predicate signature (short key + variable names), its Logical English "
        "specification (controlled natural language), and the list of available background "
        "predicates, write the exact Prolog clause(s) defining that predicate using ONLY "
        "the listed background predicates (and standard Prolog built-ins if needed). "
        "Follow the exact argument order and logical structure stated in the Logical English "
        "specification. Return ONLY valid JSON."
    )
    user_prompt = (
        f"### Target Predicate Key / Signature ###\n"
        f"{signature}\n\n"
        f"### Logical English Specification (Gloss) ###\n"
        f"{logical_english}\n\n"
        f"### Available Background Predicates ###\n"
        f"{bk_vocab}\n\n"
        f"### Task ###\n"
        f"Write the Prolog clause(s) defining `{signature}` matching the specification above "
        f"using ONLY the available background predicates.\n"
        f"Return ONLY valid JSON with schema:\n"
        f'{{"prolog_clauses": "<one or more valid Prolog clauses ending with periods>"}}'
    )
    return system_prompt, user_prompt


def main() -> None:
    items = load_benchmark_items(POPPER_DATASET)
    cache = DiskLLMCache()
    client = OllamaClient(model="qwen2.5-coder:14b", temperature=0.0, num_predict=1024, cache=cache)

    probe = client._call_live(
        system_prompt="Return ONLY valid JSON.",
        user_prompt='Reply with {"ok": true}',
        json_mode=True,
    )
    if probe.error:
        raise SystemExit(f"Preflight failed for ollama:qwen2.5-coder:14b -> {probe.error}")

    namer = make_llm_namer(client, "neuro_symbolic_guarded")
    rows: list[dict[str, Any]] = []

    for it in items:
        bk_code = (REPO_ROOT / it.bk_path).read_text(encoding="utf-8") if it.bk_path else ""
        exts = {f"{inv.symbol}/{inv.arity}": inv.sampled_pos_tuples for inv in it.invented_predicates}
        pred = namer(it.program_abc, it.bias_pl, exts)
        entries = compile_logical_english_entries(
            program_abc=it.program_abc,
            bias_pl=it.bias_pl,
            prediction=pred,
            extensions=exts,
            ontology_templates=None,  # Strictly zero-ontology mode!
            cite_symbols=False,
        )
        entry_by_sym = {e.original_symbol: e for e in entries}
        bk_vocab = _format_bk_vocab(it)

        for inv in it.invented_predicates:
            sym_key = f"{inv.symbol}/{inv.arity}"
            entry = entry_by_sym[sym_key]
            is_art = entry.key.startswith("artifact_")
            if is_art:
                rows.append(
                    {
                        "item_id": it.id,
                        "symbol": sym_key,
                        "predicted_name": entry.key,
                        "signature": entry.signature,
                        "logical_english": entry.logical_english,
                        "flagged_as_artifact": True,
                        "gold_is_artifact": bool((inv.audit_category or "").startswith("artifact_")),
                        "roundtrip": None,
                    }
                )
                continue

            sys_p, user_p = build_key_plus_le_prompts(
                entry.signature, entry.logical_english, bk_vocab
            )
            resp = client.generate(
                system_prompt=sys_p,
                user_prompt=user_p,
                json_mode=True,
                extra_tag="rt_key_plus_le_zero_onto_v1",
            )
            parsed = resp.parsed_json or {}
            clauses_raw = parsed.get("prolog_clauses", "")
            if isinstance(clauses_raw, list):
                clauses_raw = "\n".join(str(x) for x in clauses_raw)
            clauses_str = _clean_reconstructed_prolog(str(clauses_raw))

            # For multi-invented-predicate programs (e.g. commerce split inv1 calling inv2),
            # include any already-defined helper clauses in BK if not the target being tested,
            # matching the standard Tier 2 harness behavior (bk_code only).
            rt = evaluate_roundtrip_reconstruction(
                bk_code=bk_code,
                reconstructed_code=clauses_str,
                reconstructed_pred=entry.key,
                arity=inv.arity,
                true_pos_tuples=inv.sampled_pos_tuples,
                true_neg_tuples=inv.sampled_neg_tuples,
            )
            rows.append(
                {
                    "item_id": it.id,
                    "symbol": sym_key,
                    "predicted_name": entry.key,
                    "signature": entry.signature,
                    "logical_english": entry.logical_english,
                    "flagged_as_artifact": False,
                    "gold_is_artifact": bool((inv.audit_category or "").startswith("artifact_")),
                    "reconstructed_code": clauses_str,
                    "roundtrip": rt.to_dict(),
                    "llm_error": resp.error,
                }
            )

    summary = summarize_roundtrip_results(rows)
    OUT_PATH.write_text(
        json.dumps(
            {
                "mode": "neuro_symbolic_guarded + zero_ontology_logical_english_gloss",
                "model": "ollama:qwen2.5-coder:14b",
                "summary": summary,
                "client_stats": client.stats,
                "details": rows,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print("Bench B Tier 2 (Short Key + Zero-Ontology LE Gloss):", summary)
    for r in rows:
        if r["flagged_as_artifact"]:
            print(f"  {r['item_id'].split('/')[-1]:34s} | {r['signature']} [ABSTAIN]")
        else:
            f1 = r["roundtrip"]["f1"]
            de = " DIR_ERR!" if r["roundtrip"]["direction_error_detected"] else ""
            if f1 < 1.0:
                print(
                    f"  {r['item_id'].split('/')[-1]:34s} | {r['signature']} -> F1={f1:.2f}{de} | "
                    f"{r['reconstructed_code'].replace(chr(10), ' | ')}"
                )


if __name__ == "__main__":
    main()
