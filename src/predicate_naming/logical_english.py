"""Deterministic Logical English (Controlled Natural Language) gloss compiler.

Bridges concise predicate/variable naming (`predicate_naming`) and deterministic
Kowalski-style Logical English (`gocam-sd`): every invented predicate or discovered
subgroup compiles from its shared Prolog AST into a two-part OBO/BFO-inspired entry:

  1. **Short Key / Signature** (e.g. `role_user(Role, User)` or
     `complex_substrate_immune_gene(Gene)`): compact, scannable, reusable in rules.
  2. **Deterministic Logical English Gloss** (zero-LLM, zero-hallucination): exact
     existential quantification, disjunction, negation, recursion, BFO artifact warnings,
     and directional phrasing—supporting both:
       - **Zero-ontology mode**: works on *any* Prolog/Popper program using only `bias.pl`
         types, AST structure, and joint variable names.
       - **Ontology-template mode**: accepts a lightweight domain micro-ontology mapping
         `(bk_pred, arity) -> "{0} <verbalization> {1}"` (plus optional CURIE labels),
         eliminating background-vocabulary direction ambiguity (just like RO templates
         in `gocam-sd`).
"""

from __future__ import annotations

import collections
import dataclasses
import re
from typing import Any

from predicate_naming.eval_harness import NamerPrediction
from predicate_naming.meta_analyzer import (
    analyze_invented_predicates,
)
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
class ConceptEntry:
    """Two-part OBO/BFO-style concept entry: short reusable key + lossless LE gloss."""

    original_symbol: str
    key: str
    signature: str
    arity: int
    arg_types: list[str | None]
    owl_correspondence: str
    nameability_verdict: str
    prolog_clauses: list[str]
    logical_english: str
    used_ontology_templates: bool
    direction_note: str | None = None
    artifact_warning: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def _humanize_snake(name: str) -> str:
    return re.sub(r"_+", " ", name.strip()).strip()


def _article(noun: str) -> str:
    clean = noun.strip().lower()
    if not clean:
        return "a"
    if clean.startswith(("user", "uni", "use", "eu", "one")):
        return "a"
    return "an" if clean[0] in {"a", "e", "i", "o", "u"} else "a"


def _strip_quotes(atom: str) -> str:
    if len(atom) >= 2 and atom[0] == "'" and atom[-1] == "'":
        return atom[1:-1]
    return atom


def _verbalize_term(
    term: Term,
    curie_labels: dict[str, str] | None = None,
    anon_type: str | None = None,
) -> str:
    if isinstance(term, Var):
        if term.name == "_":
            if anon_type:
                return f"some {_humanize_snake(anon_type)}"
            return "some entity"
        return term.name
    if isinstance(term, Number):
        return term.value
    if isinstance(term, Atom):
        raw = _strip_quotes(term.name)
        if curie_labels and raw in curie_labels:
            return f"'{curie_labels[raw]}' ({raw})"
        return f"'{raw}'" if ":" in raw or " " in raw else raw
    if isinstance(term, ListTerm):
        if not term.elements and term.tail is None:
            return "the empty list"
        elems = [_verbalize_term(e, curie_labels) for e in term.elements]
        if term.tail is not None:
            tail_s = _verbalize_term(term.tail, curie_labels)
            if all(isinstance(e, Var) and e.name == "_" for e in term.elements):
                n = len(term.elements)
                noun = "element" if n == 1 else "elements"
                return f"a list with {n} leading {noun} followed by tail {tail_s}"
            if len(elems) == 1:
                return f"a list with head {elems[0]} and tail {tail_s}"
            return f"a list starting with [{', '.join(elems)}] followed by tail {tail_s}"
        return f"the list [{', '.join(elems)}]"
    if isinstance(term, InfixOp):
        left = _verbalize_term(term.left, curie_labels)
        right = _verbalize_term(term.right, curie_labels)
        op_words = {
            "+": f"({left} plus {right})",
            "-": f"({left} minus {right})",
            "*": f"({left} times {right})",
            "/": f"({left} divided by {right})",
            "//": f"(integer quotient of {left} divided by {right})",
            "mod": f"(remainder of {left} divided by {right})",
        }
        return op_words.get(term.op, f"({left} {term.op} {right})")
    if isinstance(term, PrefixOp):
        return f"{term.op}{_verbalize_term(term.operand, curie_labels)}"
    if isinstance(term, Compound):
        args = ", ".join(_verbalize_term(a, curie_labels) for a in term.args)
        return f"{_humanize_snake(term.functor)}({args})"
    return term.format()


def _verbalize_literal(
    lit: Term,
    bk_types: dict[str, list[str]],
    ontology_templates: dict[tuple[str, int], str] | None = None,
    curie_labels: dict[str, str] | None = None,
    self_key: str | None = None,
    cite_symbols: bool = False,
) -> tuple[str, bool]:
    """Deterministically verbalize a single Prolog body literal into Logical English.

    Returns `(english_phrase, used_template)`.
    """
    # Negation-as-failure: `\+(Goal)`
    if isinstance(lit, PrefixOp) and lit.op == r"\+":
        inner, used = _verbalize_literal(
            lit.operand,
            bk_types=bk_types,
            ontology_templates=ontology_templates,
            curie_labels=curie_labels,
            self_key=self_key,
            cite_symbols=cite_symbols,
        )
        return f"it is not the case that ({inner})", used

    if isinstance(lit, Compound) and lit.functor == r"\+" and lit.arity == 1:
        inner, used = _verbalize_literal(
            lit.args[0],
            bk_types=bk_types,
            ontology_templates=ontology_templates,
            curie_labels=curie_labels,
            self_key=self_key,
            cite_symbols=cite_symbols,
        )
        return f"it is not the case that ({inner})", used

    # Infix arithmetic & comparison operators
    if isinstance(lit, InfixOp):
        lhs = _verbalize_term(lit.left, curie_labels)
        rhs = _verbalize_term(lit.right, curie_labels)
        cmp_map = {
            "is": f"{lhs} equals {rhs}",
            "=": f"{lhs} unifies with {rhs}",
            r"\=": f"{lhs} is distinct from {rhs}",
            "=:=": f"{lhs} is numerically equal to {rhs}",
            r"=\=": f"{lhs} is numerically different from {rhs}",
            "<": f"{lhs} is strictly less than {rhs}",
            "=<": f"{lhs} is at most {rhs}",
            ">": f"{lhs} is strictly greater than {rhs}",
            ">=": f"{lhs} is at least {rhs}",
            "==": f"{lhs} is identical to {rhs}",
            r"\==": f"{lhs} is not identical to {rhs}",
        }
        return cmp_map.get(lit.op, f"{lhs} {lit.op} {rhs}"), False

    if not isinstance(lit, Compound):
        return _verbalize_term(lit, curie_labels), False

    functor = lit.functor
    arity = lit.arity
    arg_types = bk_types.get(functor, [])
    v_args = [
        _verbalize_term(
            a,
            curie_labels=curie_labels,
            anon_type=arg_types[i] if i < len(arg_types) else None,
        )
        for i, a in enumerate(lit.args)
    ]

    # 1. Ontology / Kowalski LE template lookup (micro-ontology mode)
    if ontology_templates and (functor, arity) in ontology_templates:
        tmpl = ontology_templates[(functor, arity)]
        rendered = tmpl.format(*v_args)
        if cite_symbols:
            rendered = f"{rendered} [{functor}/{arity}]"
        return rendered, True

    # Recursive self-call
    if self_key and functor == self_key:
        if arity == 1:
            return f"{v_args[0]} recursively satisfies '{self_key}'", False
        return f"'{self_key}' recursively holds for ({', '.join(v_args)})", False

    # 2. Zero-ontology deterministic AST fallback (preserves exact slot direction!)
    words = _humanize_snake(functor)
    cite = f" [{functor}/{arity}]" if cite_symbols else ""

    if arity == 1:
        x = v_args[0]
        if functor.startswith("is_"):
            return f"{x} is {_humanize_snake(functor[3:])}{cite}", False
        if functor.startswith("has_"):
            return f"{x} has {_humanize_snake(functor[4:])}{cite}", False
        if functor.startswith("not_"):
            return f"{x} is not {_humanize_snake(functor[4:])}{cite}", False
        return f"{x} has property '{words}'{cite}", False

    if arity == 2:
        a0, a1 = v_args[0], v_args[1]
        # Explicit directional phrasing: first argument -> second argument (never ambiguous!)
        if functor.startswith("has_"):
            return f"{a0} has {_humanize_snake(functor[4:])} {a1}{cite}", False
        if functor.startswith("is_"):
            return f"{a0} is {_humanize_snake(functor[3:])} {a1}{cite}", False
        return f"{a0} relates via '{words}' to {a1}{cite}", False

    # Ternary or higher arity: preserve exact ordered slot tuple
    return f"relation '{words}' holds for ordered arguments ({', '.join(v_args)}){cite}", False


def _infer_renamed_var_types(
    clause: Clause,
    bk_types: dict[str, list[str]],
) -> dict[str, str]:
    """Infer a best-effort display type for body variables inside a renamed clause."""
    vtypes: dict[str, list[str]] = collections.defaultdict(list)

    def _scan(term: Term) -> None:
        if isinstance(term, Compound):
            ts = bk_types.get(term.functor, [])
            for i, arg in enumerate(term.args):
                if isinstance(arg, Var) and arg.name != "_" and i < len(ts):
                    if ts[i] not in vtypes[arg.name]:
                        vtypes[arg.name].append(ts[i])
                else:
                    _scan(arg)
        elif isinstance(term, PrefixOp):
            _scan(term.operand)
        elif isinstance(term, InfixOp):
            _scan(term.left)
            _scan(term.right)

    for lit in clause.body:
        _scan(lit)
    return {v: ts[0] for v, ts in vtypes.items() if ts}


def _verbalize_clause_body(
    clause: Clause,
    bk_types: dict[str, list[str]],
    ontology_templates: dict[tuple[str, int], str] | None,
    curie_labels: dict[str, str] | None,
    self_key: str,
    cite_symbols: bool,
) -> tuple[str, bool]:
    """Render a single clause body with explicit existential quantification for join vars."""
    head_vars: list[str] = []
    clause.head.collect_vars(head_vars)
    head_var_set = {v for v in head_vars if v != "_"}

    # Check if head has structural pattern constraints (e.g. `[]`, `[H|T]`, `0`)
    head_constraints: list[str] = []
    if isinstance(clause.head, Compound):
        for i, arg in enumerate(clause.head.args):
            if not isinstance(arg, Var):
                head_constraints.append(
                    f"argument {i + 1} is {_verbalize_term(arg, curie_labels)}"
                )

    body_vars: list[str] = []
    for lit in clause.body:
        lit.collect_vars(body_vars)
    existential_vars = [
        v for v in dict.fromkeys(body_vars) if v != "_" and v not in head_var_set
    ]
    var_types = _infer_renamed_var_types(clause, bk_types)

    phrases: list[str] = list(head_constraints)
    used_any_tmpl = False
    for lit in clause.body:
        phrase, used = _verbalize_literal(
            lit,
            bk_types=bk_types,
            ontology_templates=ontology_templates,
            curie_labels=curie_labels,
            self_key=self_key,
            cite_symbols=cite_symbols,
        )
        used_any_tmpl = used_any_tmpl or used
        phrases.append(phrase)

    if not phrases:
        return "it holds unconditionally (base fact)", used_any_tmpl

    joined = " and ".join(phrases) if len(phrases) <= 2 else ", ".join(phrases[:-1]) + f", and {phrases[-1]}"

    if existential_vars:
        ex_parts: list[str] = []
        for ev in existential_vars:
            t = var_types.get(ev)
            if t:
                t_words = _humanize_snake(t)
                ex_parts.append(f"{_article(t_words)} {t_words} {ev}")
            else:
                ex_parts.append(f"some {ev}")
        if len(ex_parts) == 1:
            prefix = f"there exists {ex_parts[0]} such that "
        else:
            prefix = f"there exist {', '.join(ex_parts[:-1])} and {ex_parts[-1]} such that "
        return prefix + joined, used_any_tmpl

    return joined, used_any_tmpl


def compile_logical_english_entries(
    program_abc: str,
    bias_pl: str,
    prediction: NamerPrediction,
    extensions: dict[str, list[list[str]]] | None = None,
    ontology_templates: dict[tuple[str, int], str] | None = None,
    curie_labels: dict[str, str] | None = None,
    cite_symbols: bool = False,
) -> list[ConceptEntry]:
    """Compile every invented predicate into a `(short_key, deterministic_LE_gloss)` ConceptEntry.

    Combines:
      - Phase 2's `PredicateMetaProfile` (types, OWL constructor, reversal proof, BFO artifact check),
      - Phase 2/3's `NamerPrediction` (short predicate key + joint renamed variables), and
      - Optional `ontology_templates` / `curie_labels` (micro-ontology mode, as in `gocam-sd`).
    """
    profiles, _ = analyze_invented_predicates(program_abc, bias_pl, extensions or {})
    bias = parse_bias(bias_pl)
    renamed_prog: Program = parse_program(prediction.program_renamed)

    entries: list[ConceptEntry] = []
    for prof in profiles:
        key = prediction.pred_map.get(prof.symbol, prof.symbol)
        def_clauses = [
            c for c in renamed_prog.clauses if c.predicate == key and c.arity == prof.arity
        ]
        if not def_clauses:
            continue

        # Build canonical signature from the first defining clause's head
        first_head = def_clauses[0].head
        if isinstance(first_head, Compound):
            sig_args: list[str] = []
            for i, a in enumerate(first_head.args):
                if isinstance(a, Var) and a.name != "_":
                    sig_args.append(a.name)
                else:
                    sig_args.append(f"Arg{i + 1}")
            sig = f"{key}({', '.join(sig_args)})"
        else:
            sig_args = [f"Arg{i + 1}" for i in range(prof.arity)]
            sig = f"{key}({', '.join(sig_args)})"

        # Build typed header sentence
        typed_args: list[str] = []
        for v, t in zip(sig_args, prof.canonical_arg_types):
            if t:
                t_words = _humanize_snake(t)
                typed_args.append(f"{_article(t_words)} {t_words} {v}")
            else:
                typed_args.append(v)

        if prof.arity == 1:
            header = f"{typed_args[0][0].upper() + typed_args[0][1:]} satisfies `{key}` if"
        else:
            header = f"The relation `{sig}` (for {', '.join(typed_args)}) holds if"

        # Compile each defining clause body deterministically
        body_texts: list[str] = []
        used_any_tmpl = False
        for c in def_clauses:
            txt, used = _verbalize_clause_body(
                clause=c,
                bk_types=bias.types,
                ontology_templates=ontology_templates,
                curie_labels=curie_labels,
                self_key=key,
                cite_symbols=cite_symbols,
            )
            # If this clause uses different head variable names (e.g. type-clashing Zendo1),
            # state the clause's head explicitly so co-reference remains 100% unambiguous.
            if isinstance(c.head, Compound):
                c_head_args = [
                    a.name if isinstance(a, Var) and a.name != "_" else f"Arg{i + 1}"
                    for i, a in enumerate(c.head.args)
                ]
                if c_head_args != sig_args:
                    txt = f"[for head ({', '.join(c_head_args)})] {txt}"
            used_any_tmpl = used_any_tmpl or used
            body_texts.append(txt)

        if len(body_texts) == 1:
            gloss = f"{header} {body_texts[0]}."
        else:
            bullets = "\n".join(f"  ({i + 1}) {bt};" for i, bt in enumerate(body_texts[:-1]))
            bullets += f"\n  ({len(body_texts)}) {body_texts[-1]}."
            gloss = f"{header} any of the following cases apply:\n{bullets}"

        # Explicit meta-level reversal note (owl:inverseOf)
        direction_note: str | None = None
        if prof.is_reversed_relative_to_bk and prof.nameability_verdict != "artifact":
            direction_note = (
                f"Direction note ({prof.owl_correspondence}): head arguments of `{sig}` are "
                f"reversed (permutation {prof.bk_arg_permutation}) relative to the underlying "
                f"background relation(s)."
            )
            gloss = f"{gloss}\n{direction_note}"

        # Explicit BFO ontological artifact warning
        artifact_warning: str | None = None
        if prof.nameability_verdict == "artifact":
            reasons = "; ".join(prof.artifact_reasons) if prof.artifact_reasons else "structural artifact"
            artifact_warning = (
                f"ONTOLOGICAL ARTIFACT WARNING: `{key}` is not a coherent reusable concept "
                f"({reasons})."
            )
            gloss = f"{artifact_warning}\n{gloss}"

        entries.append(
            ConceptEntry(
                original_symbol=f"{prof.symbol}/{prof.arity}",
                key=key,
                signature=sig,
                arity=prof.arity,
                arg_types=list(prof.canonical_arg_types),
                owl_correspondence=prof.owl_correspondence,
                nameability_verdict=prof.nameability_verdict,
                prolog_clauses=[c.format() for c in def_clauses],
                logical_english=gloss,
                used_ontology_templates=used_any_tmpl,
                direction_note=direction_note,
                artifact_warning=artifact_warning,
            )
        )
    return entries


def compile_single_rule_to_logical_english(
    prolog_rule: str,
    bias_pl: str = "",
    key: str | None = None,
    ontology_templates: dict[tuple[str, int], str] | None = None,
    curie_labels: dict[str, str] | None = None,
    cite_symbols: bool = False,
) -> str:
    """Convenience helper to compile any standalone Prolog rule (e.g. a discovered subgroup) to LE."""
    prog = parse_program(prolog_rule)
    bias = parse_bias(bias_pl) if bias_pl.strip() else parse_bias("")
    if not prog.clauses:
        return ""
    pred_name = key or prog.clauses[0].predicate
    arity = prog.clauses[0].arity
    first_head = prog.clauses[0].head
    if isinstance(first_head, Compound):
        sig_args = [
            a.name if isinstance(a, Var) and a.name != "_" else f"Arg{i + 1}"
            for i, a in enumerate(first_head.args)
        ]
    else:
        sig_args = [f"Arg{i + 1}" for i in range(arity)]
    sig = f"{pred_name}({', '.join(sig_args)})"

    head_types = bias.types.get(prog.clauses[0].predicate, [None] * arity)
    typed_args: list[str] = []
    for i, v in enumerate(sig_args):
        t = head_types[i] if i < len(head_types) else None
        if t:
            tw = _humanize_snake(t)
            typed_args.append(f"{_article(tw)} {tw} {v}")
        else:
            typed_args.append(v)

    if arity == 1:
        header = f"{typed_args[0][0].upper() + typed_args[0][1:]} satisfies `{pred_name}` if"
    else:
        header = f"The relation `{sig}` (for {', '.join(typed_args)}) holds if"

    bodies: list[str] = []
    for c in prog.clauses:
        bt, _ = _verbalize_clause_body(
            clause=c,
            bk_types=bias.types,
            ontology_templates=ontology_templates,
            curie_labels=curie_labels,
            self_key=pred_name,
            cite_symbols=cite_symbols,
        )
        bodies.append(bt)

    if len(bodies) == 1:
        return f"{header} {bodies[0]}."
    bullets = "\n".join(f"  ({i + 1}) {bt};" for i, bt in enumerate(bodies[:-1]))
    bullets += f"\n  ({len(bodies)}) {bodies[-1]}."
    return f"{header} any of the following cases apply:\n{bullets}"
