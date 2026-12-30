"""Symbolic meta-level, ontological-pattern, and consequence-finding analyzer.

Purely symbolic (zero LLM). Given a Prolog program, bias.pl type/direction metadata,
and optional extensional ground tuples, computes for every invented predicate:
- Bidirectional type propagation across clauses & call sites + disjointness clash detection
- Meta-level constructor / OWL 2 RL pattern classification
- Exact argument-order / owl:inverseOf reversal detection & library(yall) adapter
- Deduced algebraic & subsumption properties (consequence profile)
- Downstream abductive caller role & structural artifact flagging (disconnected joins,
  heterogeneous non-recursive clause depths, cross-clause type clashes).
"""

from __future__ import annotations

import collections
import dataclasses
from typing import Any

from predicate_naming.prolog import (
    Atom,
    Clause,
    Compound,
    InfixOp,
    ListTerm,
    Number,
    PrefixOp,
    Program,
    Term,
    Var,
    parse_bias,
    parse_program,
)


@dataclasses.dataclass
class VarOccurrence:
    predicate: str
    arity: int
    arg_pos: int
    context: str  # "head", "body", "list_head", "list_tail", "negated", "arith_lhs", "arith_rhs", "compare"


@dataclasses.dataclass
class ClauseVarAnalysis:
    var_name: str
    inferred_types: list[str]
    has_type_clash: bool
    occurrences: list[VarOccurrence]
    count: int
    is_singleton: bool
    is_head_var: bool
    is_join_var: bool
    is_list_head: bool
    is_list_tail: bool
    is_arith_output: bool
    is_arith_input: bool
    is_accumulator: bool = False


@dataclasses.dataclass
class PredicateMetaProfile:
    symbol: str
    arity: int
    inferred_arg_types: list[list[str]]
    canonical_arg_types: list[str | None]
    has_type_clash: bool
    type_clash_details: list[str]
    meta_constructor: str
    owl_correspondence: str
    is_reversed_relative_to_bk: bool
    bk_arg_permutation: list[int] | None
    canonical_yall_adapter: str | None
    subsumed_by_bk: list[str]
    algebraic_properties: dict[str, bool | None]
    downstream_role: dict[str, Any]
    nameability_verdict: str  # "coherent" | "borderline_disjunction" | "artifact"
    artifact_reasons: list[str]
    clause_vars: list[dict[str, ClauseVarAnalysis]]

    def to_dict(self) -> dict[str, Any]:
        return {
            "symbol": self.symbol,
            "arity": self.arity,
            "inferred_arg_types": self.inferred_arg_types,
            "canonical_arg_types": self.canonical_arg_types,
            "has_type_clash": self.has_type_clash,
            "type_clash_details": self.type_clash_details,
            "meta_constructor": self.meta_constructor,
            "owl_correspondence": self.owl_correspondence,
            "is_reversed_relative_to_bk": self.is_reversed_relative_to_bk,
            "bk_arg_permutation": self.bk_arg_permutation,
            "canonical_yall_adapter": self.canonical_yall_adapter,
            "subsumed_by_bk": self.subsumed_by_bk,
            "algebraic_properties": self.algebraic_properties,
            "downstream_role": self.downstream_role,
            "nameability_verdict": self.nameability_verdict,
            "artifact_reasons": self.artifact_reasons,
        }


# ---------------------------------------------------------------------------
# Helpers for inspecting AST terms & clauses
# ---------------------------------------------------------------------------

COMPARE_OPS = {"=", "\\=", "==", "\\==", "<", ">", "=<", ">=", "=:=", "=\\=", "#=", "#\\=", "#<", "#>", "#=<", "#>="}
ARITH_OPS = {"+", "-", "*", "/", "//", "mod", "rem"}


def _vars_in_term(term: Term) -> list[str]:
    out: list[str] = []
    term.collect_vars(out)
    return out


def _collect_var_occurrences_in_term(
    term: Term,
    pred: str,
    arity: int,
    arg_pos: int,
    context: str,
    out: dict[str, list[VarOccurrence]],
    types_map: dict[str, list[str]],
    var_types: dict[str, set[str]],
) -> None:
    """Recursively record variable occurrences and infer types from surrounding terms."""
    if isinstance(term, Var):
        out.setdefault(term.name, []).append(VarOccurrence(pred, arity, arg_pos, context))
        ptypes = types_map.get(pred)
        if ptypes and arg_pos < len(ptypes):
            if context in {"head", "body", "negated", "list_tail"}:
                var_types.setdefault(term.name, set()).add(ptypes[arg_pos])
            elif context == "list_head":
                # Element inside a list/strand/word/tokens
                container_t = ptypes[arg_pos]
                elem_t = {
                    "strand": "base",
                    "word": "char",
                    "chars": "char",
                    "tokens": "symbol",
                }.get(container_t, "element")
                var_types.setdefault(term.name, set()).add(elem_t)
        elif context in {"arith_lhs", "arith_rhs"}:
            var_types.setdefault(term.name, set()).add("int")
        return

    if isinstance(term, ListTerm):
        for elem in term.elements:
            _collect_var_occurrences_in_term(
                elem, pred, arity, arg_pos, "list_head", out, types_map, var_types
            )
        if term.tail is not None:
            _collect_var_occurrences_in_term(
                term.tail, pred, arity, arg_pos, "list_tail", out, types_map, var_types
            )
        return

    if isinstance(term, Compound):
        for i, arg in enumerate(term.args):
            _collect_var_occurrences_in_term(
                arg, term.functor, term.arity, i, context, out, types_map, var_types
            )
        return

    if isinstance(term, PrefixOp):
        sub_ctx = "negated" if term.op == "\\+" else context
        _collect_var_occurrences_in_term(
            term.operand, pred, arity, arg_pos, sub_ctx, out, types_map, var_types
        )
        return

    if isinstance(term, InfixOp):
        if term.op == "is":
            _collect_var_occurrences_in_term(
                term.left, "is", 2, 0, "arith_lhs", out, types_map, var_types
            )
            _collect_var_occurrences_in_term(
                term.right, "is", 2, 1, "arith_rhs", out, types_map, var_types
            )
        elif term.op in COMPARE_OPS:
            _collect_var_occurrences_in_term(
                term.left, term.op, 2, 0, "compare", out, types_map, var_types
            )
            _collect_var_occurrences_in_term(
                term.right, term.op, 2, 1, "compare", out, types_map, var_types
            )
        else:
            _collect_var_occurrences_in_term(
                term.left, term.op, 2, 0, context, out, types_map, var_types
            )
            _collect_var_occurrences_in_term(
                term.right, term.op, 2, 1, context, out, types_map, var_types
            )


def _body_compounds(clause: Clause) -> list[Compound]:
    """Return direct positive Compound goals in a clause body."""
    return [lit for lit in clause.body if isinstance(lit, Compound)]


def _body_has_negation(clause: Clause) -> bool:
    return any(isinstance(lit, PrefixOp) and lit.op == "\\+" for lit in clause.body)


def _body_has_arith_or_comp(clause: Clause) -> bool:
    return any(
        isinstance(lit, InfixOp) and (lit.op == "is" or lit.op in COMPARE_OPS)
        for lit in clause.body
    )


# ---------------------------------------------------------------------------
# Bidirectional type propagation across clauses & invented predicates
# ---------------------------------------------------------------------------


def analyze_program_types(
    program: Program,
    base_types: dict[str, list[str]],
) -> tuple[
    list[dict[str, ClauseVarAnalysis]],
    dict[tuple[str, int], list[set[str]]],
    dict[tuple[str, int], list[set[str]]],
]:
    """Propagate types bidirectionally across BK predicates, invented heads, and call sites.

    Returns:
      - per_clause_vars: list of {var_name: ClauseVarAnalysis} for each clause in program
      - def_arg_types: {(pred, arity): [set of types inferred from defining bodies]}
      - call_arg_types: {(pred, arity): [set of types inferred from call sites]}
    """
    # Step 1: Collect occurrences and direct BK types inside each clause
    clause_occs: list[dict[str, list[VarOccurrence]]] = []
    clause_vtypes: list[dict[str, set[str]]] = []

    for clause in program.clauses:
        occs: dict[str, list[VarOccurrence]] = {}
        vtypes: dict[str, set[str]] = {}
        if isinstance(clause.head, Compound):
            for i, arg in enumerate(clause.head.args):
                _collect_var_occurrences_in_term(
                    arg, clause.head.functor, clause.head.arity, i, "head", occs, base_types, vtypes
                )
        for lit in clause.body:
            if isinstance(lit, Compound):
                for i, arg in enumerate(lit.args):
                    _collect_var_occurrences_in_term(
                        arg, lit.functor, lit.arity, i, "body", occs, base_types, vtypes
                    )
            else:
                _collect_var_occurrences_in_term(lit, "", 0, 0, "body", occs, base_types, vtypes)
        clause_occs.append(occs)
        clause_vtypes.append(vtypes)

    # Step 2: Fixed-point bidirectional propagation through invented/helper predicates
    def_arg_types: dict[tuple[str, int], list[set[str]]] = {}
    call_arg_types: dict[tuple[str, int], list[set[str]]] = {}

    for clause in program.clauses:
        key = (clause.predicate, clause.arity)
        def_arg_types.setdefault(key, [set() for _ in range(clause.arity)])
        call_arg_types.setdefault(key, [set() for _ in range(clause.arity)])

    # Seed known types for non-invented predicates from base_types
    combined_types: dict[tuple[str, int], list[set[str]]] = {}
    for pred, tlist in base_types.items():
        combined_types[(pred, len(tlist))] = [{t} for t in tlist]

    def _infer_arg_term_types(term: Term, vtypes: dict[str, set[str]]) -> set[str]:
        if isinstance(term, Var):
            return set(vtypes.get(term.name, set()))
        if isinstance(term, ListTerm):
            return {"list"}
        if isinstance(term, Number):
            return {"int"}
        return set()

    def _assign_term_types(term: Term, types_to_add: set[str], vtypes: dict[str, set[str]]) -> bool:
        changed_local = False
        if isinstance(term, Var):
            bucket = vtypes.setdefault(term.name, set())
            before = len(bucket)
            bucket.update(types_to_add)
            if len(bucket) > before:
                changed_local = True
        elif isinstance(term, ListTerm) and term.tail is not None and isinstance(term.tail, Var):
            bucket = vtypes.setdefault(term.tail.name, set())
            before = len(bucket)
            bucket.update(types_to_add)
            if len(bucket) > before:
                changed_local = True
        return changed_local

    # Fixed-point loop (max 10 iterations is plenty for any DAG/recursion)
    for _ in range(10):
        changed = False
        # Propagate body vars -> head predicate def_arg_types
        for clause, vtypes in zip(program.clauses, clause_vtypes):
            key = (clause.predicate, clause.arity)
            if not isinstance(clause.head, Compound):
                continue
            for i, arg in enumerate(clause.head.args):
                inferred = _infer_arg_term_types(arg, vtypes)
                if inferred:
                    slot = def_arg_types[key][i]
                    before = len(slot)
                    slot.update(inferred)
                    if len(slot) > before:
                        changed = True
                    comb_slot = combined_types.setdefault(
                        key, [set() for _ in range(clause.arity)]
                    )[i]
                    before_c = len(comb_slot)
                    comb_slot.update(inferred)
                    if len(comb_slot) > before_c:
                        changed = True

        # Propagate caller body literals -> call_arg_types AND combined_types -> caller vars
        for clause, vtypes in zip(program.clauses, clause_vtypes):
            for lit in clause.body:
                comp = lit if isinstance(lit, Compound) else (
                    lit.operand if isinstance(lit, PrefixOp) and isinstance(lit.operand, Compound) else None
                )
                if comp is None:
                    continue
                ckey = (comp.functor, comp.arity)
                if ckey in call_arg_types:
                    for i, arg in enumerate(comp.args):
                        inferred = _infer_arg_term_types(arg, vtypes)
                        if inferred:
                            slot = call_arg_types[ckey][i]
                            before = len(slot)
                            slot.update(inferred)
                            if len(slot) > before:
                                changed = True
                            comb_slot = combined_types.setdefault(
                                ckey, [set() for _ in range(comp.arity)]
                            )[i]
                            before_c = len(comb_slot)
                            comb_slot.update(inferred)
                            if len(comb_slot) > before_c:
                                changed = True
                if ckey in combined_types:
                    for i, arg in enumerate(comp.args):
                        if combined_types[ckey][i] and _assign_term_types(arg, combined_types[ckey][i], vtypes):
                            changed = True

        # Propagate combined_types back into defining clause heads (only if not clashing!)
        for clause, vtypes in zip(program.clauses, clause_vtypes):
            key = (clause.predicate, clause.arity)
            if not isinstance(clause.head, Compound) or key not in combined_types:
                continue
            for i, arg in enumerate(clause.head.args):
                if (
                    combined_types[key][i]
                    and len(combined_types[key][i]) == 1
                    and _assign_term_types(arg, combined_types[key][i], vtypes)
                ):
                    changed = True

        # Propagate equality / arithmetic constraints within a clause (`X = Y`, `X \= Y`, `A < B`)
        for clause, vtypes in zip(program.clauses, clause_vtypes):
            for lit in clause.body:
                if (
                    isinstance(lit, InfixOp)
                    and lit.op in {"=", "\\=", "==", "\\==", "<", ">", "=<", ">=", "=:=", "=\\="}
                    and isinstance(lit.left, Var)
                    and isinstance(lit.right, Var)
                ):
                        lt = vtypes.get(lit.left.name, set())
                        rt = vtypes.get(lit.right.name, set())
                        if lit.op in {"<", ">", "=<", ">=", "=:=", "=\\="}:
                            union = lt | rt | ({"int"} if not (lt | rt) else set())
                        else:
                            union = lt | rt
                        if union:
                            if _assign_term_types(lit.left, union, vtypes):
                                changed = True
                            if _assign_term_types(lit.right, union, vtypes):
                                changed = True

        if not changed:
            break

    # Step 3: Build structured ClauseVarAnalysis per clause
    per_clause_vars: list[dict[str, ClauseVarAnalysis]] = []
    for clause, occs, vtypes in zip(program.clauses, clause_occs, clause_vtypes):
        head_vars = set(_vars_in_term(clause.head))
        clause_analysis: dict[str, ClauseVarAnalysis] = {}
        # Count distinct body literals each variable appears in
        body_lit_counts: collections.Counter[str] = collections.Counter()
        for lit in clause.body:
            for v in set(_vars_in_term(lit)):
                body_lit_counts[v] += 1

        for vname, v_occs in occs.items():
            inferred = sorted(vtypes.get(vname, set()))
            # Drop generic "element" if a more specific element type was inferred
            if len(inferred) > 1 and "element" in inferred:
                inferred = [t for t in inferred if t != "element"]
            count = len(v_occs)
            clause_analysis[vname] = ClauseVarAnalysis(
                var_name=vname,
                inferred_types=inferred,
                has_type_clash=len(inferred) > 1,
                occurrences=v_occs,
                count=count,
                is_singleton=(count == 1),
                is_head_var=(vname in head_vars),
                is_join_var=(body_lit_counts[vname] >= 2),
                is_list_head=any(o.context == "list_head" for o in v_occs),
                is_list_tail=any(o.context == "list_tail" for o in v_occs),
                is_arith_output=any(o.context == "arith_lhs" for o in v_occs),
                is_arith_input=any(o.context == "arith_rhs" for o in v_occs),
            )
        per_clause_vars.append(clause_analysis)

    return per_clause_vars, def_arg_types, call_arg_types


# ---------------------------------------------------------------------------
# Reversal / argument-flow analysis & meta-level constructor classification
# ---------------------------------------------------------------------------


def _detect_reversal_for_clause(clause: Clause, head_vars: list[str]) -> tuple[bool | None, list[int] | None]:
    """Detect whether a single defining clause reverses head arguments relative to BK flow.

    Returns (is_reversed, bk_perm) where:
      - is_reversed is True (reversed), False (canonical), or None (undetermined/symmetric)
      - bk_perm maps head index -> canonical BK slot index when applicable.
    """
    arity = len(head_vars)
    if arity < 2:
        return None, None

    pos_comps = _body_compounds(clause)

    # Case 1: Single positive body literal containing all head vars (e.g., inv1(A,B) :- mother(B,A))
    if len(pos_comps) == 1:
        lit = pos_comps[0]
        lit_var_args = [a.name if isinstance(a, Var) else None for a in lit.args]
        if all(hv in lit_var_args for hv in head_vars):
            positions = [lit_var_args.index(hv) for hv in head_vars]
            is_rev = positions[0] > positions[1]
            return is_rev, positions

    # Case 2: Multiple positive binary/n-ary literals — check directed chain flow!
    if arity == 2:
        h0, h1 = head_vars
        # Build directed graph from binary body predicates p(X, Y): X -> Y
        adj: dict[str, set[str]] = collections.defaultdict(set)
        for lit in pos_comps:
            if lit.arity == 2 and isinstance(lit.args[0], Var) and isinstance(lit.args[1], Var):
                adj[lit.args[0].name].add(lit.args[1].name)

        def _reachable(src: str, dst: str) -> bool:
            seen = {src}
            queue = collections.deque([src])
            while queue:
                cur = queue.popleft()
                if cur == dst:
                    return True
                for nxt in adj.get(cur, ()):
                    if nxt not in seen:
                        seen.add(nxt)
                        queue.append(nxt)
            return False

        fwd = _reachable(h0, h1)
        bwd = _reachable(h1, h0)
        if fwd and not bwd:
            return False, [0, 1]
        if bwd and not fwd:
            return True, [1, 0]

    # Case 3: Arithmetic `is` flow (`B is A * A` -> forward; `A is B * B` -> reversed)
    if arity == 2:
        h0, h1 = head_vars
        for lit in clause.body:
            if isinstance(lit, InfixOp) and lit.op == "is":
                lhs_vars = set(_vars_in_term(lit.left))
                rhs_vars = set(_vars_in_term(lit.right))
                if h1 in lhs_vars and h0 in rhs_vars:
                    return False, [0, 1]
                if h0 in lhs_vars and h1 in rhs_vars:
                    return True, [1, 0]
                # Check `Rem is Dividend mod Divisor`
                if isinstance(lit.right, InfixOp) and lit.right.op == "mod":
                    divd = set(_vars_in_term(lit.right.left))
                    divs = set(_vars_in_term(lit.right.right))
                    if h0 in divs and h1 in divd:
                        return False, [0, 1]
                    if h1 in divs and h0 in divd:
                        return True, [1, 0]

    # Case 4: Structural head list cons (`drop_two([_,_|T], T)` vs `inv1(T, [_,_|T])`, `list_member(X, [X|_])` vs `inv1([X|_], X)`)
    if arity == 2 and isinstance(clause.head, Compound):
        a0, a1 = clause.head.args
        if isinstance(a0, ListTerm) and isinstance(a1, Var):
            # Container first, subterm second: check if a1 is the tail vs an element
            if a0.tail is not None and isinstance(a0.tail, Var) and a0.tail.name == a1.name:
                return False, [0, 1]  # list -> tail (canonical drop_two)
            if any(isinstance(e, Var) and e.name == a1.name for e in a0.elements):
                return True, [1, 0]  # [Elem|_], Elem (swapped list_member)
        if isinstance(a1, ListTerm) and isinstance(a0, Var):
            if a1.tail is not None and isinstance(a1.tail, Var) and a1.tail.name == a0.name:
                return True, [1, 0]  # Tail, [_,_|Tail] (swapped drop_two)
            if any(isinstance(e, Var) and e.name == a0.name for e in a1.elements):
                return False, [0, 1]  # Elem, [Elem|_] (canonical list_member)

    return None, None


def _is_symmetric_closure(clauses: list[Clause]) -> bool:
    """Detect `inv(A, B) :- p(A, B). inv(A, B) :- p(B, A).` (or pairs of such clauses)."""
    if len(clauses) < 2:
        return False
    pred_dirs: dict[str, set[tuple[int, int]]] = collections.defaultdict(set)
    for c in clauses:
        if not isinstance(c.head, Compound) or c.head.arity != 2:
            return False
        if not all(isinstance(a, Var) for a in c.head.args):
            return False
        h0, h1 = c.head.args[0].name, c.head.args[1].name
        comps = _body_compounds(c)
        if len(comps) != 1 or comps[0].arity != 2:
            return False
        b0, b1 = comps[0].args
        if not (isinstance(b0, Var) and isinstance(b1, Var)):
            return False
        if (b0.name, b1.name) == (h0, h1):
            pred_dirs[comps[0].functor].add((0, 1))
        elif (b0.name, b1.name) == (h1, h0):
            pred_dirs[comps[0].functor].add((1, 0))
        else:
            return False
    return bool(pred_dirs) and all(dirs == {(0, 1), (1, 0)} for dirs in pred_dirs.values())


def _is_recursive_accumulator(clauses: list[Clause], pred: str, arity: int) -> bool:
    if arity != 3 or len(clauses) < 2:
        return False
    has_base_id = False
    has_rec = False
    for c in clauses:
        if not isinstance(c.head, Compound):
            continue
        args = c.head.args
        # Base case like inv([], A, A) or inv(0, A, A)
        if (
            (not c.body or all(isinstance(lit, InfixOp) for lit in c.body))
            and isinstance(args[1], Var)
            and isinstance(args[2], Var)
            and args[1].name == args[2].name
            and isinstance(args[0], (ListTerm, Number, Atom))
        ):
            has_base_id = True
        if (pred, arity) in c.referenced_predicates():
            has_rec = True
    return has_base_id and has_rec


def _has_suspicious_disconnected_join(clause: Clause) -> bool:
    """Return True if a caller splits simple head variables into disconnected existential joins.

    E.g., `descendant(A, B) :- inv1(C, B), inv1(A, D).` has two independent existential
    subgoals with zero unification linking A and B. Excludes structural list heads `[H|T]`,
    pure unary filters `p(A), p(B)`, and clauses with an intentionally unused head variable.
    """
    if not isinstance(clause.head, Compound) or clause.head.arity < 2 or not clause.body:
        return False
    # Exclude structural cons/compound head destructuring like `[H|T]`
    if not all(isinstance(a, Var) for a in clause.head.args):
        return False
    head_vars = [a.name for a in clause.head.args if isinstance(a, Var) and a.name != "_"]
    unique_hvars = list(dict.fromkeys(head_vars))
    if len(unique_hvars) < 2:
        return False

    body_vars: set[str] = set()
    for lit in clause.body:
        body_vars.update(v for v in _vars_in_term(lit) if v != "_")
    # If some head arg is unused in this clause (e.g. intervals_overlap), don't flag
    if not all(hv in body_vars for hv in unique_hvars):
        return False
    # Require at least one existential (non-head) variable in the body
    existential_vars = body_vars - set(unique_hvars)
    if not existential_vars:
        return False

    adj: dict[str, set[str]] = collections.defaultdict(set)
    for lit in clause.body:
        lvars = [v for v in _vars_in_term(lit) if v != "_"]
        for v1 in lvars:
            for v2 in lvars:
                if v1 != v2:
                    adj[v1].add(v2)

    start = unique_hvars[0]
    visited = {start}
    queue = collections.deque([start])
    while queue:
        cur = queue.popleft()
        for nxt in adj.get(cur, ()):
            if nxt not in visited:
                visited.add(nxt)
                queue.append(nxt)
    return not all(hv in visited for hv in unique_hvars)


def _compute_algebraic_properties(
    arity: int,
    pos_tuples: list[list[str]],
    is_sym_closure: bool,
) -> dict[str, bool | None]:
    """Compute algebraic/relational consequences from extensional tuples & syntactic form."""
    if arity != 2 or not pos_tuples:
        return {
            "symmetric": True if is_sym_closure else None,
            "asymmetric": False if is_sym_closure else None,
            "irreflexive": None,
            "transitive": None,
            "functional": None,
            "inverse_functional": None,
        }
    pairs = {(t[0], t[1]) for t in pos_tuples if len(t) == 2}
    if not pairs:
        return {
            "symmetric": None,
            "asymmetric": None,
            "irreflexive": None,
            "transitive": None,
            "functional": None,
            "inverse_functional": None,
        }

    symmetric = all((b, a) in pairs for (a, b) in pairs)
    asymmetric = all((b, a) not in pairs for (a, b) in pairs)
    irreflexive = all(a != b for (a, b) in pairs)

    # Check transitivity on observed 2-hop pairs
    two_hop = {(a, c) for (a, b) in pairs for (b2, c) in pairs if b == b2}
    transitive = all(p in pairs for p in two_hop) if two_hop else None

    out_deg: dict[str, set[str]] = collections.defaultdict(set)
    in_deg: dict[str, set[str]] = collections.defaultdict(set)
    for a, b in pairs:
        out_deg[a].add(b)
        in_deg[b].add(a)
    functional = all(len(vs) == 1 for vs in out_deg.values())
    inv_functional = all(len(vs) == 1 for vs in in_deg.values())

    return {
        "symmetric": symmetric,
        "asymmetric": asymmetric,
        "irreflexive": irreflexive,
        "transitive": transitive,
        "functional": functional,
        "inverse_functional": inv_functional,
    }


def analyze_invented_predicates(
    program_text: str,
    bias_text: str,
    extensions: dict[str, list[list[str]]] | None = None,
) -> tuple[list[PredicateMetaProfile], list[dict[str, ClauseVarAnalysis]]]:
    """Run full symbolic meta-level, ontological, and consequence analysis on a program.

    Returns (profiles_for_inv_predicates, all_clause_var_analyses).
    """
    program = parse_program(program_text)
    bias = parse_bias(bias_text)
    per_clause_vars, _def_arg_types, call_arg_types = analyze_program_types(program, bias.types)

    preds_map = program.predicates()
    inv_keys = sorted((p, a) for (p, a) in preds_map if p.startswith("inv"))

    profiles: list[PredicateMetaProfile] = []
    for sym, arity in inv_keys:
        def_clauses = preds_map[(sym, arity)]
        def_clause_indices = [
            idx
            for idx, c in enumerate(program.clauses)
            if c.predicate == sym and c.arity == arity
        ]
        inv_clause_vars = [per_clause_vars[i] for i in def_clause_indices]

        # 1. Cross-clause & call-site type analysis (disjointness clash detection!)
        # Inspect per-clause inferred head argument types directly from body literals
        per_slot_types: list[set[str]] = [set() for _ in range(arity)]
        clash_details: list[str] = []

        # Collect body-only inferred types per defining clause
        body_only_vars, _, _ = analyze_program_types(Program(tuple(def_clauses)), bias.types)
        clause_slot_types: list[list[set[str]]] = []
        for c, cvars in zip(def_clauses, body_only_vars):
            slots: list[set[str]] = [set() for _ in range(arity)]
            if isinstance(c.head, Compound):
                for pos, arg in enumerate(c.head.args):
                    if isinstance(arg, Var) and arg.name in cvars:
                        slots[pos].update(cvars[arg.name].inferred_types)
                    elif isinstance(arg, ListTerm):
                        slots[pos].add("list")
                    elif isinstance(arg, Number):
                        slots[pos].add("int")
            clause_slot_types.append(slots)
            for pos in range(arity):
                per_slot_types[pos].update(slots[pos])

        # Also incorporate call-site types when a slot had no defining body type
        call_slots = call_arg_types.get((sym, arity), [set() for _ in range(arity)])
        for pos in range(arity):
            if not per_slot_types[pos] and call_slots[pos]:
                per_slot_types[pos].update(call_slots[pos])
            elif per_slot_types[pos] and call_slots[pos]:
                # Check if defining clause types conflict with call-site types
                diff_call = call_slots[pos] - per_slot_types[pos] - {"element"}
                if diff_call:
                    per_slot_types[pos].update(diff_call)

        # Clean generic "element" when specific type present
        inferred_arg_types: list[list[str]] = []
        canonical_arg_types: list[str | None] = []
        has_type_clash = False
        for pos in range(arity):
            ts = sorted(per_slot_types[pos])
            if len(ts) > 1 and "element" in ts:
                ts = [t for t in ts if t != "element"]
            inferred_arg_types.append(ts)
            if len(ts) == 1:
                canonical_arg_types.append(ts[0])
            elif len(ts) > 1:
                has_type_clash = True
                canonical_arg_types.append(None)
                clash_details.append(f"arg{pos} has conflicting types {ts}")
            else:
                canonical_arg_types.append(None)

        # 2. Subsumption & reversal detection across defining clauses
        is_sym_closure = _is_symmetric_closure(def_clauses)
        is_recursive = any((sym, arity) in c.referenced_predicates() for c in def_clauses)
        calls_other_inv = any(
            p.startswith("inv") and p != sym
            for c in def_clauses
            for (p, _) in c.referenced_predicates()
        )

        rev_votes: list[bool] = []
        perm_votes: list[list[int]] = []
        subsumed_by_bk: list[str] = []

        for c in def_clauses:
            head_var_names = [
                a.name if isinstance(a, Var) else f"_term{idx}"
                for idx, a in enumerate(c.head.args)
            ] if isinstance(c.head, Compound) else []
            is_rev, perm = _detect_reversal_for_clause(c, head_var_names)
            if is_rev is not None:
                rev_votes.append(is_rev)
            if perm is not None:
                perm_votes.append(perm)

            # Check direct single-literal subsumption (`p ⊑ inv_k`)
            comps = _body_compounds(c)
            if len(comps) == 1 and len(c.body) == 1:
                lit = comps[0]
                if not lit.functor.startswith("inv") and lit.arity == arity:
                    tag = f"{lit.functor}/{lit.arity}"
                    if is_rev:
                        tag += " (reversed)"
                    if tag not in subsumed_by_bk:
                        subsumed_by_bk.append(tag)

        is_reversed = (
            not is_sym_closure
            and bool(rev_votes)
            and all(rev_votes)
        )
        bk_perm = perm_votes[0] if is_reversed and perm_votes else None

        canonical_yall: str | None = None
        if is_reversed and bk_perm is not None:
            hvars = [chr(ord("A") + i) for i in range(arity)]
            # Invert permutation: canonical arg at pos p gets hvar at bk_perm.index(p)
            canon_args = [hvars[bk_perm.index(p)] for p in range(arity)]
            canonical_yall = f"[{', '.join(hvars)}] >> {sym}_canonical({', '.join(canon_args)})"

        # 3. Downstream caller role & structural artifact checks
        caller_clauses = [
            c
            for c in program.clauses
            if c.predicate != sym and (sym, arity) in c.referenced_predicates()
        ]
        call_count = sum(
            sum(1 for (p, a) in c.referenced_predicates() if (p, a) == (sym, arity))
            for c in caller_clauses
        )
        is_recursive_caller = any(
            (c.predicate, c.arity) in c.referenced_predicates() for c in caller_clauses
        )
        is_negated_in_caller = any(
            isinstance(lit, PrefixOp)
            and lit.op == "\\+"
            and isinstance(lit.operand, Compound)
            and lit.operand.functor == sym
            and lit.operand.arity == arity
            for c in caller_clauses
            for lit in c.body
        )
        is_chained_in_caller = any(
            sum(1 for (p, a) in c.referenced_predicates() if (p, a) == (sym, arity)) >= 2
            for c in caller_clauses
        )
        disconnected_caller = any(_has_suspicious_disconnected_join(c) for c in caller_clauses)

        # Heterogeneous non-recursive clauses (e.g., fusing a 1-hop `mother` fact with a
        # predicate-disjoint 2-hop `father, father` chain, unlike bounded transitive extensions
        # that share the base predicate `direct_import`).
        body_lens = {len(c.body) for c in def_clauses}
        short_preds = {
            p for c in def_clauses if len(c.body) == 1 for (p, _) in c.referenced_predicates()
        }
        long_preds = {
            p for c in def_clauses if len(c.body) >= 2 for (p, _) in c.referenced_predicates()
        }
        has_heterogeneous_clauses = (
            not is_recursive
            and len(def_clauses) >= 2
            and len(body_lens) > 1
            and min(body_lens) == 1
            and max(body_lens) >= 2
            and not (short_preds & long_preds)
            and not any(_body_has_arith_or_comp(c) or _body_has_negation(c) for c in def_clauses)
        )

        downstream_role = {
            "callers": sorted({f"{c.predicate}/{c.arity}" for c in caller_clauses}),
            "call_count": call_count,
            "is_recursive_caller": is_recursive_caller,
            "is_chained_in_caller": is_chained_in_caller,
            "is_negated_in_caller": is_negated_in_caller,
            "has_disconnected_caller_join": disconnected_caller,
            "has_heterogeneous_clauses": has_heterogeneous_clauses,
        }

        # 4. Meta-level constructor & OWL 2 RL correspondence
        artifact_reasons: list[str] = []
        if has_type_clash:
            artifact_reasons.append(f"Cross-clause type clash: {'; '.join(clash_details)}")
        if disconnected_caller:
            artifact_reasons.append("Caller head variables are disconnected across body joins")
        if has_heterogeneous_clauses:
            artifact_reasons.append(
                f"Non-recursive heterogeneous clause depths {sorted(body_lens)} fused into one predicate"
            )

        pos_tuples = (extensions or {}).get(f"{sym}/{arity}", [])
        alg_props = _compute_algebraic_properties(arity, pos_tuples, is_sym_closure)

        # Classify constructor
        if has_type_clash:
            constructor = "incoherent_type_clash"
            owl_corr = "BFO Disjointness Violation (incoherent class/property)"
        elif disconnected_caller or has_heterogeneous_clauses:
            constructor = "artifact_overfit_hybrid"
            owl_corr = "Non-universal overfit hybrid (disconnected join / heterogeneous depths)"
        elif _is_recursive_accumulator(def_clauses, sym, arity):
            constructor = "recursive_accumulator"
            owl_corr = "Tail-recursive accumulator helper"
        elif is_recursive:
            constructor = "recursive_structural"
            owl_corr = "Inductive / recursive relation"
        elif is_sym_closure:
            constructor = "symmetric_closure"
            owl_corr = "owl:SymmetricProperty closure"
        elif calls_other_inv:
            constructor = "hierarchical_composition"
            owl_corr = "Hierarchical OWL EquivalentClass (composed over invented concept)"
        elif len(def_clauses) >= 2 and all(len(c.body) == 1 for c in def_clauses):
            if arity == 1:
                constructor = "disjunctive_union_class"
                owl_corr = "rdfs:subClassOf union (superclass)"
            elif arity == 2:
                constructor = "disjunctive_union_property"
                owl_corr = (
                    "owl:inverseOf + rdfs:subPropertyOf union"
                    if is_reversed
                    else "rdfs:subPropertyOf union (super-property)"
                )
            else:
                constructor = "disjunctive_union_nary"
                owl_corr = (
                    "Reified n-ary event union (swapped roles)"
                    if is_reversed
                    else "Reified n-ary event union"
                )
        elif any(_body_has_arith_or_comp(c) or _body_has_negation(c) for c in def_clauses):
            constructor = "threshold_or_guard"
            owl_corr = "Restricted / guarded relation (datatype or negation constraint)"
        elif arity == 1 and len(def_clauses) == 1:
            comps = _body_compounds(def_clauses[0])
            if all(lit.arity == 1 for lit in comps):
                constructor = "conjunctive_intersection_class"
                owl_corr = "OWL ObjectIntersectionOf (A ⊓ B)"
            else:
                constructor = "existential_defined_class"
                owl_corr = "OWL ObjectSomeValuesFrom (∃R.C)"
        elif arity == 2 and len(def_clauses) == 1 and len(_body_compounds(def_clauses[0])) == 2:
            comps = _body_compounds(def_clauses[0])
            if all(lit.arity == 2 for lit in comps):
                constructor = "property_chain"
                owl_corr = (
                    "owl:inverseOf + owl:propertyChainAxiom"
                    if is_reversed
                    else "owl:propertyChainAxiom (composition)"
                )
            else:
                constructor = "conjunctive_relation"
                owl_corr = "Restricted binary relation (property + class guard)"
        else:
            constructor = "conjunctive_relation"
            owl_corr = "Composite Horn relation"

        # 5. Nameability verdict (BFO-inspired)
        if artifact_reasons:
            verdict = "artifact"
        elif constructor == "disjunctive_union_class":
            # Check if unary disjuncts look like unrelated qualities (heuristic borderline check:
            # e.g., disjuncts share no morphological token and include multi-word/structural qualities)
            disj_preds = [
                _body_compounds(c)[0].functor for c in def_clauses if _body_compounds(c)
            ]
            # Keep verdict clean: coherent unless flagged, or borderline if multi-property ad-hoc disjunction
            has_compound_quality = any("_" in p for p in disj_preds) and any(
                "_" not in p for p in disj_preds
            )
            verdict = "borderline_disjunction" if has_compound_quality else "coherent"
        else:
            verdict = "coherent"

        profiles.append(
            PredicateMetaProfile(
                symbol=sym,
                arity=arity,
                inferred_arg_types=inferred_arg_types,
                canonical_arg_types=canonical_arg_types,
                has_type_clash=has_type_clash,
                type_clash_details=clash_details,
                meta_constructor=constructor,
                owl_correspondence=owl_corr,
                is_reversed_relative_to_bk=is_reversed,
                bk_arg_permutation=bk_perm,
                canonical_yall_adapter=canonical_yall,
                subsumed_by_bk=subsumed_by_bk,
                algebraic_properties=alg_props,
                downstream_role=downstream_role,
                nameability_verdict=verdict,
                artifact_reasons=artifact_reasons,
                clause_vars=inv_clause_vars,
            )
        )

    return profiles, per_clause_vars
