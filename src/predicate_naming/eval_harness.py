"""Tier 1 and Tier 2 automated evaluation harness for predicate & variable naming.

Supports evaluating ANY naming pipeline (Raw ILP baseline, Zero-LLM Symbolic baseline,
Predicate-Only LLM, Joint Neuro-Symbolic LLM) uniformly across:
- Tier 1A: Sub-token Precision/Recall/F1, character n-gram cosine similarity, variable
  naming accuracy, and singleton `_` recovery on Benchmark A (anonymized_gold).
- Tier 1B: Argument-Swap Stress Test (`(A, B) -> (B, A)` sensitivity & directional flip
  consistency) on Benchmark A (31 swap variants) and Benchmark B (14 swap variants).
- Tier 1C: Ontological artifact flagging & `owl:inverseOf` reversal detection metrics
  on Benchmark B (popper_pi).
- Tier 2: SWI-Prolog Round-Trip Reconstruction faithfulness evaluator (precision, recall,
  F1, exact equivalence, and reversed-direction diagnosis).
"""

from __future__ import annotations

import collections
import dataclasses
import math
import re
from collections.abc import Callable
from typing import Any

from predicate_naming.meta_analyzer import analyze_invented_predicates
from predicate_naming.prolog import (
    Compound,
    Var,
    parse_program,
    verify_program_examples,
)
from predicate_naming.schema import BenchmarkItem
from predicate_naming.symbolic_namer import (
    SymbolicNamingResult,
    name_program_symbolically,
    split_identifier,
)

# ---------------------------------------------------------------------------
# Tier 1A: Sub-token & lexical similarity utilities
# ---------------------------------------------------------------------------


def normalize_tokens(identifier: str) -> list[str]:
    """Split identifier into normalized lowercase tokens (stripping trailing numbers, light singularization)."""
    if identifier == "_":
        return ["_"]
    raw_parts = split_identifier(identifier)
    out: list[str] = []
    for p in raw_parts:
        p = re.sub(r"\d+$", "", p)
        if not p:
            continue
        if len(p) > 3 and p.endswith("ies"):
            p = p[:-3] + "y"
        elif len(p) > 3 and p.endswith("s") and not p.endswith(("ss", "us", "is")):
            p = p[:-1]
        out.append(p)
    return out


def subtoken_prf(pred: str, gold: str) -> dict[str, float]:
    """Compute sub-token Precision, Recall, F1, Jaccard, and exact match."""
    exact = 1.0 if pred.strip() == gold.strip() else 0.0
    p_toks = normalize_tokens(pred)
    g_toks = normalize_tokens(gold)
    if not p_toks and not g_toks:
        return {"precision": 1.0, "recall": 1.0, "f1": 1.0, "jaccard": 1.0, "exact": exact}
    if not p_toks or not g_toks:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0, "jaccard": 0.0, "exact": exact}

    p_bag = collections.Counter(p_toks)
    g_bag = collections.Counter(g_toks)
    overlap = sum((p_bag & g_bag).values())
    prec = overlap / len(p_toks)
    rec = overlap / len(g_toks)
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    union = sum((p_bag | g_bag).values())
    jacc = overlap / union if union > 0 else 0.0
    return {
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
        "jaccard": round(jacc, 4),
        "exact": exact,
    }


def char_ngram_cosine(pred: str, gold: str, n: int = 3) -> float:
    """Character n-gram cosine similarity on normalized snake_case forms."""
    p = "_" + "_".join(normalize_tokens(pred)) + "_"
    g = "_" + "_".join(normalize_tokens(gold)) + "_"
    if p == g:
        return 1.0
    if len(p) < n or len(g) < n:
        return 0.0
    p_grams = collections.Counter(p[i : i + n] for i in range(len(p) - n + 1))
    g_grams = collections.Counter(g[i : i + n] for i in range(len(g) - n + 1))
    dot = sum(v * g_grams.get(k, 0) for k, v in p_grams.items())
    norm_p = math.sqrt(sum(v * v for v in p_grams.values()))
    norm_g = math.sqrt(sum(v * v for v in g_grams.values()))
    if norm_p == 0 or norm_g == 0:
        return 0.0
    return round(dot / (norm_p * norm_g), 4)


# ---------------------------------------------------------------------------
# Unified namer output interface (shared by Raw, Symbolic, and Phase 3 LLMs)
# ---------------------------------------------------------------------------


@dataclasses.dataclass
class NamerPrediction:
    pred_map: dict[str, str]  # e.g. {"inv1": "role_user"}
    clause_var_maps: list[dict[str, str]]  # per-clause {"A": "Role", "B": "User"}
    program_renamed: str
    meta: dict[str, Any] = dataclasses.field(default_factory=dict)


NamerFn = Callable[[str, str, dict[str, list[list[str]]]], NamerPrediction]


def raw_ilp_namer(
    program_abc: str,
    bias_pl: str,
    extensions: dict[str, list[list[str]]],
) -> NamerPrediction:
    """Identity baseline: leaves inv1, inv2, ... and A, B, C untouched."""
    prog = parse_program(program_abc)
    pred_map = {
        c.predicate: c.predicate for c in prog.clauses if c.predicate.startswith("inv")
    }
    clause_var_maps = []
    for c in prog.clauses:
        vmap = {}
        for v in c.all_var_occurrences():
            if v not in vmap:
                vmap[v] = v
        clause_var_maps.append(vmap)
    return NamerPrediction(
        pred_map=pred_map,
        clause_var_maps=clause_var_maps,
        program_renamed=prog.format(),
    )


def make_symbolic_namer(style: str = "relational") -> NamerFn:
    """Create a NamerFn wrapping the zero-LLM symbolic type/role namer."""
    def _run(
        program_abc: str,
        bias_pl: str,
        extensions: dict[str, list[list[str]]],
    ) -> NamerPrediction:
        res: SymbolicNamingResult = name_program_symbolically(
            program_abc, bias_pl, extensions, style=style
        )
        return NamerPrediction(
            pred_map=res.pred_map,
            clause_var_maps=res.clause_var_maps,
            program_renamed=res.program_renamed,
            meta={"profiles": [p.to_dict() for p in res.profiles]},
        )
    return _run


# ---------------------------------------------------------------------------
# Tier 1B: Argument-Swap Stress Test
# ---------------------------------------------------------------------------


def _extract_head_vars_for_pred(program_text: str, pred_name: str, arity: int) -> list[str] | None:
    prog = parse_program(program_text)
    for c in prog.clauses:
        if c.predicate == pred_name and c.arity == arity and isinstance(c.head, Compound):
            return [a.name if isinstance(a, Var) else a.format() for a in c.head.args]
    return None


def _is_directional_name_flip(orig_name: str, swap_name: str) -> bool:
    """Check whether swap_name genuinely reflects a directional flip relative to orig_name."""
    if orig_name == swap_name:
        return False
    o_toks = normalize_tokens(orig_name)
    s_toks = normalize_tokens(swap_name)
    # 1. Exact token reversal or prefix-pair swap (e.g., user_role <-> role_user,
    #    from_city_to_city_X <-> to_city_from_city_X, divisor_dividend <-> dividend_divisor)
    if len(o_toks) >= 2 and o_toks == list(reversed(s_toks)):
        return True
    if set(o_toks) == set(s_toks) and o_toks != s_toks:
        return True
    # 2. Explicit `rev_` / `inv_` directional toggle
    if orig_name == f"rev_{swap_name}" or swap_name == f"rev_{orig_name}":
        return True
    # 3. Opposing directional keywords (`from`/`to`, `source`/`target`, `in`/`contains`)
    if ("from" in o_toks and "to" in o_toks) and o_toks.index("from") != s_toks.index("from") if ("from" in s_toks) else False:
        return True
    return bool(
        "elem" in o_toks
        and "list" in o_toks
        and "elem" in s_toks
        and "list" in s_toks
        and (o_toks.index("elem") < o_toks.index("list"))
        != (s_toks.index("elem") < s_toks.index("list"))
    )


def _are_head_vars_swapped(orig_vars: list[str] | None, swap_vars: list[str] | None) -> bool:
    if not orig_vars or not swap_vars or len(orig_vars) != 2 or len(swap_vars) != 2:
        return False
    if orig_vars[0] != orig_vars[1] and swap_vars == [orig_vars[1], orig_vars[0]]:
        return True
    o0, o1 = normalize_tokens(orig_vars[0]), normalize_tokens(orig_vars[1])
    s0, s1 = normalize_tokens(swap_vars[0]), normalize_tokens(swap_vars[1])
    # Distinct head var roles that swapped places!
    return o0 != o1 and s0 == o1 and s1 == o0


def evaluate_argument_swap_stress(
    items: list[BenchmarkItem],
    namer_fn: NamerFn,
) -> dict[str, Any]:
    """Run the Tier 1B Argument-Swap Stress Test across all swapped variants in items."""
    total = 0
    changed_pred_name = 0
    directional_pred_flip = 0
    swapped_head_vars = 0
    cases: list[dict[str, Any]] = []

    for it in items:
        if not it.swapped_variants:
            continue
        exts = {f"{inv.symbol}/{inv.arity}": inv.sampled_pos_tuples for inv in it.invented_predicates}
        orig_out = namer_fn(it.program_abc, it.bias_pl, exts)

        for var in it.swapped_variants:
            sym_arity = var["swapped_symbol"]
            sym, ar_str = sym_arity.split("/")
            arity = int(ar_str)
            swapped_prog_abc = var["program_abc"]

            # Flip sampled tuples for the swapped symbol so extensional signal stays faithful
            swapped_exts = dict(exts)
            if sym_arity in swapped_exts:
                swapped_exts[sym_arity] = [
                    [t[1], t[0]] if len(t) == 2 else t for t in swapped_exts[sym_arity]
                ]
            swap_out = namer_fn(swapped_prog_abc, it.bias_pl, swapped_exts)

            orig_pname = orig_out.pred_map.get(sym, sym)
            swap_pname = swap_out.pred_map.get(sym, sym)

            orig_hvars = _extract_head_vars_for_pred(orig_out.program_renamed, orig_pname, arity)
            swap_hvars = _extract_head_vars_for_pred(swap_out.program_renamed, swap_pname, arity)

            name_changed = orig_pname != swap_pname
            dir_flip = _is_directional_name_flip(orig_pname, swap_pname)
            vars_swapped = _are_head_vars_swapped(orig_hvars, swap_hvars)

            total += 1
            changed_pred_name += int(name_changed)
            directional_pred_flip += int(dir_flip)
            swapped_head_vars += int(vars_swapped)
            cases.append(
                {
                    "item_id": it.id,
                    "symbol": sym_arity,
                    "orig_pred": orig_pname,
                    "swap_pred": swap_pname,
                    "orig_head_vars": orig_hvars,
                    "swap_head_vars": swap_hvars,
                    "name_changed": name_changed,
                    "directional_flip": dir_flip,
                    "head_vars_swapped": vars_swapped,
                }
            )

    return {
        "total_swaps": total,
        "name_sensitivity_rate": round(changed_pred_name / total, 4) if total else 0.0,
        "directional_flip_rate": round(directional_pred_flip / total, 4) if total else 0.0,
        "head_var_swap_rate": round(swapped_head_vars / total, 4) if total else 0.0,
        "cases": cases,
    }


# ---------------------------------------------------------------------------
# Tier 1A: Benchmark A (anonymized_gold) Evaluation
# ---------------------------------------------------------------------------


def evaluate_benchmark_a(
    items: list[BenchmarkItem],
    namer_fn: NamerFn,
    system_name: str,
) -> dict[str, Any]:
    """Evaluate a namer on Benchmark A (predicates, variables, singletons, swaps)."""
    pred_rows: list[dict[str, Any]] = []
    var_f1s: list[float] = []
    var_exacts: list[float] = []
    var_non_single_f1s: list[float] = []
    singleton_tp = singleton_fp = singleton_fn = 0
    parse_ok = 0

    for it in items:
        exts = {f"{inv.symbol}/{inv.arity}": inv.sampled_pos_tuples for inv in it.invented_predicates}
        out = namer_fn(it.program_abc, it.bias_pl, exts)

        # Verify renamed program parses cleanly
        try:
            parse_program(out.program_renamed)
            parse_ok += 1
        except (ValueError, TypeError):
            pass

        # 1. Predicate naming metrics
        for inv in it.invented_predicates:
            pred_name = out.pred_map.get(inv.symbol, inv.symbol)
            m_gold = subtoken_prf(pred_name, inv.gold_name or "")
            m_rel = subtoken_prf(pred_name, inv.gold_relational_name or "")
            m_lex = subtoken_prf(pred_name, inv.gold_lexical_name or "")
            best_f1 = max(m_gold["f1"], m_rel["f1"], m_lex["f1"])
            cos_rel = char_ngram_cosine(pred_name, inv.gold_relational_name or "")
            cos_gold = char_ngram_cosine(pred_name, inv.gold_name or "")
            pred_rows.append(
                {
                    "item_id": it.id,
                    "domain": it.domain,
                    "symbol": f"{inv.symbol}/{inv.arity}",
                    "predicted": pred_name,
                    "gold_name": inv.gold_name,
                    "gold_relational": inv.gold_relational_name,
                    "gold_lexical": inv.gold_lexical_name,
                    "f1_gold": m_gold["f1"],
                    "f1_relational": m_rel["f1"],
                    "f1_lexical": m_lex["f1"],
                    "best_f1": best_f1,
                    "cosine_best": max(cos_rel, cos_gold),
                    "exact_any": float(
                        pred_name in {inv.gold_name, inv.gold_relational_name, inv.gold_lexical_name}
                    ),
                }
            )

        # 2. Clause variable naming metrics (across ALL clauses in program)
        gold_vmaps = it.clause_var_gold_all or []
        for pred_vmap, gold_vmap in zip(out.clause_var_maps, gold_vmaps):
            for anon_v, gold_v in gold_vmap.items():
                pred_v = pred_vmap.get(anon_v, anon_v)
                scores = subtoken_prf(pred_v, gold_v)
                var_f1s.append(scores["f1"])
                var_exacts.append(scores["exact"])
                if gold_v == "_":
                    if pred_v == "_":
                        singleton_tp += 1
                    else:
                        singleton_fn += 1
                else:
                    var_non_single_f1s.append(scores["f1"])
                    if pred_v == "_":
                        singleton_fp += 1

    n_preds = len(pred_rows)
    s_prec = singleton_tp / (singleton_tp + singleton_fp) if (singleton_tp + singleton_fp) else 0.0
    s_rec = singleton_tp / (singleton_tp + singleton_fn) if (singleton_tp + singleton_fn) else 0.0
    s_f1 = (2 * s_prec * s_rec / (s_prec + s_rec)) if (s_prec + s_rec) else 0.0

    swap_eval = evaluate_argument_swap_stress(items, namer_fn)

    return {
        "system": system_name,
        "programs": len(items),
        "parse_valid_rate": round(parse_ok / len(items), 4) if items else 0.0,
        "predicates": {
            "count": n_preds,
            "mean_f1_gold": round(sum(r["f1_gold"] for r in pred_rows) / n_preds, 4),
            "mean_f1_relational": round(sum(r["f1_relational"] for r in pred_rows) / n_preds, 4),
            "mean_f1_lexical": round(sum(r["f1_lexical"] for r in pred_rows) / n_preds, 4),
            "mean_best_f1": round(sum(r["best_f1"] for r in pred_rows) / n_preds, 4),
            "mean_char_cosine": round(sum(r["cosine_best"] for r in pred_rows) / n_preds, 4),
            "exact_match_any_rate": round(sum(r["exact_any"] for r in pred_rows) / n_preds, 4),
        },
        "variables": {
            "total_slots": len(var_f1s),
            "mean_subtoken_f1": round(sum(var_f1s) / len(var_f1s), 4) if var_f1s else 0.0,
            "non_singleton_mean_f1": (
                round(sum(var_non_single_f1s) / len(var_non_single_f1s), 4)
                if var_non_single_f1s
                else 0.0
            ),
            "exact_match_rate": round(sum(var_exacts) / len(var_exacts), 4) if var_exacts else 0.0,
            "singleton_precision": round(s_prec, 4),
            "singleton_recall": round(s_rec, 4),
            "singleton_f1": round(s_f1, 4),
            "singleton_counts": {"tp": singleton_tp, "fp": singleton_fp, "fn": singleton_fn},
        },
        "argument_swap_stress": {
            k: v for k, v in swap_eval.items() if k != "cases"
        },
        "predicate_details": pred_rows,
        "swap_details": swap_eval["cases"],
    }


# ---------------------------------------------------------------------------
# Tier 1C: Benchmark B (popper_pi) Diagnostic & Ontological Audit Evaluation
# ---------------------------------------------------------------------------


def evaluate_benchmark_b_diagnostics(
    items: list[BenchmarkItem],
    namer_fn: NamerFn,
    system_name: str,
) -> dict[str, Any]:
    """Evaluate artifact detection, reversal detection, swap sensitivity, and outputs on Benchmark B."""
    art_tp = art_fp = art_fn = 0
    rev_tp = rev_fp = rev_fn = 0
    parse_ok = 0
    rows: list[dict[str, Any]] = []

    for it in items:
        exts = {f"{inv.symbol}/{inv.arity}": inv.sampled_pos_tuples for inv in it.invented_predicates}
        out = namer_fn(it.program_abc, it.bias_pl, exts)
        profiles, _ = analyze_invented_predicates(it.program_abc, it.bias_pl, exts)

        try:
            parse_program(out.program_renamed)
            parse_ok += 1
        except (ValueError, TypeError):
            pass

        for inv, prof in zip(it.invented_predicates, profiles):
            audit_cat = inv.audit_category or ""
            gold_is_artifact = audit_cat.startswith("artifact_")
            pred_is_artifact = prof.nameability_verdict == "artifact"
            if gold_is_artifact and pred_is_artifact:
                art_tp += 1
            elif not gold_is_artifact and pred_is_artifact:
                art_fp += 1
            elif gold_is_artifact and not pred_is_artifact:
                art_fn += 1

            # Evaluate reversal detection on coherent directional binary/ternary predicates
            if audit_cat in {
                "coherent_reversed_binary",
                "coherent_reversed_macro",
                "coherent_reversed_ternary",
                "coherent_canonical_binary",
                "coherent_canonical_macro",
            }:
                gold_is_rev = "_reversed_" in audit_cat
                pred_is_rev = prof.is_reversed_relative_to_bk
                if gold_is_rev and pred_is_rev:
                    rev_tp += 1
                elif not gold_is_rev and pred_is_rev:
                    rev_fp += 1
                elif gold_is_rev and not pred_is_rev:
                    rev_fn += 1

            rows.append(
                {
                    "item_id": it.id,
                    "domain": it.domain,
                    "symbol": f"{inv.symbol}/{inv.arity}",
                    "audit_category": audit_cat,
                    "predicted_name": out.pred_map.get(inv.symbol, inv.symbol),
                    "meta_constructor": prof.meta_constructor,
                    "owl_correspondence": prof.owl_correspondence,
                    "is_reversed_detected": prof.is_reversed_relative_to_bk,
                    "nameability_verdict": prof.nameability_verdict,
                    "canonical_arg_types": prof.canonical_arg_types,
                    "canonical_yall_adapter": prof.canonical_yall_adapter,
                    "program_renamed": out.program_renamed,
                }
            )

    def _prf(tp: int, fp: int, fn: int) -> dict[str, Any]:
        p = tp / (tp + fp) if (tp + fp) else 0.0
        r = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * p * r / (p + r)) if (p + r) else 0.0
        return {
            "precision": round(p, 4),
            "recall": round(r, 4),
            "f1": round(f1, 4),
            "tp": tp,
            "fp": fp,
            "fn": fn,
        }

    swap_eval = evaluate_argument_swap_stress(items, namer_fn)

    return {
        "system": system_name,
        "programs": len(items),
        "invented_predicates": len(rows),
        "parse_valid_rate": round(parse_ok / len(items), 4) if items else 0.0,
        "artifact_detection": _prf(art_tp, art_fp, art_fn),
        "reversal_detection_directional": _prf(rev_tp, rev_fp, rev_fn),
        "argument_swap_stress": {k: v for k, v in swap_eval.items() if k != "cases"},
        "details": rows,
        "swap_details": swap_eval["cases"],
    }


# ---------------------------------------------------------------------------
# Tier 2: SWI-Prolog Round-Trip Reconstruction Faithfulness Evaluator
# ---------------------------------------------------------------------------


@dataclasses.dataclass
class RoundTripResult:
    pred_name: str
    arity: int
    syntax_valid: bool
    tp: int
    fn: int
    tn: int
    fp: int
    precision: float
    recall: float
    f1: float
    exact_match: bool
    swapped_f1: float | None
    direction_error_detected: bool
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def evaluate_roundtrip_reconstruction(
    bk_code: str,
    reconstructed_code: str,
    reconstructed_pred: str,
    arity: int,
    true_pos_tuples: list[list[str]],
    true_neg_tuples: list[list[str]],
    timeout_sec: float = 15.0,
) -> RoundTripResult:
    """Evaluate a blind reconstructor's Prolog clauses against the true invented predicate extension.

    Detects:
    - Over-specification / hallucinated constraints (low recall, e.g., grandfather vs grandparent),
    - Under-specification (low precision, e.g., person_person vs parent),
    - Reversed argument direction (`direction_error_detected`: higher F1 on swapped `(B, A)` pairs!).
    """
    try:
        parse_program(reconstructed_code)
    except (ValueError, TypeError) as exc:
        return RoundTripResult(
            pred_name=reconstructed_pred,
            arity=arity,
            syntax_valid=False,
            tp=0,
            fn=len(true_pos_tuples),
            tn=len(true_neg_tuples),
            fp=0,
            precision=0.0,
            recall=0.0,
            f1=0.0,
            exact_match=False,
            swapped_f1=None,
            direction_error_detected=False,
            error=f"Syntax error: {exc}",
        )

    pos_goals = [f"{reconstructed_pred}({', '.join(t)})" for t in true_pos_tuples]
    neg_goals = [f"{reconstructed_pred}({', '.join(t)})" for t in true_neg_tuples]

    try:
        check = verify_program_examples(
            bk_code=bk_code,
            program_code=reconstructed_code,
            pos_examples=pos_goals,
            neg_examples=neg_goals,
            timeout_sec=timeout_sec,
        )
    except Exception as exc:  # noqa: BLE001
        return RoundTripResult(
            pred_name=reconstructed_pred,
            arity=arity,
            syntax_valid=False,
            tp=0,
            fn=len(true_pos_tuples),
            tn=len(true_neg_tuples),
            fp=0,
            precision=0.0,
            recall=0.0,
            f1=0.0,
            exact_match=False,
            swapped_f1=None,
            direction_error_detected=False,
            error=f"SWI-Prolog error: {exc}",
        )

    tp, fn, tn, fp = check["tp"], check["fn"], check["tn"], check["fp"]
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0

    # For binary predicates, also test swapped tuples `(B, A)` to diagnose reversed arguments!
    swapped_f1: float | None = None
    direction_error = False
    if arity == 2 and true_pos_tuples:
        swapped_pos_goals = [f"{reconstructed_pred}({t[1]}, {t[0]})" for t in true_pos_tuples if len(t) == 2]
        swapped_neg_goals = [f"{reconstructed_pred}({t[1]}, {t[0]})" for t in true_neg_tuples if len(t) == 2]
        try:
            sw_check = verify_program_examples(
                bk_code=bk_code,
                program_code=reconstructed_code,
                pos_examples=swapped_pos_goals,
                neg_examples=swapped_neg_goals,
                timeout_sec=timeout_sec,
            )
            stp, sfn, sfp = sw_check["tp"], sw_check["fn"], sw_check["fp"]
            sp = stp / (stp + sfp) if (stp + sfp) else 0.0
            sr = stp / (stp + sfn) if (stp + sfn) else 0.0
            swapped_f1 = round((2 * sp * sr / (sp + sr)) if (sp + sr) else 0.0, 4)
            if swapped_f1 > f1 + 0.15:
                direction_error = True
        except Exception:  # noqa: BLE001
            swapped_f1 = None

    return RoundTripResult(
        pred_name=reconstructed_pred,
        arity=arity,
        syntax_valid=True,
        tp=tp,
        fn=fn,
        tn=tn,
        fp=fp,
        precision=round(prec, 4),
        recall=round(rec, 4),
        f1=round(f1, 4),
        exact_match=(fn == 0 and fp == 0 and len(true_pos_tuples) > 0),
        swapped_f1=swapped_f1,
        direction_error_detected=direction_error,
    )
