"""Offline unit tests for Phase 3 LLM clients, caching, naming pipelines, and round-trip logic."""

from __future__ import annotations

from pathlib import Path

from predicate_naming.llm_clients import (
    DiskLLMCache,
    LLMResponse,
    MockLLMClient,
    extract_json_object,
)
from predicate_naming.llm_namer import (
    make_llm_namer,
    sanitize_clause_var_map,
    sanitize_pred_name,
)
from predicate_naming.prolog import parse_program, verify_program_examples
from predicate_naming.roundtrip import (
    run_blind_roundtrip_for_item,
    summarize_roundtrip_results,
)
from predicate_naming.schema import load_benchmark_items

REPO_ROOT = Path(__file__).resolve().parents[1]
POPPER_DATASET = REPO_ROOT / "benchmarks" / "popper_pi" / "dataset.json"


def test_extract_json_object_and_disk_cache(tmp_path: Path):
    raw = 'Here is the JSON:\n```json\n{"predicates": {"inv1": "child_parent"}}\n```'
    parsed = extract_json_object(raw)
    assert parsed == {"predicates": {"inv1": "child_parent"}}

    cache = DiskLLMCache(cache_dir=tmp_path)
    key = DiskLLMCache.make_key("gemini", "gemini-2.5-flash", "sys", "usr", 0.0, True)
    assert cache.get("gemini", "gemini-2.5-flash", key) is None

    resp = LLMResponse(
        text='{"predicates": {"inv1": "child_parent"}}',
        parsed_json={"predicates": {"inv1": "child_parent"}},
        provider="gemini",
        model="gemini-2.5-flash",
        input_tokens=100,
        output_tokens=20,
    )
    cache.put("gemini", "gemini-2.5-flash", key, resp)
    hit = cache.get("gemini", "gemini-2.5-flash", key)
    assert hit is not None
    assert hit.from_cache is True
    assert hit.parsed_json == {"predicates": {"inv1": "child_parent"}}


def test_sanitizers_prevent_shadowing_and_variable_collisions():
    assert sanitize_pred_name("parent/2", "fb", {"mother", "father"}) == "parent"
    assert sanitize_pred_name("mother", "fb", {"mother", "father"}) == "mother_2"
    assert sanitize_pred_name("can reach", "fb", set()) == "can_reach"
    assert sanitize_pred_name("ChildParent", "fb", set()) == "child_parent"

    clause = parse_program("grandparent(A, B) :- inv1(A, C), inv1(C, B).").clauses[0]
    # Try malicious LLM mapping: non-singleton C -> '_', and both A & B -> 'Person'
    vmap = sanitize_clause_var_map(
        clause,
        {"A": "Person", "B": "Person", "C": "_"},
        {"A": "FromPerson", "B": "ToPerson", "C": "MidPerson"},
    )
    assert vmap["C"] != "_"  # Non-singleton must NEVER become '_'!
    assert vmap["A"] != vmap["B"]  # Distinct vars must NEVER collide!
    assert len(set(vmap.values())) == 3


def test_predicate_only_and_neuro_symbolic_guarded_with_mock():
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
    bk = "mother(ann, amy). father(amy, bob)."

    # 1. Predicate-only leaves A, B, C untouched
    mock_po = MockLLMClient(lambda _s, _u: {"predicates": {"inv1": "parent"}})
    out_po = make_llm_namer(mock_po, "predicate_only")(prog, bias, {})
    assert out_po.pred_map["inv1"] == "parent"
    assert "parent(A, B) :- mother(B, A)." in out_po.program_renamed

    # 2. Neuro-symbolic guarded applies Functorial owl:inverseOf Canonicalize -> Name -> Reflect
    seen_prompts: list[str] = []

    def _ns_handler(_s: str, u: str) -> dict:
        seen_prompts.append(u)
        # LLM receives canonicalized FORWARD clauses (`inv1(A, B) :- mother(A, B)`)!
        return {
            "feitelson_3step": {
                "inv1": {
                    "step1_concepts_and_ordered_roles": "parent relation: (Parent, Child)",
                    "step2_lexical_words": "parent, child",
                    "step3_final_relational_name": "parent_child",
                }
            },
            "predicates": {"inv1": "parent_child"},
            "clause_vars": {
                "0": {"A": "Parent", "B": "Child"},
                "1": {"A": "Parent", "B": "Child"},
                "2": {"A": "Grandparent", "B": "Grandchild", "C": "Parent"},
            },
        }

    mock_ns = MockLLMClient(_ns_handler)
    out_ns = make_llm_namer(mock_ns, "neuro_symbolic_guarded")(prog, bias, {})
    assert "inv1(A, B) :- mother(A, B)." in seen_prompts[0]
    assert out_ns.pred_map["inv1"] == "child_parent"
    assert out_ns.meta["reflected_syms"] == ["inv1"]
    assert "child_parent(Child, Parent) :- mother(Parent, Child)." in out_ns.program_renamed
    assert "grandparent(Grandparent, Grandchild) :- child_parent(Grandchild, Parent), child_parent(Parent, Grandparent)." in out_ns.program_renamed

    # Verify exact SWI-Prolog equivalence of renamed program
    check = verify_program_examples(bk, out_ns.program_renamed, ["grandparent(ann, bob)"], ["grandparent(bob, ann)"])
    assert check["tp"] == 1 and check["fp"] == 0


def test_functorial_reflection_ternary_and_non_compound():
    prog = """
    inv1(A, B, C) :- sold(B, A, C).
    bought_item(A, B, C) :- inv1(A, B, C).
    """
    bias = """
    head_pred(bought_item,3).
    body_pred(sold,3).
    type(bought_item,(person,person,item)).
    type(sold,(person,person,item)).
    """
    seen: list[str] = []

    def _handler(_s: str, u: str) -> dict:
        seen.append(u)
        return {
            "predicates": {"inv1": "seller_buyer_item"},
            "clause_vars": {
                "0": {"A": "Seller", "B": "Buyer", "C": "Item"},
                "1": {"A": "Buyer", "B": "Seller", "C": "Item"},
            },
        }

    out = make_llm_namer(MockLLMClient(_handler), "neuro_symbolic_guarded")(prog, bias, {})
    assert "inv1(A, B, C) :- sold(A, B, C)." in seen[0]
    assert out.pred_map["inv1"] == "buyer_seller_item"
    assert "buyer_seller_item(Buyer, Seller, Item) :- sold(Seller, Buyer, Item)." in out.program_renamed


def test_bfo_variable_type_disjointness_guardrail():
    prog = """
    inv2(A) :- item_in(A, B), high_value(B).
    priority_customer(A) :- ordered(A, B), inv2(B).
    """
    bias = """
    head_pred(priority_customer,1).
    body_pred(ordered,2).
    body_pred(item_in,2).
    body_pred(high_value,1).
    type(priority_customer,(customer,)).
    type(ordered,(customer,order)).
    type(item_in,(order,item)).
    type(high_value,(item,)).
    """
    # Malicious/confused LLM misnames `order` variable A in inv2 as `Customer`
    mock = MockLLMClient(
        lambda _s, _u: {
            "predicates": {"inv2": "order_with_high_value"},
            "clause_vars": {
                "0": {"A": "Customer", "B": "ValuableItem"},
                "1": {"A": "Customer", "B": "PriorityOrder"},
            },
        }
    )
    out = make_llm_namer(mock, "neuro_symbolic_guarded")(prog, bias, {})
    # Guardrail blocks `Customer` for `order` slot A and falls back to `Order`
    assert out.clause_var_maps[0]["A"] == "Order"
    # Non-clashing semantic refinements are preserved!
    assert out.clause_var_maps[0]["B"] == "ValuableItem"
    assert out.clause_var_maps[1]["B"] == "PriorityOrder"
    assert len(out.meta["bfo_var_type_fixes"]) == 1
    assert out.meta["bfo_var_type_fixes"][0]["rejected_name"] == "Customer"


def test_neuro_symbolic_guarded_abstains_on_zendo_artifact():
    items = load_benchmark_items(POPPER_DATASET)
    zendo = next(it for it in items if it.id == "popper_pi/builtin_zendo1_pi_split")

    called = {"n": 0}

    def _should_not_be_called(_s: str, _u: str) -> dict:
        called["n"] += 1
        return {"predicates": {"inv1": "hallucinated_red_piece"}}

    mock = MockLLMClient(_should_not_be_called)
    out = make_llm_namer(mock, "neuro_symbolic_guarded")(zendo.program_abc, zendo.bias_pl, {})
    assert called["n"] == 0  # Guardrail abstained before calling LLM!
    assert out.pred_map["inv1"].startswith("artifact_type_clash_")
    assert out.meta["abstained_all_artifacts"] is True


def test_blind_roundtrip_runner_with_mock():
    items = load_benchmark_items(POPPER_DATASET)
    gp = next(it for it in items if it.id == "popper_pi/kinship_grandparent_typed")
    bk_code = (REPO_ROOT / gp.bk_path).read_text(encoding="utf-8")

    # Good relational name -> faithful reconstruction
    good_namer = MockLLMClient(
        lambda _s, _u: {
            "predicates": {"inv1": "child_parent"},
            "clause_vars": {
                "0": {"A": "Child", "B": "Parent"},
                "1": {"A": "Child", "B": "Parent"},
                "2": {"A": "Grandparent", "B": "Grandchild", "C": "Parent"},
            },
        }
    )
    good_pred = make_llm_namer(good_namer, "joint_relational")(gp.program_abc, gp.bias_pl, {})
    blind_ok = MockLLMClient(
        lambda _s, _u: {
            "prolog_clauses": "child_parent(Child, Parent) :- mother(Parent, Child).\nchild_parent(Child, Parent) :- father(Parent, Child)."
        }
    )
    rows_ok = run_blind_roundtrip_for_item(gp, bk_code, good_pred, blind_ok)
    summary_ok = summarize_roundtrip_results(rows_ok)
    assert summary_ok["mean_f1"] == 1.0
    assert summary_ok["direction_error_rate"] == 0.0

    # Bad lexical name `parent(A, B)` -> blind reconstructor writes forward parent -> direction_error_detected!
    bad_namer = MockLLMClient(lambda _s, _u: {"predicates": {"inv1": "parent"}})
    bad_pred = make_llm_namer(bad_namer, "predicate_only")(gp.program_abc, gp.bias_pl, {})
    blind_rev = MockLLMClient(
        lambda _s, _u: {
            "prolog_clauses": "parent(A, B) :- mother(A, B).\nparent(A, B) :- father(A, B)."
        }
    )
    rows_bad = run_blind_roundtrip_for_item(gp, bk_code, bad_pred, blind_rev)
    summary_bad = summarize_roundtrip_results(rows_bad)
    assert summary_bad["mean_f1"] == 0.0
    assert summary_bad["direction_error_rate"] == 1.0
