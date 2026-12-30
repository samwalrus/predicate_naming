"""Unit and regression tests for Phase 2 meta-analyzer, symbolic namer, and Tier 1-2 harness."""

from __future__ import annotations

from pathlib import Path

from predicate_naming.eval_harness import (
    char_ngram_cosine,
    evaluate_benchmark_a,
    evaluate_benchmark_b_diagnostics,
    evaluate_roundtrip_reconstruction,
    make_symbolic_namer,
    raw_ilp_namer,
    subtoken_prf,
)
from predicate_naming.meta_analyzer import analyze_invented_predicates
from predicate_naming.schema import load_benchmark_items
from predicate_naming.symbolic_namer import name_program_symbolically

REPO_ROOT = Path(__file__).resolve().parents[1]
GOLD_DATASET = REPO_ROOT / "benchmarks" / "anonymized_gold" / "dataset.json"
POPPER_DATASET = REPO_ROOT / "benchmarks" / "popper_pi" / "dataset.json"


def test_meta_analyzer_catches_zendo_type_clash():
    prog = """
    zendo(A) :- piece(A, B), inv1(B), contact(C, B).
    inv1(A) :- upright(A), contact(A, B), red(A).
    inv1(A) :- red(B), piece(A, B), rhs(B).
    inv1(A) :- lhs(A), contact(A, B), red(A).
    """
    bias = """
    head_pred(zendo,1).
    body_pred(piece,2).
    body_pred(contact,2).
    body_pred(red,1).
    body_pred(upright,1).
    body_pred(lhs,1).
    body_pred(rhs,1).
    type(zendo,(state,)).
    type(piece,(state,piece)).
    type(contact,(piece,piece)).
    type(red,(piece,)).
    type(upright,(piece,)).
    type(lhs,(piece,)).
    type(rhs,(piece,)).
    """
    profiles, _ = analyze_invented_predicates(prog, bias)
    assert len(profiles) == 1
    p = profiles[0]
    assert p.has_type_clash is True
    assert p.meta_constructor == "incoherent_type_clash"
    assert p.nameability_verdict == "artifact"
    assert set(p.inferred_arg_types[0]) == {"piece", "state"}

    named = name_program_symbolically(prog, bias, style="relational")
    assert named.pred_map["inv1"].startswith("artifact_type_clash_")


def test_meta_analyzer_catches_disconnected_overfit_artifact():
    prog = """
    inv1(A, B) :- mother(B, A).
    inv1(A, B) :- father(B, C), father(C, A).
    descendant(A, B) :- inv1(C, B), inv1(A, D).
    """
    bias = """
    head_pred(descendant,2).
    body_pred(mother,2).
    body_pred(father,2).
    type(descendant,(person,person)).
    type(mother,(person,person)).
    type(father,(person,person)).
    """
    profiles, _ = analyze_invented_predicates(prog, bias)
    p = profiles[0]
    assert p.nameability_verdict == "artifact"
    assert p.downstream_role["has_disconnected_caller_join"] is True
    assert p.downstream_role["has_heterogeneous_clauses"] is True


def test_symbolic_namer_handles_reversed_cross_type_and_ternary():
    prog = """
    inv1(A, B) :- direct_role(B, A).
    inv1(A, B) :- temp_role(B, A).
    can_access(A, B) :- inv1(C, A), write_perm(C, B).
    """
    bias = """
    head_pred(can_access,2).
    body_pred(direct_role,2).
    body_pred(temp_role,2).
    body_pred(write_perm,2).
    type(can_access,(user,resource)).
    type(direct_role,(user,role)).
    type(temp_role,(user,role)).
    type(write_perm,(role,resource)).
    """
    res = name_program_symbolically(prog, bias, style="relational")
    assert res.pred_map["inv1"] == "role_user"
    assert res.profiles[0].is_reversed_relative_to_bk is True
    assert "role_user(Role, User) :- direct_role(User, Role)." in res.program_renamed
    assert "can_access(User, Resource) :- role_user(Role, User), write_perm(Role, Resource)." in res.program_renamed
    assert res.profiles[0].canonical_yall_adapter == "[A, B] >> inv1_canonical(B, A)"


def test_symbolic_namer_inversion_aware_caller_vars():
    prog = """
    inv1(A, B) :- mother(B, A).
    inv1(A, B) :- father(B, A).
    grandparent(A, B) :- inv1(B, C), inv1(C, A).
    """
    bias = """
    head_pred(grandparent,2).
    body_pred(mother,2).
    body_pred(father,2).
    type(grandparent,(person,person)).
    type(mother,(person,person)).
    type(father,(person,person)).
    """
    res = name_program_symbolically(prog, bias, style="relational")
    # Caller grandparent(A, B) should map A -> FromPerson (grandparent), B -> ToPerson (grandchild)
    assert "grandparent(FromPerson, ToPerson) :-" in res.program_renamed


def test_subtoken_and_cosine_metrics():
    assert subtoken_prf("role_user", "role_user")["f1"] == 1.0
    assert subtoken_prf("Elems", "Elem")["f1"] == 1.0
    assert subtoken_prf("Car1", "Car2")["f1"] == 1.0
    assert subtoken_prf("inv1", "parent_child")["f1"] == 0.0
    assert char_ngram_cosine("role_user", "role_user") == 1.0
    assert char_ngram_cosine("user_role", "role_user") > 0.5


def test_tier2_roundtrip_faithfulness_diagnoses_all_error_modes():
    bk = """
    mother(ann, amy). mother(amy, amelia).
    father(steve, amy). father(gavin, amelia).
    """
    pos = [["amelia", "amy"], ["amelia", "gavin"], ["amy", "ann"], ["amy", "steve"]]
    neg = [["amy", "amelia"], ["gavin", "amelia"], ["ann", "amy"], ["steve", "amy"]]

    # 1. Exact faithful reconstruction (child_parent)
    r_exact = evaluate_roundtrip_reconstruction(
        bk_code=bk,
        reconstructed_code="child_parent(C, P) :- mother(P, C).\nchild_parent(C, P) :- father(P, C).",
        reconstructed_pred="child_parent",
        arity=2,
        true_pos_tuples=pos,
        true_neg_tuples=neg,
    )
    assert r_exact.exact_match is True and r_exact.f1 == 1.0 and not r_exact.direction_error_detected

    # 2. Reversed argument direction (naive LLM reconstructed parent(P, C) instead of child_parent(C, P)!)
    r_rev = evaluate_roundtrip_reconstruction(
        bk_code=bk,
        reconstructed_code="parent(P, C) :- mother(P, C).\nparent(P, C) :- father(P, C).",
        reconstructed_pred="parent",
        arity=2,
        true_pos_tuples=pos,
        true_neg_tuples=neg,
    )
    assert r_rev.f1 == 0.0
    assert r_rev.swapped_f1 == 1.0
    assert r_rev.direction_error_detected is True

    # 3. Over-specification / hallucinated constraint (only father, misses mothers -> recall 0.5)
    r_over = evaluate_roundtrip_reconstruction(
        bk_code=bk,
        reconstructed_code="child_father(C, P) :- father(P, C).",
        reconstructed_pred="child_father",
        arity=2,
        true_pos_tuples=pos,
        true_neg_tuples=neg,
    )
    assert r_over.precision == 1.0
    assert r_over.recall == 0.5
    assert r_over.exact_match is False


def test_phase2_baselines_on_benchmarks_a_and_b():
    gold_items = load_benchmark_items(GOLD_DATASET)
    popper_items = load_benchmark_items(POPPER_DATASET)

    raw_a = evaluate_benchmark_a(gold_items, raw_ilp_namer, "raw_ilp")
    sym_a = evaluate_benchmark_a(gold_items, make_symbolic_namer("relational"), "symbolic_relational")

    assert sym_a["parse_valid_rate"] == 1.0
    assert sym_a["predicates"]["mean_best_f1"] > raw_a["predicates"]["mean_best_f1"] + 0.35
    assert sym_a["variables"]["mean_subtoken_f1"] > raw_a["variables"]["mean_subtoken_f1"] + 0.40
    assert sym_a["variables"]["singleton_f1"] >= 0.85
    assert raw_a["argument_swap_stress"]["directional_flip_rate"] == 0.0
    assert sym_a["argument_swap_stress"]["directional_flip_rate"] >= 0.90

    sym_b = evaluate_benchmark_b_diagnostics(
        popper_items, make_symbolic_namer("relational"), "symbolic_relational"
    )
    assert sym_b["parse_valid_rate"] == 1.0
    assert sym_b["artifact_detection"]["f1"] == 1.0
    assert sym_b["reversal_detection_directional"]["f1"] == 1.0
    assert sym_b["argument_swap_stress"]["directional_flip_rate"] >= 0.90
