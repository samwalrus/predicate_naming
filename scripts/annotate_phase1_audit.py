"""Annotate Benchmark B (popper_pi) invented predicates with Phase 1 audit labels and print stats."""

from __future__ import annotations

import collections
from pathlib import Path

from predicate_naming.schema import load_benchmark_items, save_benchmark_items

REPO_ROOT = Path(__file__).resolve().parents[1]
POPPER_DATASET = REPO_ROOT / "benchmarks" / "popper_pi" / "dataset.json"
GOLD_DATASET = REPO_ROOT / "benchmarks" / "anonymized_gold" / "dataset.json"

# Manual Phase 1 audit of every active invented predicate in Benchmark B
AUDIT_MAP: dict[tuple[str, str], tuple[str, str]] = {
    ("popper_pi/artifact_flat_rule_split_commerce", "inv1"): (
        "coherent_unary_hierarchical",
        "Customer who placed an order satisfying inv2 (high_value_order); clean 2-level hierarchy despite max_body(2) split.",
    ),
    ("popper_pi/artifact_flat_rule_split_commerce", "inv2"): (
        "coherent_unary_hierarchical",
        "Order containing a high-value item (high_value_order/1); clean domain concept.",
    ),
    ("popper_pi/artifact_flat_rule_split_graph", "inv1"): (
        "coherent_reversed_macro",
        "Reversed 2-hop path: edge(B, C), edge(C, A) -> target_two_hop_source(Target, Source).",
    ),
    ("popper_pi/artifact_overfit_kinship_sparse", "inv1"): (
        "artifact_overfit_hybrid",
        "Spurious overfit disjunct: mother(B, A) OR paternal_grandfather(B, A), called with disconnected existential vars.",
    ),
    ("popper_pi/builtin_kinship_pi", "inv1"): (
        "coherent_reversed_binary",
        "Reversed parent relation (child_parent/2) from father(B, A) OR mother(B, A); untyped bias.",
    ),
    ("popper_pi/builtin_zendo1_pi_split", "inv1"): (
        "artifact_type_clash",
        "Type-conflicting disjunctive artifact on real Zendo1: arg A is type `piece` in clauses 1 & 3 but type `state` in clause 2.",
    ),
    ("popper_pi/db_academic_lineage", "inv1"): (
        "coherent_canonical_binary",
        "Direct academic mentor (mentor_mentee/2) from phd_advisor OR postdoc_mentor in canonical order.",
    ),
    ("popper_pi/db_access_control", "inv1"): (
        "coherent_reversed_binary",
        "Cross-type reversed assignment: role_user(Role, User) from direct_role(User, Role) OR temp_role(User, Role).",
    ),
    ("popper_pi/db_conflict_of_interest", "inv1"): (
        "coherent_reversed_binary",
        "Reversed academic tie: collaborator_or_advisee(B, A) from advisor(B, A) OR coauthor(B, A).",
    ),
    ("popper_pi/db_course_prereq_chain", "inv1"): (
        "coherent_reversed_binary",
        "Reversed direct prerequisite: course_prereq(Course, Prereq) used inside recursive any_prereq/2.",
    ),
    ("popper_pi/db_trade_chain_ternary", "inv1"): (
        "coherent_reversed_ternary",
        "Ternary transfer with swapped 1st/2nd args: receiver_sender_item(Receiver, Sender, Item) from sold/gifted(Sender, Receiver, Item).",
    ),
    ("popper_pi/db_vendor_supply_double_pi", "inv1"): (
        "coherent_reversed_binary",
        "Cross-type reversed vendor relation: vendor_client(Vendor, Client) from primary/backup_vendor(Client, Vendor).",
    ),
    ("popper_pi/game_queen_two_steps", "inv1"): (
        "coherent_reversed_binary",
        "Reversed single queen move: dest_origin_queen_step(Dest, Origin) from rook_step OR bishop_step.",
    ),
    ("popper_pi/graph_four_hop_path", "inv1"): (
        "coherent_reversed_macro",
        "Reversed 2-hop directed walk: edge(B, C), edge(C, A) -> target_two_hop_source(Target, Source).",
    ),
    ("popper_pi/graph_pkg_indirect_dep", "inv1"): (
        "coherent_reversed_binary",
        "Reversed direct package dependency: dependency_package(Dep, Pkg) from depends/requires(Pkg, Dep).",
    ),
    ("popper_pi/graph_two_hop_transit", "inv1"): (
        "coherent_canonical_binary",
        "Direct transit link (origin_dest_link/2) from road OR rail in canonical order.",
    ),
    ("popper_pi/graph_undirected_two_hop", "inv1"): (
        "coherent_symmetric_binary",
        "Symmetric adjacency closure (adjacent_nodes/2) from edge(A, B) OR edge(B, A).",
    ),
    ("popper_pi/kinship_grandparent_typed", "inv1"): (
        "coherent_reversed_binary",
        "Typed reversed parent relation (child_parent/2) from mother(B, A) OR father(B, A).",
    ),
    ("popper_pi/kinship_great_grandparent", "inv1"): (
        "coherent_reversed_binary",
        "Reversed child_parent/2 reused 3 times with scrambled literal order: inv1(B, C), inv1(D, A), inv1(C, D).",
    ),
    ("popper_pi/list_drop4_macro", "inv1"): (
        "coherent_canonical_macro",
        "Conjunctive list macro drop2(List, Rest) :- tail(List, Mid), tail(Mid, Rest) in canonical order.",
    ),
    ("popper_pi/list_first_two_alnum", "inv1"): (
        "coherent_unary",
        "Unary element classifier vowel_or_digit(Elem) from vowel OR digit.",
    ),
    ("popper_pi/robot_double_diagonal", "inv1"): (
        "coherent_canonical_macro",
        "Diagonal grid macro-action in canonical head order (Start, End) but reversed body order: move_up(C, B), move_right(A, C).",
    ),
    ("popper_pi/robot_two_horiz_steps", "inv1"): (
        "coherent_symmetric_binary",
        "Horizontal neighbor step from move_left(B, A) OR move_right(B, A); syntactically reversed BK calls, semantically symmetric on interior grid, joined on first arg C.",
    ),
    ("popper_pi/seq_double_valid_token", "inv1"): (
        "coherent_unary",
        "Unary character classifier upper_or_digit_char(Char) from upper OR digit.",
    ),
    ("popper_pi/trains_coupled_conjunctive_cars", "inv1"): (
        "coherent_unary",
        "Conjunctive car class short_closed_car(Car) :- roof_closed(Car), short(Car).",
    ),
    ("popper_pi/trains_two_special_cars", "inv1"): (
        "borderline_disjunction",
        "Task-specific disjunctive car property (roof_closed OR short): logically clean but lacks a concise standard English noun.",
    ),
    ("popper_pi/zendo_contact_colored_pair", "inv1"): (
        "coherent_unary",
        "Unary piece classifier warm_colored_piece(Piece) from yellow OR red.",
    ),
}


def main() -> None:
    popper_items = load_benchmark_items(POPPER_DATASET)
    gold_items = load_benchmark_items(GOLD_DATASET)

    cat_counts: collections.Counter[str] = collections.Counter()
    arity_counts: collections.Counter[int] = collections.Counter()
    domain_counts: collections.Counter[str] = collections.Counter()
    missing: list[tuple[str, str]] = []

    for it in popper_items:
        domain_counts[it.domain] += 1
        for inv in it.invented_predicates:
            key = (it.id, inv.symbol)
            if key not in AUDIT_MAP:
                missing.append(key)
            else:
                cat, note = AUDIT_MAP[key]
                inv.audit_category = cat
                inv.audit_notes = note
                cat_counts[cat] += 1
                arity_counts[inv.arity] += 1

    if missing:
        raise KeyError(f"Unannotated invented predicates: {missing}")

    save_benchmark_items(popper_items, POPPER_DATASET)

    print("=== BENCHMARK B (popper_pi) STATS ===")
    print(f"Programs: {len(popper_items)}, Invented predicates: {sum(cat_counts.values())}")
    print("Domains:", dict(sorted(domain_counts.items())))
    print("Arities:", dict(sorted(arity_counts.items())))
    print("Audit categories:")
    for cat, cnt in cat_counts.most_common():
        print(f"  {cat:30s}: {cnt}")

    gold_domains = collections.Counter(it.domain for it in gold_items)
    gold_arities = collections.Counter(
        inv.arity for it in gold_items for inv in it.invented_predicates
    )
    gold_swaps = sum(len(it.swapped_variants) for it in gold_items)
    gold_vars = sum(
        len(vmap)
        for it in gold_items
        if it.clause_var_gold_all
        for vmap in it.clause_var_gold_all
    )
    gold_singletons = sum(
        1
        for it in gold_items
        if it.clause_var_gold_all
        for vmap in it.clause_var_gold_all
        for orig in vmap.values()
        if orig == "_"
    )
    print("\n=== BENCHMARK A (anonymized_gold) STATS ===")
    print(
        f"Programs: {len(gold_items)}, Helpers: {sum(gold_arities.values())}, "
        f"Swaps: {gold_swaps}, Total clause-var gold labels: {gold_vars} (singletons: {gold_singletons})"
    )
    print("Domains:", dict(sorted(gold_domains.items())))
    print("Helper arities:", dict(sorted(gold_arities.items())))


if __name__ == "__main__":
    main()
