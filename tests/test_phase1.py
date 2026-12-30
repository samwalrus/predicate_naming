"""Unit and integrity tests for Phase 1 Prolog utilities and benchmarks."""

from __future__ import annotations

from pathlib import Path

from predicate_naming.prolog import (
    alpha_rename_program,
    anonymize_program,
    parse_bias,
    parse_program,
    swap_predicate_args,
    verify_program_examples,
)
from predicate_naming.schema import load_benchmark_items

REPO_ROOT = Path(__file__).resolve().parents[1]
GOLD_DATASET = REPO_ROOT / "benchmarks" / "anonymized_gold" / "dataset.json"
POPPER_DATASET = REPO_ROOT / "benchmarks" / "popper_pi" / "dataset.json"


def test_parse_and_anonymize_lists_and_arithmetic():
    src = """
    % Tail-recursive sum
    sum_acc([], Total, Total).
    sum_acc([Num|Nums], Acc, Total) :- NextAcc is Acc + Num, sum_acc(Nums, NextAcc, Total).
    list_sum(Nums, Total) :- sum_acc(Nums, 0, Total).
    """
    prog = parse_program(src)
    assert len(prog.clauses) == 3

    res = anonymize_program(prog, [("sum_acc", 3)], style="abc", expand_anonymous=True)
    assert res.pred_map_anon_to_gold == {"inv1": "sum_acc"}
    assert "inv1([], A, A)." in res.program_anon.format()
    assert res.clause_var_maps[0] == {"A": "Total"}
    assert res.clause_var_maps[1]["A"] == "Num"
    assert res.clause_var_maps[1]["B"] == "Nums"
    assert res.clause_var_maps[1]["C"] == "Acc"
    assert res.clause_var_maps[1]["D"] == "Total"
    assert res.clause_var_maps[1]["E"] == "NextAcc"

    check = verify_program_examples(
        bk_code="",
        program_code=res.program_anon.format(),
        pos_examples=["list_sum([1, 2, 3], 6)", "list_sum([], 0)"],
        neg_examples=["list_sum([1, 2], 5)"],
    )
    assert check["tp"] == 2 and check["fn"] == 0 and check["fp"] == 0


def test_anonymize_expands_singletons():
    src = """
    drop_two([_,_|Tail], Tail).
    drop_four(List, Rest) :- drop_two(List, Mid), drop_two(Mid, Rest).
    """
    prog = parse_program(src)
    res = anonymize_program(prog, [("drop_two", 2)], style="abc", expand_anonymous=True)
    assert res.clause_var_maps[0] == {"A": "_", "B": "_", "C": "Tail"}
    assert "inv1([A, B|C], C)." in res.program_anon.format()


def test_swap_predicate_args_preserves_target_semantics():
    src = """
    inv1(A, B) :- mother(A, B).
    inv1(A, B) :- father(A, B).
    grandparent(A, B) :- inv1(A, C), inv1(C, B).
    """
    bk = "mother(ann, amy). father(amy, bob)."
    prog = parse_program(src)
    swapped = swap_predicate_args(prog, "inv1", 2, 0, 1)
    swapped_abc, _ = alpha_rename_program(swapped, style="abc")

    # Head args swapped -> inv1(A, B) :- mother(B, A).
    assert "inv1(A, B) :- mother(B, A)." in swapped_abc.format()
    check = verify_program_examples(
        bk_code=bk,
        program_code=swapped_abc.format(),
        pos_examples=["grandparent(ann, bob)"],
        neg_examples=["grandparent(bob, ann)", "grandparent(ann, amy)"],
    )
    assert check["tp"] == 1 and check["fp"] == 0


def test_parse_bias():
    bias_txt = """
    % sample bias
    enable_pi.
    max_vars(4).
    max_body(3).
    max_clauses(3).
    head_pred(grandparent,2).
    body_pred(mother,2).
    body_pred(father,2).
    type(grandparent,(person,person)).
    type(mother,(person,person)).
    type(father,(person,person)).
    direction(grandparent,(in,out)).
    """
    spec = parse_bias(bias_txt)
    assert spec.enable_pi is True
    assert spec.enable_recursion is False
    assert spec.max_vars == 4
    assert spec.head_pred == ("grandparent", 2)
    assert ("mother", 2) in spec.body_preds
    assert spec.types["grandparent"] == ["person", "person"]
    assert spec.directions["grandparent"] == ["in", "out"]


def test_anonymized_gold_benchmark_integrity():
    assert GOLD_DATASET.exists(), "Run scripts/build_anonymized_gold.py first"
    items = load_benchmark_items(GOLD_DATASET)
    assert len(items) >= 50
    domains = {it.domain for it in items}
    assert len(domains) >= 7

    total_helpers = 0
    total_swaps = 0
    for it in items:
        assert it.benchmark == "anonymized_gold"
        assert it.program_gold is not None
        parse_program(it.program_abc)
        parse_program(it.program_gold)
        assert len(it.invented_predicates) >= 1
        for inv in it.invented_predicates:
            total_helpers += 1
            assert inv.symbol.startswith("inv")
            assert inv.gold_name
            assert inv.gold_relational_name
            assert inv.gold_lexical_name
            assert inv.clause_var_gold and len(inv.clause_var_gold) == len(inv.clauses_abc)
            assert len(inv.sampled_pos_tuples) >= 1, f"{it.id} missing pos extensions"
        total_swaps += len(it.swapped_variants)
    assert total_helpers >= 60
    assert total_swaps >= 25


def test_popper_pi_benchmark_integrity():
    assert POPPER_DATASET.exists(), "Run scripts/collect_popper_pi.py first"
    items = load_benchmark_items(POPPER_DATASET)
    assert len(items) >= 20
    domains = {it.domain for it in items}
    assert len(domains) >= 5

    for it in items:
        assert it.benchmark == "popper_pi"
        parse_program(it.program_abc)
        assert len(it.invented_predicates) >= 1
        assert it.popper_stats is not None
        score = it.popper_stats["score"]
        assert score["precision"] == 1.0 and score["recall"] == 1.0
        for inv in it.invented_predicates:
            assert inv.symbol.startswith("inv")
            assert len(inv.clauses_abc) >= 1
            assert len(inv.call_sites_abc) >= 1
