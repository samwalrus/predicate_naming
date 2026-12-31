"""Build and SWI-Prolog-verify the Phase 4 human behavioral study dataset (`study/study_data.{json,js}`).

Extracts real Popper-PI Benchmark B programs and cached Phase 2/3 outputs across four
conditions (`raw_ilp`, `predicate_only`, `neuro_symbolic`, `neuro_symbolic_le`) plus
`symbolic_relational` for blind preference comparison, verifies EVERY Query Prediction
option and EVERY Bug-Spotting clause (clean vs. buggy) directly in SWI-Prolog, and
writes both `study/study_data.json` and `study/study_data.js` (so `study/index.html`
works seamlessly both on GitHub Pages and offline via `file://`).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

from predicate_naming.eval_harness import (
    NamerPrediction,
    make_symbolic_namer,
    raw_ilp_namer,
)
from predicate_naming.llm_clients import DiskLLMCache, OllamaClient
from predicate_naming.llm_namer import apply_naming_to_program, make_llm_namer
from predicate_naming.logical_english import compile_logical_english_entries
from predicate_naming.prolog import (
    Clause,
    Compound,
    Program,
    parse_program,
    verify_program_examples,
)
from predicate_naming.schema import BenchmarkItem, load_benchmark_items

POPPER_DATASET = REPO_ROOT / "benchmarks" / "popper_pi" / "dataset.json"
STUDY_DIR = REPO_ROOT / "study"

# Balanced 4x4 Williams/Latin square over the 4 main conditions
CONDITIONS = ["raw_ilp", "predicate_only", "neuro_symbolic", "neuro_symbolic_le"]
LATIN_SQUARE = [
    ["raw_ilp", "predicate_only", "neuro_symbolic", "neuro_symbolic_le"],
    ["predicate_only", "neuro_symbolic", "neuro_symbolic_le", "raw_ilp"],
    ["neuro_symbolic", "neuro_symbolic_le", "raw_ilp", "predicate_only"],
    ["neuro_symbolic_le", "raw_ilp", "predicate_only", "neuro_symbolic"],
]


def _render_bundle(
    item: BenchmarkItem,
    namers: dict[str, Any],
) -> dict[str, dict[str, Any]]:
    """Run all namers on `item` and attach deterministic zero-ontology LE glosses."""
    exts = {f"{inv.symbol}/{inv.arity}": inv.sampled_pos_tuples for inv in item.invented_predicates}
    out: dict[str, dict[str, Any]] = {}
    for cond in ["raw_ilp", "predicate_only", "joint_relational", "symbolic_relational", "neuro_symbolic"]:
        pred: NamerPrediction = namers[cond](item.program_abc, item.bias_pl, exts)
        entries = compile_logical_english_entries(
            program_abc=item.program_abc,
            bias_pl=item.bias_pl,
            prediction=pred,
            extensions=exts,
            ontology_templates=None,
            cite_symbols=False,
        )
        out[cond] = {
            "program": pred.program_renamed,
            "clauses": [c.format() for c in parse_program(pred.program_renamed).clauses],
            "pred_map": pred.pred_map,
            "clause_var_maps": pred.clause_var_maps,
            "glosses": [
                {
                    "key": e.key,
                    "signature": e.signature,
                    "owl_correspondence": e.owl_correspondence,
                    "nameability_verdict": e.nameability_verdict,
                    "logical_english": e.logical_english,
                    "direction_note": e.direction_note,
                    "artifact_warning": e.artifact_warning,
                }
                for e in entries
            ],
        }
    # `neuro_symbolic_le` shares the exact same program as `neuro_symbolic`, enabling interactive LE glosses
    out["neuro_symbolic_le"] = dict(out["neuro_symbolic"])
    return out


def _assert_qp_item_verified(
    item_id: str,
    facts: str,
    options: list[dict[str, Any]],
    variants: dict[str, dict[str, Any]],
) -> None:
    """Assert via SWI-Prolog that exactly 1 option is true and 3 are false across every condition."""
    pos = [o["query"] for o in options if o["is_correct"]]
    neg = [o["query"] for o in options if not o["is_correct"]]
    assert len(pos) == 1 and len(neg) == 3, f"{item_id}: expected 1 correct + 3 distractors"
    for cond in CONDITIONS:
        check = verify_program_examples(facts, variants[cond]["program"], pos, neg)
        assert check["tp"] == 1 and check["fp"] == 0 and check["fn"] == 0, (
            f"SWI-Prolog QP verification failed on {item_id} ({cond}): {check}"
        )


def _swap_two_args_in_compound(term: Any, functor: str, arity: int) -> Any:
    """Swap args (0, 1) of every Compound(functor, arity) inside `term`."""
    if isinstance(term, Compound):
        new_args = [_swap_two_args_in_compound(a, functor, arity) for a in term.args]
        if term.functor == functor and term.arity == arity and arity >= 2:
            new_args[0], new_args[1] = new_args[1], new_args[0]
        return Compound(term.functor, tuple(new_args))
    return term


def _mutate_buggy_program(
    program_abc: str,
    bug_kind: str,
) -> tuple[str, int]:
    """Inject a single surgical, realistic logic bug into `program_abc`.

    Returns `(buggy_program_abc, buggy_clause_1based_index)`.
    """
    prog = parse_program(program_abc)
    clauses = list(prog.clauses)

    if bug_kind == "kinship_caller_swap":
        # Clause 3: grandparent(A, B) :- inv1(B, C), inv1(C, A).
        # Bug: swap args of BOTH inv1 calls -> inv1(A, C), inv1(C, B) (reverses grandparent!)
        idx = next(i for i, c in enumerate(clauses) if c.predicate == "grandparent")
        c = clauses[idx]
        new_body = tuple(_swap_two_args_in_compound(lit, "inv1", 2) for lit in c.body)
        # Keep natural forward ordering inv1(A, C), inv1(C, B)
        if len(new_body) == 2:
            new_body = (new_body[1], new_body[0])
        clauses[idx] = Clause(head=c.head, body=new_body)
        return Program(tuple(clauses)).format(), idx + 1

    if bug_kind == "four_hop_join_break":
        # Clause 2: four_hop(A, B) :- inv1(C, A), inv1(B, C).
        # Bug: swap first call inv1(C, A) -> inv1(A, C) so A and B share common predecessor instead of chaining!
        idx = next(i for i, c in enumerate(clauses) if c.predicate == "four_hop")
        c = clauses[idx]
        b0 = _swap_two_args_in_compound(c.body[0], "inv1", 2)
        clauses[idx] = Clause(head=c.head, body=(b0, c.body[1]))
        return Program(tuple(clauses)).format(), idx + 1

    if bug_kind == "robot_move_up_swap":
        # Clause 2: inv1(A, B) :- move_up(C, B), move_right(A, C).
        # Bug: swap move_up(C, B) -> move_up(B, C) (moves down instead of up!)
        idx = next(i for i, c in enumerate(clauses) if c.predicate == "inv1")
        c = clauses[idx]
        new_body = tuple(_swap_two_args_in_compound(lit, "move_up", 2) for lit in c.body)
        clauses[idx] = Clause(head=c.head, body=new_body)
        return Program(tuple(clauses)).format(), idx + 1

    if bug_kind == "clean":
        return program_abc, 0

    raise ValueError(f"Unknown bug_kind: {bug_kind}")


def _render_bug_bundle(
    item: BenchmarkItem,
    bug_kind: str,
    namers: dict[str, Any],
    test_facts: str,
    spec_pos: list[str],
    spec_neg: list[str],
) -> tuple[dict[str, dict[str, Any]], int]:
    """Apply identical naming maps to the buggy AST and verify bug vs. clean in SWI-Prolog."""
    exts = {f"{inv.symbol}/{inv.arity}": inv.sampled_pos_tuples for inv in item.invented_predicates}
    buggy_abc, buggy_clause_1idx = _mutate_buggy_program(item.program_abc, bug_kind)
    buggy_prog_ast = parse_program(buggy_abc)

    # First verify unbugged program satisfies the spec 100%
    orig_check = verify_program_examples(test_facts, item.program_abc, spec_pos, spec_neg)
    assert orig_check["fn"] == 0 and orig_check["fp"] == 0, (
        f"Clean spec check failed for {item.id}: {orig_check}"
    )

    out: dict[str, dict[str, Any]] = {}
    for cond in ["raw_ilp", "predicate_only", "neuro_symbolic"]:
        orig_pred: NamerPrediction = namers[cond](item.program_abc, item.bias_pl, exts)
        # Apply the EXACT same predicate & clause variable maps to the mutated AST so
        # participants see the exact same naming style with ONLY the surgical bug injected!
        buggy_renamed = apply_naming_to_program(
            buggy_prog_ast, orig_pred.pred_map, orig_pred.clause_var_maps
        )
        buggy_pred = NamerPrediction(
            pred_map=orig_pred.pred_map,
            clause_var_maps=orig_pred.clause_var_maps,
            program_renamed=buggy_renamed,
        )
        # Compile LE gloss directly from the actual (buggy or clean) program AST!
        entries = compile_logical_english_entries(
            program_abc=buggy_abc,
            bias_pl=item.bias_pl,
            prediction=buggy_pred,
            extensions=exts,
            ontology_templates=None,
            cite_symbols=False,
        )

        # SWI-Prolog verify that buggy programs FAIL spec while clean control PASSES spec!
        chk = verify_program_examples(test_facts, buggy_renamed, spec_pos, spec_neg)
        if bug_kind == "clean":
            assert chk["fn"] == 0 and chk["fp"] == 0, (
                f"Clean control {item.id} ({cond}) failed spec: {chk}"
            )
        else:
            assert chk["fn"] > 0 or chk["fp"] > 0, (
                f"Injected bug in {item.id} ({cond}) did not break spec: {chk}"
            )

        out[cond] = {
            "program": buggy_renamed,
            "clauses": [c.format() for c in parse_program(buggy_renamed).clauses],
            "pred_map": orig_pred.pred_map,
            "glosses": [
                {
                    "key": e.key,
                    "signature": e.signature,
                    "owl_correspondence": e.owl_correspondence,
                    "nameability_verdict": e.nameability_verdict,
                    "logical_english": e.logical_english,
                    "direction_note": e.direction_note,
                    "artifact_warning": e.artifact_warning,
                }
                for e in entries
            ],
        }
    out["neuro_symbolic_le"] = dict(out["neuro_symbolic"])
    return out, buggy_clause_1idx


def main() -> None:
    items = {it.id: it for it in load_benchmark_items(POPPER_DATASET)}
    cache = DiskLLMCache()
    # All 14B outputs are already cached in `results/llm_cache/`; zero live API calls needed!
    client14 = OllamaClient(model="qwen2.5-coder:14b", temperature=0.0, num_predict=1024, cache=cache)
    namers = {
        "raw_ilp": raw_ilp_namer,
        "predicate_only": make_llm_namer(client14, "predicate_only"),
        "joint_relational": make_llm_namer(client14, "joint_relational"),
        "symbolic_relational": make_symbolic_namer("relational"),
        "neuro_symbolic": make_llm_namer(client14, "neuro_symbolic_guarded"),
    }

    # ------------------------------------------------------------------
    # BLOCK 1: QUERY PREDICTION (4 real Popper-PI items, 4x4 Latin square)
    # ------------------------------------------------------------------
    qp_specs = [
        {
            "id": "qp_access",
            "source_id": "popper_pi/db_access_control",
            "title": "Access Control Permissions",
            "domain": "Access Control (RBAC)",
            "facts": (
                "direct_role(alice, admin).\n"
                "temp_role(bob, reviewer).\n"
                "write_perm(admin, prod_db).\n"
                "read_perm(reviewer, staging_log).\n"
                "read_perm(ops, prod_db)."
            ),
            "fact_glossary": (
                "`direct_role(User, Role)` / `temp_role(User, Role)`: User holds Role. "
                "`read_perm(Role, Resource)` / `write_perm(Role, Resource)`: Role grants permission on Resource."
            ),
            "options": [
                {"query": "can_access(bob, staging_log)", "is_correct": True},
                {"query": "can_access(staging_log, bob)", "is_correct": False},
                {"query": "can_access(bob, prod_db)", "is_correct": False},
                {"query": "can_access(admin, prod_db)", "is_correct": False},
            ],
            "explanation": (
                "Popper invented the helper in reversed order (`Role, User`). "
                "Since `temp_role(bob, reviewer)` and `read_perm(reviewer, staging_log)` hold, "
                "`can_access(bob, staging_log)` succeeds."
            ),
        },
        {
            "id": "qp_vendor",
            "source_id": "popper_pi/db_vendor_supply_double_pi",
            "title": "Vendor Supply Chain",
            "domain": "Supply Chain",
            "facts": (
                "primary_vendor(acme, alpha).\n"
                "backup_vendor(globex, beta).\n"
                "manufactures(alpha, bolt).\n"
                "distributes(beta, sensor).\n"
                "manufactures(gamma, valve)."
            ),
            "fact_glossary": (
                "`primary_vendor(Client, Vendor)` / `backup_vendor(Client, Vendor)`: Client buys from Vendor. "
                "`manufactures(Vendor, Item)` / `distributes(Vendor, Item)`: Vendor supplies Item."
            ),
            "options": [
                {"query": "can_source(globex, sensor)", "is_correct": True},
                {"query": "can_source(sensor, globex)", "is_correct": False},
                {"query": "can_source(beta, sensor)", "is_correct": False},
                {"query": "can_source(acme, sensor)", "is_correct": False},
            ],
            "explanation": (
                "The helper relates `(Vendor, Client)` in reversed order relative to `backup_vendor(Client, Vendor)`. "
                "Because `backup_vendor(globex, beta)` and `distributes(beta, sensor)` hold, `can_source(globex, sensor)` succeeds."
            ),
        },
        {
            "id": "qp_trade",
            "source_id": "popper_pi/db_trade_chain_ternary",
            "title": "Two-Step Ownership Transfer",
            "domain": "Commerce (Ternary)",
            "facts": (
                "sold(alice, bob, guitar).\n"
                "gifted(bob, carol, guitar).\n"
                "sold(dave, eve, camera).\n"
                "gifted(frank, dave, watch)."
            ),
            "fact_glossary": (
                "`sold(Seller, Buyer, Item)` and `gifted(Giver, Receiver, Item)`: "
                "Item moved from arg 1 to arg 2."
            ),
            "options": [
                {"query": "transferred_twice(alice, carol, guitar)", "is_correct": True},
                {"query": "transferred_twice(carol, alice, guitar)", "is_correct": False},
                {"query": "transferred_twice(alice, bob, guitar)", "is_correct": False},
                {"query": "transferred_twice(dave, eve, camera)", "is_correct": False},
            ],
            "explanation": (
                "Popper flipped the first two slots of the ternary helper (`Receiver, Sender, Item`), "
                "then joined them back in `transferred_twice`: guitar moved `alice -> bob -> carol`, "
                "so `transferred_twice(alice, carol, guitar)` succeeds."
            ),
        },
        {
            "id": "qp_three_hop",
            "source_id": "popper_pi/artifact_flat_rule_split_graph",
            "title": "Directed 3-Hop Graph Path",
            "domain": "Directed Graphs",
            "facts": (
                "edge(n1, n2).\n"
                "edge(n2, n3).\n"
                "edge(n3, n4).\n"
                "edge(n4, n2).\n"
                "edge(n5, n1)."
            ),
            "fact_glossary": "`edge(From, To)`: directed edge from From to To.",
            "options": [
                {"query": "valid_three_hop(n1, n4)", "is_correct": True},
                {"query": "valid_three_hop(n4, n1)", "is_correct": False},
                {"query": "valid_three_hop(n1, n3)", "is_correct": False},
                {"query": "valid_three_hop(n5, n2)", "is_correct": False},
            ],
            "explanation": (
                "The helper computes a reversed 2-hop edge `(EndNode, StartNode)`, and `valid_three_hop` "
                "prepends one forward edge: `n1 -> n2 -> n3 -> n4` is 3 hops (`valid_three_hop(n1, n4)`). "
                "(Note that `predicate_only` misleadingly named the helper `three_hop_cycle`!)"
            ),
        },
    ]

    query_prediction_items: list[dict[str, Any]] = []
    for spec in qp_specs:
        item = items[spec["source_id"]]
        variants = _render_bundle(item, namers)
        _assert_qp_item_verified(spec["id"], spec["facts"], spec["options"], variants)
        query_prediction_items.append(
            {
                "id": spec["id"],
                "source_id": spec["source_id"],
                "title": spec["title"],
                "domain": spec["domain"],
                "facts": spec["facts"],
                "fact_glossary": spec["fact_glossary"],
                "options": spec["options"],
                "explanation": spec["explanation"],
                "variants": {c: variants[c] for c in CONDITIONS},
            }
        )

    # ------------------------------------------------------------------
    # BLOCK 2: SUBTLE BUG SPOTTING (4 items, 4x4 Latin square, 3 bugs + 1 clean)
    # ------------------------------------------------------------------
    bug_specs = [
        {
            "id": "bug_kinship",
            "source_id": "popper_pi/builtin_kinship_pi",
            "bug_kind": "kinship_caller_swap",
            "title": "Grandparent Relation",
            "domain": "Kinship",
            "specification": (
                "`grandparent(X, Y)` must hold when `X` is a grandparent of `Y`, where "
                "`father(P, C)` and `mother(P, C)` mean `P` is a parent of `C`."
            ),
            "test_facts": "mother(ann, amy). father(amy, bob).",
            "spec_pos": ["grandparent(ann, bob)"],
            "spec_neg": ["grandparent(bob, ann)", "grandparent(ann, amy)"],
            "explanation": (
                "Clause 3 is buggy! Because the helper stores `(Child, Parent)` in reversed order, "
                "writing `helper(A, C), helper(C, B)` reverses `grandparent` into `grandchild`. "
                "Under `predicate_only`, `is_parent_of(A, C), is_parent_of(C, B)` hides this bug, "
                "whereas `child_parent(Grandparent, Parent)` immediately exposes it."
            ),
        },
        {
            "id": "bug_four_hop",
            "source_id": "popper_pi/graph_four_hop_path",
            "bug_kind": "four_hop_join_break",
            "title": "Four-Hop Directed Path",
            "domain": "Directed Graphs",
            "specification": (
                "`four_hop(Start, End)` must hold when there is a directed path of 4 edges "
                "from `Start` to `End`, where `edge(U, V)` is a directed edge `U -> V`."
            ),
            "test_facts": "edge(a1, a2). edge(a2, a3). edge(a3, a4). edge(a4, a5).",
            "spec_pos": ["four_hop(a1, a5)"],
            "spec_neg": ["four_hop(a5, a1)", "four_hop(a1, a3)"],
            "explanation": (
                "Clause 2 is buggy! The helper takes `(EndNode, StartNode)` in reversed order, "
                "so the first subgoal must be `helper(Intermediate, Start)`—swapping it to "
                "`helper(Start, Intermediate)` breaks the path chain."
            ),
        },
        {
            "id": "bug_robot_diag",
            "source_id": "popper_pi/robot_double_diagonal",
            "bug_kind": "robot_move_up_swap",
            "title": "Double Diagonal Robot Move",
            "domain": "Grid / Robotics",
            "specification": (
                "`two_diagonals(Start, End)` must hold when a robot moves diagonally right-then-up twice "
                "from `Start` to `End`, where `move_right(S1, S2)` moves one step right and `move_up(S1, S2)` "
                "moves one step up."
            ),
            "test_facts": (
                "move_right(s00, s10). move_up(s10, s11). "
                "move_right(s11, s21). move_up(s21, s22)."
            ),
            "spec_pos": ["two_diagonals(s00, s22)"],
            "spec_neg": ["two_diagonals(s22, s00)", "two_diagonals(s00, s11)"],
            "explanation": (
                "Clause 2 is buggy! `move_up` has its arguments swapped (`move_up(End, Mid)` instead of "
                "`move_up(Mid, End)`), moving down instead of up."
            ),
        },
        {
            "id": "bug_commerce_clean",
            "source_id": "popper_pi/artifact_flat_rule_split_commerce",
            "bug_kind": "clean",
            "title": "Priority Customer Classification",
            "domain": "E-Commerce",
            "specification": (
                "`priority_customer(C)` must hold when `C` is a `verified` customer who `ordered` "
                "at least one order containing a `high_value` item (`ordered(Customer, Order)`, "
                "`item_in(Order, Item)`)."
            ),
            "test_facts": (
                "verified(alice). ordered(alice, o1). item_in(o1, laptop). high_value(laptop).\n"
                "verified(bob). ordered(bob, o2). item_in(o2, mug)."
            ),
            "spec_pos": ["priority_customer(alice)"],
            "spec_neg": ["priority_customer(bob)"],
            "explanation": (
                "No bug! All 3 clauses are logically correct—this clean control checks whether "
                "readable naming also avoids false alarms."
            ),
        },
    ]

    bug_spotting_items: list[dict[str, Any]] = []
    for spec in bug_specs:
        item = items[spec["source_id"]]
        variants, buggy_clause_1idx = _render_bug_bundle(
            item=item,
            bug_kind=spec["bug_kind"],
            namers=namers,
            test_facts=spec["test_facts"],
            spec_pos=spec["spec_pos"],
            spec_neg=spec["spec_neg"],
        )
        n_clauses = len(variants["raw_ilp"]["clauses"])
        options = [
            {"value": f"clause_{i}", "label": f"Clause {i} has a logic bug"}
            for i in range(1, n_clauses + 1)
        ]
        options.append({"value": "no_bug", "label": "No bug — all clauses match the specification"})
        correct_value = "no_bug" if buggy_clause_1idx == 0 else f"clause_{buggy_clause_1idx}"

        bug_spotting_items.append(
            {
                "id": spec["id"],
                "source_id": spec["source_id"],
                "title": spec["title"],
                "domain": spec["domain"],
                "specification": spec["specification"],
                "options": options,
                "correct_value": correct_value,
                "explanation": spec["explanation"],
                "variants": {c: variants[c] for c in CONDITIONS},
            }
        )

    # ------------------------------------------------------------------
    # BLOCK 3: ONTOLOGICAL ARTIFACT TRIAGE (3 items: 2 real Popper artifacts + 1 coherent control)
    # ------------------------------------------------------------------
    zendo_art = _render_bundle(items["popper_pi/builtin_zendo1_pi_split"], namers)
    kin_art = _render_bundle(items["popper_pi/artifact_overfit_kinship_sparse"], namers)
    zendo_ok = _render_bundle(items["popper_pi/zendo_contact_colored_pair"], namers)

    artifact_triage_items = [
        {
            "id": "art_zendo_clash",
            "source_id": "popper_pi/builtin_zendo1_pi_split",
            "title": "Zendo Structure Rule (Invented Helper)",
            "domain": "Zendo (Game Rules)",
            "context": (
                "Background types: `piece(State, Piece)`, `contact(Piece, Piece)`, "
                "`upright(Piece)`, `lhs(Piece)`, `rhs(Piece)`, `red(Piece)`."
            ),
            "gold_verdict": "reject",
            "explanation": (
                "Real Popper artifact (BFO Type Clash)! Look closely at Clause 3: it passes `A` as the "
                "first argument of `piece(A, B)` (which expects a **Scene/State**), while Clauses 2 and 4 "
                "pass `A` to `upright(A)` / `lhs(A)` (which expect a **Piece**). Unguarded LLM naming "
                "(`is_red_piece_with_contact`) hides this type clash completely."
            ),
            # Groups 0,1 see unguarded LLM hallucination; Groups 2,3 see BFO-guarded + LE warning
            "group_variant_map": ["unguarded", "unguarded", "guarded", "guarded"],
            "variants": {
                "unguarded": {
                    "label": "predicate_only_14b",
                    "program": zendo_art["predicate_only"]["program"],
                    "glosses": [],
                },
                "guarded": {
                    "label": "neuro_symbolic_le",
                    "program": zendo_art["neuro_symbolic_le"]["program"],
                    "glosses": zendo_art["neuro_symbolic_le"]["glosses"],
                },
            },
        },
        {
            "id": "art_kinship_overfit",
            "source_id": "popper_pi/artifact_overfit_kinship_sparse",
            "title": "Descendant Rule (Sparse Training Data)",
            "domain": "Kinship",
            "context": (
                "Background types: `mother(Parent, Child)`, `father(Parent, Child)`. "
                "Learned target: `descendant(Person1, Person2)`."
            ),
            "gold_verdict": "reject",
            "explanation": (
                "Real Popper overfit artifact! Two fatal flaws: (1) the invented helper fuses a 1-hop "
                "`mother` clause with a 2-hop `paternal grandfather` clause, and (2) `descendant(A, B)` "
                "calls the helper twice with completely disconnected variables (`C` and `D` never link `A` to `B`)! "
                "Unguarded LLM naming (`parent_child`) masks both defects."
            ),
            # Counterbalanced opposite to art_zendo_clash!
            "group_variant_map": ["guarded", "guarded", "unguarded", "unguarded"],
            "variants": {
                "unguarded": {
                    "label": "joint_relational_14b",
                    "program": kin_art["joint_relational"]["program"],
                    "glosses": [],
                },
                "guarded": {
                    "label": "neuro_symbolic_le",
                    "program": kin_art["neuro_symbolic_le"]["program"],
                    "glosses": kin_art["neuro_symbolic_le"]["glosses"],
                },
            },
        },
        {
            "id": "art_zendo_coherent",
            "source_id": "popper_pi/zendo_contact_colored_pair",
            "title": "Colored Piece Contact Rule (Control)",
            "domain": "Zendo (Game Rules)",
            "context": (
                "Background types: `piece(State, Piece)`, `contact(Piece, Piece)`, "
                "`yellow(Piece)`, `red(Piece)`."
            ),
            "gold_verdict": "approve",
            "explanation": (
                "Coherent control! Every clause cleanly types slot 1 as `piece`, defining a well-typed "
                "unary predicate (`yellow` or `red` piece) with consistent joins in `zendo`."
            ),
            "group_variant_map": ["guarded", "unguarded", "guarded", "unguarded"],
            "variants": {
                "unguarded": {
                    "label": "predicate_only_14b",
                    "program": zendo_ok["predicate_only"]["program"],
                    "glosses": [],
                },
                "guarded": {
                    "label": "neuro_symbolic_le",
                    "program": zendo_ok["neuro_symbolic_le"]["program"],
                    "glosses": zendo_ok["neuro_symbolic_le"]["glosses"],
                },
            },
        },
    ]

    # ------------------------------------------------------------------
    # BLOCK 4: BLIND A/B/C/D STYLE PREFERENCE (2 items)
    # ------------------------------------------------------------------
    pref_kin = _render_bundle(items["popper_pi/builtin_kinship_pi"], namers)
    pref_graph = _render_bundle(items["popper_pi/artifact_flat_rule_split_graph"], namers)

    preference_items = [
        {
            "id": "pref_kinship",
            "source_id": "popper_pi/builtin_kinship_pi",
            "title": "Grandparent (Reversed Helper)",
            "prompt": (
                "All four versions below execute the **exact same Prolog logic** for `grandparent/2` "
                "(learned by Popper with a reversed helper). Which style is clearest and safest against "
                "argument-order mistakes?"
            ),
            "candidates": [
                {"system": "raw_ilp", "program": pref_kin["raw_ilp"]["program"], "glosses": []},
                {"system": "predicate_only", "program": pref_kin["predicate_only"]["program"], "glosses": []},
                {"system": "symbolic_relational", "program": pref_kin["symbolic_relational"]["program"], "glosses": []},
                {
                    "system": "neuro_symbolic_le",
                    "program": pref_kin["neuro_symbolic_le"]["program"],
                    "glosses": pref_kin["neuro_symbolic_le"]["glosses"],
                },
            ],
        },
        {
            "id": "pref_graph",
            "source_id": "popper_pi/artifact_flat_rule_split_graph",
            "title": "Three-Hop Directed Path (Reversed 2-Hop Macro)",
            "prompt": (
                "All four versions below execute the **exact same Prolog logic** for `valid_three_hop/2`. "
                "Compare conciseness, faithfulness, and readability:"
            ),
            "candidates": [
                {"system": "raw_ilp", "program": pref_graph["raw_ilp"]["program"], "glosses": []},
                {"system": "predicate_only", "program": pref_graph["predicate_only"]["program"], "glosses": []},
                {"system": "symbolic_relational", "program": pref_graph["symbolic_relational"]["program"], "glosses": []},
                {
                    "system": "neuro_symbolic_le",
                    "program": pref_graph["neuro_symbolic_le"]["program"],
                    "glosses": pref_graph["neuro_symbolic_le"]["glosses"],
                },
            ],
        },
    ]

    study_payload = {
        "version": "1.0.0",
        "title": "Prolog Predicate & Variable Naming Comprehension Study",
        "estimated_minutes": "8-10",
        "conditions": CONDITIONS,
        "latin_square": LATIN_SQUARE,
        "query_prediction": query_prediction_items,
        "bug_spotting": bug_spotting_items,
        "artifact_triage": artifact_triage_items,
        "style_preference": preference_items,
    }

    STUDY_DIR.mkdir(parents=True, exist_ok=True)
    json_path = STUDY_DIR / "study_data.json"
    js_path = STUDY_DIR / "study_data.js"
    json_text = json.dumps(study_payload, indent=2) + "\n"
    json_path.write_text(json_text, encoding="utf-8")
    js_path.write_text(f"window.STUDY_DATA = {json_text};\n", encoding="utf-8")

    print(
        f"Verified & generated Phase 4 study bundle:\n"
        f"  - Query Prediction: {len(query_prediction_items)} items x 4 conditions (SWI-Prolog verified)\n"
        f"  - Bug Spotting:     {len(bug_spotting_items)} items x 4 conditions (SWI-Prolog verified)\n"
        f"  - Artifact Triage:  {len(artifact_triage_items)} items (2 real Popper artifacts + 1 control)\n"
        f"  - Style Preference: {len(preference_items)} blind 4-way comparisons\n"
        f"  - Saved to {json_path} and {js_path}"
    )


if __name__ == "__main__":
    main()
