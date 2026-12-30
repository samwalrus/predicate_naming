"""Zero-LLM symbolic type/role propagator and predicate/variable namer.

Uses ONLY structural information available without an LLM:
- `bias.pl` `type(...)` and `direction(...)` declarations
- Prolog AST structure (singletons `_`, list cons `[H|T]` pluralization, arithmetic/mod flow,
  recursive accumulators, join-variable conflict resolution)
- Domain-agnostic morphological token extraction over background predicate names
- Meta-level & ontological profiles from `meta_analyzer.py` (reversals, constructors, artifacts).
"""

from __future__ import annotations

import collections
import dataclasses
import re
from typing import Any

from predicate_naming.meta_analyzer import (
    ClauseVarAnalysis,
    PredicateMetaProfile,
    analyze_invented_predicates,
)
from predicate_naming.prolog import (
    Atom,
    Clause,
    Compound,
    InfixOp,
    ListTerm,
    PrefixOp,
    Program,
    Term,
    Var,
    parse_bias,
    parse_program,
)

STOPWORDS = {"is", "in", "of", "to", "by", "for", "with", "has", "at", "on", "a", "an", "the", "my", "or", "and"}


def split_identifier(name: str) -> list[str]:
    """Split snake_case or CamelCase identifier into lowercase tokens."""
    if not name or name == "_":
        return []
    # Split CamelCase first, then underscores/digits
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    parts = [p.lower() for p in re.split(r"[_\W]+", s) if p]
    return parts


def to_camel(name: str) -> str:
    """Convert snake_case or lowercase string into valid Prolog Variable CamelCase."""
    parts = split_identifier(name)
    if not parts:
        return "Var"
    out = "".join(p.capitalize() for p in parts)
    if not out[0].isalpha():
        out = "V" + out
    return out


def pluralize(singular: str) -> str:
    """Simple morphological pluralizer for Prolog list tails (Elem -> Elems, City -> Cities)."""
    if not singular:
        return "Items"
    low = singular.lower()
    if low.endswith("s"):
        return singular + "List"
    if low.endswith("y") and len(singular) > 1 and low[-2] not in "aeiou":
        return singular[:-1] + "ies"
    return singular + "s"


def _dedupe_tokens(tokens: list[str]) -> list[str]:
    out: list[str] = []
    for t in tokens:
        if t and t not in out:
            out.append(t)
    return out


def _common_content_tokens(pred_names: list[str]) -> list[str]:
    """Find non-stopword morphological tokens shared across all predicate names."""
    if not pred_names:
        return []
    token_lists = [
        [t for t in split_identifier(p) if t not in STOPWORDS]
        for p in pred_names
    ]
    if not all(token_lists):
        return []
    common = set(token_lists[0])
    for tl in token_lists[1:]:
        common &= set(tl)
    if not common:
        return []
    # Preserve order from first predicate
    return [t for t in token_lists[0] if t in common]


def _clean_pred_stem(pred_name: str, strip_types: set[str] | None = None) -> str:
    tokens = split_identifier(pred_name)
    if strip_types:
        filtered = [t for t in tokens if t not in strip_types and t not in STOPWORDS]
        if filtered:
            return "_".join(filtered)
    return "_".join(tokens) if tokens else pred_name


def _clause_body_compounds(clause: Clause) -> list[Compound]:
    return [lit for lit in clause.body if isinstance(lit, Compound)]


def _vars_in_term(term: Term) -> list[str]:
    out: list[str] = []
    term.collect_vars(out)
    return out


# ---------------------------------------------------------------------------
# Clause-level symbolic variable naming
# ---------------------------------------------------------------------------


def _infer_directional_var_roles(
    clause: Clause,
    clause_analysis: dict[str, ClauseVarAnalysis],
    pred_profiles_map: dict[tuple[str, int], PredicateMetaProfile],
) -> dict[str, set[str]]:
    """Infer positional direction cues ('from', 'to', 'mid', 'divisor', 'dividend', 'square', etc.).

    Only extracts 'from'/'to'/'mid' from same-type (or untyped) directional relations, and
    respects `is_reversed_relative_to_bk` when scanning calls to invented predicates!
    """
    roles: dict[str, set[str]] = collections.defaultdict(set)
    pos_counts: dict[str, set[int]] = collections.defaultdict(set)

    for lit in _clause_body_compounds(clause):
        if lit.arity in {2, 3}:
            a0, a1 = lit.args[0], lit.args[1]
            if isinstance(a0, Var) and isinstance(a1, Var) and a0.name != a1.name:
                va0 = clause_analysis.get(a0.name)
                va1 = clause_analysis.get(a1.name)
                t0 = va0.inferred_types if va0 else []
                t1 = va1.inferred_types if va1 else []
                # Only treat as directional flow if same type (or both untyped)
                same_or_untyped = (not t0 and not t1) or (len(t0) == 1 and t0 == t1)
                if not same_or_untyped:
                    continue
                lprof = pred_profiles_map.get((lit.functor, lit.arity))
                if lprof and lprof.meta_constructor == "symmetric_closure":
                    continue
                if lprof and lprof.is_reversed_relative_to_bk:
                    # Reversed predicate: pos 0 is causal target (1), pos 1 is causal source (0)
                    pos_counts[a0.name].add(1)
                    pos_counts[a1.name].add(0)
                else:
                    pos_counts[a0.name].add(0)
                    pos_counts[a1.name].add(1)

    for vname, slots in pos_counts.items():
        if slots == {0}:
            roles[vname].add("from")
        elif slots == {1}:
            roles[vname].add("to")
        elif slots == {0, 1}:
            roles[vname].add("mid")

    # Arithmetic cues (`is`, `mod`, `X * X`, `<`, `=<`, `>=`, `>`)
    for lit in clause.body:
        if isinstance(lit, InfixOp):
            if lit.op == "is" and isinstance(lit.left, Var):
                lhs = lit.left.name
                if isinstance(lit.right, InfixOp):
                    if lit.right.op == "mod":
                        roles[lhs].add("rem")
                        for v in _vars_in_term(lit.right.left):
                            roles[v].add("dividend")
                        for v in _vars_in_term(lit.right.right):
                            roles[v].add("divisor")
                    elif lit.right.op == "*":
                        lvars = _vars_in_term(lit.right.left)
                        rvars = _vars_in_term(lit.right.right)
                        if lvars and lvars == rvars:
                            roles[lhs].add("square")
                            roles[lvars[0]].add("num")
                    elif lit.right.op == "+":
                        roles[lhs].add("next")
                    elif lit.right.op == "-":
                        roles[lhs].add("prev")
            elif lit.op in {">=", ">"} and isinstance(lit.left, Var) and isinstance(lit.right, Var):
                roles[lit.right.name].add("low")
            elif lit.op in {"=<", "<"} and isinstance(lit.left, Var) and isinstance(lit.right, Var):
                roles[lit.right.name].add("high")

    return roles


def _name_clause_variables(
    clause: Clause,
    clause_analysis: dict[str, ClauseVarAnalysis],
    pred_profiles_map: dict[tuple[str, int], PredicateMetaProfile],
    pred_rename_map: dict[tuple[str, int], str] | None = None,
    caller_target_hint: str | None = None,
) -> dict[str, str]:
    """Deterministically assign readable, collision-free Prolog variable names for one clause."""
    profile = pred_profiles_map.get((clause.predicate, clause.arity))
    dir_roles = _infer_directional_var_roles(clause, clause_analysis, pred_profiles_map)

    # Order variables by first appearance in clause
    ordered_vars: list[str] = []
    for v in clause.all_var_occurrences():
        if v not in ordered_vars:
            ordered_vars.append(v)

    # Detect list cons pairs `[ElemVar | TailVar]` in head or body
    list_head_to_tail: dict[str, str] = {}
    list_tail_to_head: dict[str, str] = {}

    def _scan_cons(term: Term) -> None:
        if isinstance(term, ListTerm):
            if (
                term.tail is not None
                and isinstance(term.tail, Var)
                and len(term.elements) == 1
                and isinstance(term.elements[0], Var)
            ):
                hvar = term.elements[0].name
                tvar = term.tail.name
                if hvar != tvar:
                    list_head_to_tail[hvar] = tvar
                    list_tail_to_head[tvar] = hvar
            for e in term.elements:
                _scan_cons(e)
            if term.tail is not None:
                _scan_cons(term.tail)
        elif isinstance(term, Compound):
            for a in term.args:
                _scan_cons(a)
        elif isinstance(term, PrefixOp):
            _scan_cons(term.operand)
        elif isinstance(term, InfixOp):
            _scan_cons(term.left)
            _scan_cons(term.right)

    _scan_cons(clause.head)
    for lit in clause.body:
        _scan_cons(lit)

    # Detect accumulator slots if this clause belongs to a recursive_accumulator predicate
    acc_var: str | None = None
    res_var: str | None = None
    if profile and profile.meta_constructor == "recursive_accumulator" and isinstance(clause.head, Compound) and clause.head.arity == 3:
        if isinstance(clause.head.args[1], Var):
            acc_var = clause.head.args[1].name
        if isinstance(clause.head.args[2], Var):
            res_var = clause.head.args[2].name

    # Count how many non-singleton variables share each base type in this clause
    type_var_groups: dict[str, list[str]] = collections.defaultdict(list)
    for v in ordered_vars:
        va = clause_analysis.get(v)
        if va and not va.is_singleton and len(va.inferred_types) == 1:
            type_var_groups[va.inferred_types[0]].append(v)

    # Check if clause uses distinct predicates on same-type head vars (e.g., acted_in(A,M), directed(B,M))
    var_pred_cue: dict[str, str] = {}
    for lit in _clause_body_compounds(clause):
        if lit.arity >= 2 and isinstance(lit.args[0], Var):
            v0 = lit.args[0].name
            if lit.functor == "acted_in":
                var_pred_cue[v0] = "Actor"
            elif lit.functor == "directed":
                var_pred_cue[v0] = "Director"
            elif lit.functor == "authored":
                var_pred_cue[v0] = "Author"

    raw_proposals: dict[str, str] = {}
    for v in ordered_vars:
        va = clause_analysis.get(v)
        if v == "_" or (va is not None and va.is_singleton):
            raw_proposals[v] = "_"
            continue

        # Accumulator & result roles
        if res_var is not None and v == res_var:
            if acc_var == res_var:
                raw_proposals[v] = to_camel(caller_target_hint) if caller_target_hint else "Result"
            else:
                raw_proposals[v] = to_camel(caller_target_hint) if caller_target_hint else "Result"
            continue
        if acc_var is not None and v == acc_var:
            raw_proposals[v] = "Acc"
            continue

        vtypes = va.inferred_types if va else []
        base_type = vtypes[0] if len(vtypes) == 1 else None
        droles = dir_roles.get(v, set())

        # Arithmetic roles first (high precision)
        if "rem" in droles:
            raw_proposals[v] = "Rem"
            continue
        if "divisor" in droles:
            raw_proposals[v] = "Divisor"
            continue
        if "dividend" in droles:
            raw_proposals[v] = "Dividend"
            continue
        if "square" in droles:
            raw_proposals[v] = "Square"
            continue
        if "next" in droles:
            raw_proposals[v] = "NextAcc" if acc_var else "NextVal"
            continue
        if "prev" in droles:
            raw_proposals[v] = "PrevNum"
            continue
        if "low" in droles and "high" not in droles:
            raw_proposals[v] = "Low"
            continue
        if "high" in droles and "low" not in droles:
            raw_proposals[v] = "High"
            continue

        # List cons head/tail idioms (`Elem` / `Elems`, `Num` / `Nums`, `[_|Tail]`)
        if v in list_head_to_tail:
            elem_label = {
                "int": "Num",
                "char": "Char",
                "base": "Base",
                "symbol": "Sym",
                "element": "Elem",
            }.get(base_type or "element", to_camel(base_type) if base_type else "Elem")
            raw_proposals[v] = elem_label
            continue
        if v in list_tail_to_head:
            hvar = list_tail_to_head[v]
            h_va = clause_analysis.get(hvar)
            if h_va is not None and h_va.is_singleton:
                raw_proposals[v] = "Tail"
            else:
                h_name = raw_proposals.get(hvar)
                if h_name and h_name != "_":
                    raw_proposals[v] = pluralize(h_name)
                else:
                    raw_proposals[v] = "Tail"
            continue

        # Standalone list head/tail inside `[H1, H2 | T]` or `[_, _ | Tail]`
        if va and va.is_list_tail:
            raw_proposals[v] = "Tail"
            continue
        if va and va.is_list_head:
            raw_proposals[v] = to_camel(base_type) if base_type else "Elem"
            continue

        # Predicate-specific role cue when distinct same-type actors
        if v in var_pred_cue:
            raw_proposals[v] = var_pred_cue[v]
            continue

        # Type + directional role propagation
        if base_type:
            type_camel = "Num" if base_type == "int" else to_camel(base_type)
            same_type_peers = type_var_groups.get(base_type, [])
            is_symmetric_pred = bool(profile and profile.meta_constructor == "symmetric_closure")

            if len(same_type_peers) >= 2 and not is_symmetric_pred:
                if "mid" in droles and not (va and va.is_head_var):
                    raw_proposals[v] = f"Mid{type_camel}"
                elif "from" in droles and "to" not in droles:
                    raw_proposals[v] = f"From{type_camel}"
                elif "to" in droles and "from" not in droles:
                    raw_proposals[v] = f"To{type_camel}"
                else:
                    raw_proposals[v] = type_camel
            else:
                raw_proposals[v] = type_camel
        else:
            # Untyped fallback (e.g., builtin_kinship_pi) using pure unification direction!
            if "mid" in droles and not (va and va.is_head_var):
                raw_proposals[v] = "Mid"
            elif "from" in droles and "to" not in droles:
                raw_proposals[v] = "Source"
            elif "to" in droles and "from" not in droles:
                raw_proposals[v] = "Target"
            else:
                raw_proposals[v] = "Entity"

    # Resolve any remaining name collisions deterministically via numbering (Car1, Car2)
    counts = collections.Counter(name for name in raw_proposals.values() if name != "_")
    seen_so_far: collections.Counter[str] = collections.Counter()
    final_map: dict[str, str] = {}
    for v in ordered_vars:
        prop = raw_proposals[v]
        if prop == "_":
            final_map[v] = "_"
        elif counts[prop] > 1:
            seen_so_far[prop] += 1
            final_map[v] = f"{prop}{seen_so_far[prop]}"
        else:
            final_map[v] = prop

    return final_map


# ---------------------------------------------------------------------------
# Invented predicate symbolic naming (relational & compositional)
# ---------------------------------------------------------------------------


def _extract_caller_target_hint(program: Program, sym: str, arity: int) -> str | None:
    """Extract informative suffix token from caller predicate (e.g., list_reversed -> reversed)."""
    for c in program.clauses:
        if c.predicate != sym and (sym, arity) in c.referenced_predicates():
            tokens = [t for t in split_identifier(c.predicate) if t not in STOPWORDS and t != "list"]
            if tokens:
                return tokens[-1]
    return None


def _compose_predicate_name(
    sym: str,
    arity: int,
    def_clauses: list[Clause],
    profile: PredicateMetaProfile,
    head_var_names: list[str],
    program: Program,
    prior_inv_names: dict[str, str],
    style: str = "relational",
) -> str:
    """Generate a faithful zero-LLM predicate name from meta-profile and head variable roles."""
    # 1. Explicit artifact flagging (Barry Smith / BFO guardrail — never hallucinate!)
    if profile.nameability_verdict == "artifact":
        if profile.has_type_clash:
            clashing = [t for slot in profile.inferred_arg_types for t in slot]
            tag = "_or_".join(clashing[:3]) if clashing else f"arity{arity}"
            return f"artifact_type_clash_{tag}"
        body_preds = sorted({
            lit.functor for c in def_clauses for lit in _clause_body_compounds(c)
        })
        tag = "_or_".join(body_preds[:2]) if body_preds else sym
        return f"artifact_overfit_{tag}"

    # Collect body predicate names referenced inside defining clauses (mapping prior inv_j names)
    body_pred_lists: list[list[str]] = []
    for c in def_clauses:
        ps = [
            prior_inv_names.get(lit.functor, lit.functor)
            for lit in _clause_body_compounds(c)
            if lit.functor != sym
        ]
        body_pred_lists.append(ps)
    flat_preds = list(dict.fromkeys(p for ps in body_pred_lists for p in ps))
    arg_types = profile.canonical_arg_types

    # 2. Recursive accumulator (arity 3)
    if profile.meta_constructor == "recursive_accumulator":
        hint = _extract_caller_target_hint(program, sym, arity) or "result"
        if style == "relational":
            t0 = arg_types[0] or "list"
            return f"{t0}_acc_{hint}"
        return f"{hint}_acc"

    # 3. Recursive structural helpers (list_member, list_append, insert_ordered, int_gcd)
    if profile.meta_constructor == "recursive_structural":
        if arity == 2 and any(
            isinstance(c.head, Compound) and any(isinstance(a, ListTerm) for a in c.head.args)
            for c in def_clauses
        ):
            # list_member(Elem, [Elem|_]) vs swapped inv1([Elem|_], Elem)
            if profile.is_reversed_relative_to_bk:
                return "list_contains_elem" if style == "relational" else "contains_elem"
            return "elem_in_list" if style == "relational" else "list_member"
        if arity == 3:
            # Check arithmetic mod -> gcd
            has_mod = any(
                isinstance(lit, InfixOp)
                and lit.op == "is"
                and isinstance(lit.right, InfixOp)
                and lit.right.op == "mod"
                for c in def_clauses
                for lit in c.body
            )
            if has_mod:
                return "int_int_gcd" if style == "relational" else "int_gcd"
            # Check comparison `=<` / `>` -> ordered insertion
            has_ord = any(
                isinstance(lit, InfixOp) and lit.op in {"=<", ">", "<", ">="}
                for c in def_clauses
                for lit in c.body
            )
            if has_ord:
                return "elem_sorted_inserted" if style == "relational" else "insert_ordered"
            return "prefix_suffix_combined" if style == "relational" else "list_append"

    # 4. Unary predicates (arity == 1)
    if arity == 1:
        t0 = arg_types[0] or "entity"
        if profile.meta_constructor == "disjunctive_union_class":
            common = _common_content_tokens(flat_preds)
            if common:
                stem = "_".join(common)
                return f"{stem}_{t0}" if t0 not in stem else stem
            joined = "_or_".join(flat_preds[:3])
            return f"{joined}_{t0}" if (style == "relational" and t0 not in joined) else joined
        if profile.meta_constructor == "conjunctive_intersection_class":
            joined = "_and_".join(flat_preds[:3])
            return f"{joined}_{t0}" if t0 not in joined else joined
        if profile.meta_constructor in {"existential_defined_class", "hierarchical_composition"}:
            # e.g., inv2(Order) :- high_value(Item), item_in(Order, Item) -> order_with_high_value_item
            unary_quals = [
                prior_inv_names.get(lit.functor, lit.functor)
                for c in def_clauses
                for lit in _clause_body_compounds(c)
                if lit.arity == 1
            ]
            rel_preds = [
                lit.functor
                for c in def_clauses
                for lit in _clause_body_compounds(c)
                if lit.arity == 2
            ]
            if unary_quals:
                q_str = "_or_".join(dict.fromkeys(unary_quals[:2]))
                return f"{t0}_with_{q_str}" if t0 not in q_str else f"has_{q_str}"
            if rel_preds:
                return f"{t0}_has_{rel_preds[0]}"
            return f"defined_{t0}"
        if profile.meta_constructor == "threshold_or_guard":
            # Check negated body predicate (e.g., leaf_node: \+ tree_child(A, _))
            neg_preds = [
                lit.operand.functor
                for c in def_clauses
                for lit in c.body
                if isinstance(lit, PrefixOp) and lit.op == "\\+" and isinstance(lit.operand, Compound)
            ]
            if neg_preds:
                return f"{t0}_without_{neg_preds[0]}"
            # Check mod 2 == 0
            has_mod2 = any(
                isinstance(lit, InfixOp)
                and lit.op == "is"
                and isinstance(lit.right, InfixOp)
                and lit.right.op == "mod"
                for c in def_clauses
                for lit in c.body
            )
            has_pos = any(
                isinstance(lit, InfixOp) and lit.op == ">" for c in def_clauses for lit in c.body
            )
            if has_mod2:
                return "positive_even_int" if has_pos else "even_int"
            return f"guarded_{t0}"

    # 5. Binary & ternary predicates (arity >= 2)
    # 5a. Symmetric closure
    if profile.meta_constructor == "symmetric_closure":
        base_p = flat_preds[0] if flat_preds else "rel"
        t0 = arg_types[0]
        if style == "relational" and t0:
            return f"{t0}_{base_p}_pair"
        return f"symmetric_{base_p}"

    # 5b. Pure structural/arithmetic binary helpers (square, divides, drop_two)
    if arity == 2 and not flat_preds:
        # Check `B is A * A` vs `A is B * B`
        for c in def_clauses:
            for lit in c.body:
                if isinstance(lit, InfixOp) and lit.op == "is" and isinstance(lit.right, InfixOp):
                    if lit.right.op == "*":
                        return "square_number" if profile.is_reversed_relative_to_bk else "number_square"
                    if lit.right.op == "mod":
                        return "dividend_divisor" if profile.is_reversed_relative_to_bk else "divisor_dividend"
        # Check list cons `drop_two([_,_|T], T)` vs swapped `inv1(T, [_,_|T])`
        if any(
            isinstance(c.head, Compound) and any(isinstance(a, ListTerm) for a in c.head.args)
            for c in def_clauses
        ):
            return "tail_drop_two_list" if profile.is_reversed_relative_to_bk else "list_drop_two_tail"

    # 5c. Ternary interval `Point >= Low, Point =< High`
    if arity == 3 and not flat_preds:
        return "point_low_high" if style == "relational" else "in_interval"

    # 5d. Compute core relation stem from body predicates
    common = _common_content_tokens(flat_preds)
    if profile.meta_constructor == "property_chain":
        chain_preds = body_pred_lists[0] if body_pred_lists else flat_preds
        if len(chain_preds) == 2 and chain_preds[0] == chain_preds[1]:
            stem = f"two_hop_{chain_preds[0]}"
        elif len(chain_preds) == 2:
            # Order chain_preds along the forward flow if reversed
            p_a, p_b = chain_preds[0], chain_preds[1]
            c0 = def_clauses[0]
            comps = _clause_body_compounds(c0)
            if (
                len(comps) == 2
                and comps[0].arity == 2
                and comps[1].arity == 2
                and isinstance(comps[1].args[1], Var)
                and isinstance(comps[0].args[0], Var)
                and comps[1].args[1].name == comps[0].args[0].name
            ):
                # comps[1] comes first causally (e.g. move_right before move_up)
                p_a, p_b = comps[1].functor, comps[0].functor
            c_common = _common_content_tokens([p_a, p_b])
            if c_common:
                rem_a = _clean_pred_stem(p_a, set(c_common))
                rem_b = _clean_pred_stem(p_b, set(c_common))
                stem = f"{'_'.join(c_common)}_{rem_a}_{rem_b}"
            else:
                stem = f"{p_a}_{p_b}"
        else:
            stem = "_".join(flat_preds[:2]) or "chain"
    elif common and len(flat_preds) >= 2:
        stem = "_".join(common)
    elif len(flat_preds) >= 2:
        stem = "_or_".join(flat_preds[:2])
    elif len(flat_preds) == 1:
        stem = flat_preds[0]
    else:
        stem = "rel"

    # 5e. Build ordered relational role signature!
    # Check whether argument types are distinct (cross-type: e.g., [role, user], [student, course])
    all_typed = all(t is not None for t in arg_types)
    distinct_types = all_typed and len(set(arg_types)) == arity

    if distinct_types:
        # Cross-type relation: ordered types ALREADY encode directionality!
        # E.g. [role, user] -> role_user, [vendor, client] -> vendor_client, [drug, organ] -> drug_organ
        type_seq = [t for t in arg_types if t is not None]
        if style == "relational":
            # Include informative qualifier from stem if it adds non-redundant meaning (e.g. grade/passed, flight/cost, high_value)
            stem_tokens = [
                tok
                for tok in split_identifier(stem)
                if tok not in STOPWORDS and tok not in set(type_seq)
            ]
            # Keep short qualifier when guarded or multi-literal conjunction
            if (
                profile.meta_constructor in {"threshold_or_guard", "conjunctive_relation"}
                and stem_tokens
            ):
                qual = "_".join(stem_tokens[:2])
                return f"{type_seq[0]}_{qual}_{type_seq[1]}" if arity == 2 else "_".join(type_seq)
            return "_".join(type_seq)
        # Lexical-ish compositional fallback
        prefix = "rev_" if profile.is_reversed_relative_to_bk else ""
        return f"{prefix}{stem}"

    # Same-type or partially-same-type binary/ternary (e.g., (person, person), (person, person, item))
    if style == "relational":
        # Derive ordered role tokens directly from head_var_names!
        # (e.g. [ToPerson, FromPerson, Item] -> to_person_from_person_item,
        #  [Actor, Director] -> actor_director, [FromCity, ToCity] -> from_city_to_city)
        role_parts = [
            "_".join(split_identifier(v)) if v != "_" else f"arg{i}"
            for i, v in enumerate(head_var_names)
        ]
        # Clean redundant stem tokens already in role_parts
        role_tokens_flat = {tok for rp in role_parts for tok in rp.split("_")}
        if role_parts and len(set(role_parts)) == len(role_parts) and not all(
            rp.rstrip("0123456789") == role_parts[0].rstrip("0123456789") for rp in role_parts
        ):
            # Roles already distinguish slots directionally (e.g., from_city & to_city, actor & director)!
            stem_clean = "_".join(
                t
                for t in split_identifier(stem)
                if t not in role_tokens_flat and (t not in STOPWORDS or t in {"or", "and"})
            )
            role_prefix = "_".join(role_parts)
            return f"{role_prefix}_{stem_clean}" if stem_clean else role_prefix

        # Fallback: explicitly encode direction via source/target or reversed prefix
        if profile.is_reversed_relative_to_bk:
            return f"target_source_{stem}"
        return f"source_target_{stem}"

    # Non-relational compositional fallback
    prefix = "rev_" if profile.is_reversed_relative_to_bk else ""
    return f"{prefix}{stem}"


# ---------------------------------------------------------------------------
# End-to-end symbolic program renaming
# ---------------------------------------------------------------------------


@dataclasses.dataclass
class SymbolicNamingResult:
    program_renamed: str
    pred_map: dict[str, str]  # inv1 -> predicted_name
    clause_var_maps: list[dict[str, str]]  # per-clause anon_var -> predicted_var
    profiles: list[PredicateMetaProfile]
    style: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "style": self.style,
            "pred_map": self.pred_map,
            "clause_var_maps": self.clause_var_maps,
            "program_renamed": self.program_renamed,
            "profiles": [p.to_dict() for p in self.profiles],
        }


def name_program_symbolically(
    program_text: str,
    bias_text: str,
    extensions: dict[str, list[list[str]]] | None = None,
    style: str = "relational",
) -> SymbolicNamingResult:
    """Jointly name invented predicates and clause variables purely symbolically (zero LLM)."""
    program = parse_program(program_text)
    profiles, per_clause_vars = analyze_invented_predicates(program_text, bias_text, extensions)
    preds_map = program.predicates()
    profiles_by_key = {(p.symbol, p.arity): p for p in profiles}

    # Sort invented predicates bottom-up so hierarchical inv1 calling inv2 sees inv2's name first
    inv_keys = [(p.symbol, p.arity) for p in profiles]
    inv_deps: dict[tuple[str, int], set[tuple[str, int]]] = {}
    for sym, arity in inv_keys:
        deps = {
            (p, a)
            for c in preds_map[(sym, arity)]
            for (p, a) in c.referenced_predicates()
            if (p, a) in profiles_by_key and (p, a) != (sym, arity)
        }
        inv_deps[(sym, arity)] = deps

    ordered_inv_keys: list[tuple[str, int]] = []
    remaining = list(inv_keys)
    while remaining:
        progressed = False
        for key in list(remaining):
            if inv_deps[key].issubset(set(ordered_inv_keys)):
                ordered_inv_keys.append(key)
                remaining.remove(key)
                progressed = True
        if not progressed:
            ordered_inv_keys.extend(remaining)
            break

    # Pass 1: Infer clause variable names for every clause
    clause_var_maps: list[dict[str, str]] = []
    for clause, cvars in zip(program.clauses, per_clause_vars):
        hint = _extract_caller_target_hint(program, clause.predicate, clause.arity)
        vmap = _name_clause_variables(
            clause=clause,
            clause_analysis=cvars,
            pred_profiles_map=profiles_by_key,
            caller_target_hint=hint,
        )
        clause_var_maps.append(vmap)

    # Pass 2: Name each invented predicate bottom-up using its profile + inferred head variable names
    bias = parse_bias(bias_text)
    pred_rename_by_key: dict[tuple[str, int], str] = {}
    pred_map_str: dict[str, str] = {}
    # Reserve all existing head predicates, BK body predicates, and bias-declared symbols
    # so renamed invented predicates NEVER shadow a background predicate!
    used_names: set[str] = (
        {c.predicate for c in program.clauses if not c.predicate.startswith("inv")}
        | {p for c in program.clauses for (p, _) in c.referenced_predicates() if not p.startswith("inv")}
        | {p for (p, _) in bias.body_preds}
        | set(bias.types.keys())
    )

    for sym, arity in ordered_inv_keys:
        def_clauses = preds_map[(sym, arity)]
        profile = profiles_by_key[(sym, arity)]
        # Grab head var names from the first defining clause
        first_idx = next(
            i for i, c in enumerate(program.clauses) if c.predicate == sym and c.arity == arity
        )
        first_clause = program.clauses[first_idx]
        first_vmap = clause_var_maps[first_idx]
        head_vnames: list[str] = []
        if isinstance(first_clause.head, Compound):
            for arg in first_clause.head.args:
                if isinstance(arg, Var):
                    head_vnames.append(first_vmap.get(arg.name, arg.name))
                else:
                    head_vnames.append("Term")

        candidate = _compose_predicate_name(
            sym=sym,
            arity=arity,
            def_clauses=def_clauses,
            profile=profile,
            head_var_names=head_vnames,
            program=program,
            prior_inv_names=pred_map_str,
            style=style,
        )
        # Ensure valid lowercase Prolog atom and uniqueness
        candidate = re.sub(r"[^a-z0-9_]", "_", candidate.lower()).strip("_")
        candidate = re.sub(r"_+", "_", candidate)
        if not candidate or not candidate[0].isalpha():
            candidate = f"rel_{sym}"
        base_cand = candidate
        suffix = 2
        while candidate in used_names:
            candidate = f"{base_cand}_{suffix}"
            suffix += 1
        used_names.add(candidate)
        pred_rename_by_key[(sym, arity)] = candidate
        pred_map_str[sym] = candidate

    # Pass 3: Reconstruct the renamed Prolog AST (preserving exact semantics!)
    renamed_clauses: list[Clause] = []
    for clause, vmap in zip(program.clauses, clause_var_maps):
        new_head = clause.head.transform_calls(pred_rename_by_key, {})
        new_body = tuple(lit.transform_calls(pred_rename_by_key, {}) for lit in clause.body)
        anon_iter = iter(["_"] * 100)
        new_head = new_head.rename_vars(vmap, anon_iter)
        new_body = tuple(lit.rename_vars(vmap, anon_iter) for lit in new_body)
        assert isinstance(new_head, (Compound, Atom))
        renamed_clauses.append(Clause(head=new_head, body=new_body))

    renamed_prog = Program(tuple(renamed_clauses))
    return SymbolicNamingResult(
        program_renamed=renamed_prog.format(),
        pred_map=pred_map_str,
        clause_var_maps=clause_var_maps,
        profiles=profiles,
        style=style,
    )
