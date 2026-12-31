"""Phase 3 LLM and Neuro-Symbolic predicate & variable naming pipelines.

Implements all experimental systems and RQ2 signal ablations behind the unified
Phase 2 `NamerFn` interface:
- `predicate_only`: Post-hoc predicate renaming leaving variables A, B, C untouched
  (replicates Gentili et al., 2025).
- `joint_lexical`: Joint variable + predicate naming with concise verb/noun style.
- `joint_relational`: Joint variable + predicate naming with Triska `arg1_arg2` style.
- `neuro_symbolic_guarded`: Feeds Phase 2's symbolic meta-level profile (OWL constructor,
  `bias.pl` types, `owl:inverseOf` reversal warnings, algebraic consequences, BFO artifact
  abstention, symbolic variable scaffold) + Feitelson's 3-step cognitive scaffold.
- RQ2 ablations (`ablation_intension_only`, `ablation_intension_types`,
  `ablation_intension_types_calls`) varying information signals systematically.
"""

from __future__ import annotations

import collections
import dataclasses
import json
import re
from typing import Any

from predicate_naming.eval_harness import NamerFn, NamerPrediction
from predicate_naming.llm_clients import BaseLLMClient
from predicate_naming.meta_analyzer import (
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
from predicate_naming.symbolic_namer import name_program_symbolically, to_camel


@dataclasses.dataclass(frozen=True)
class LLMNamingConfig:
    mode: str  # "predicate_only" | "joint_lexical" | "joint_relational" | "neuro_symbolic_guarded" | "ablation_*"
    rename_variables: bool = True
    naming_style: str = "relational"  # "relational" | "lexical"
    include_types: bool = True
    include_call_sites: bool = True
    include_extensions: bool = True
    use_symbolic_guardrails: bool = False
    use_feitelson_scaffold: bool = False


PRESET_CONFIGS: dict[str, LLMNamingConfig] = {
    "predicate_only": LLMNamingConfig(
        mode="predicate_only",
        rename_variables=False,
        naming_style="lexical",
        include_types=False,
        include_call_sites=True,
        include_extensions=False,
        use_symbolic_guardrails=False,
        use_feitelson_scaffold=False,
    ),
    "joint_lexical": LLMNamingConfig(
        mode="joint_lexical",
        rename_variables=True,
        naming_style="lexical",
        include_types=True,
        include_call_sites=True,
        include_extensions=True,
        use_symbolic_guardrails=False,
        use_feitelson_scaffold=False,
    ),
    "joint_relational": LLMNamingConfig(
        mode="joint_relational",
        rename_variables=True,
        naming_style="relational",
        include_types=True,
        include_call_sites=True,
        include_extensions=True,
        use_symbolic_guardrails=False,
        use_feitelson_scaffold=False,
    ),
    "neuro_symbolic_guarded": LLMNamingConfig(
        mode="neuro_symbolic_guarded",
        rename_variables=True,
        naming_style="relational",
        include_types=True,
        include_call_sites=True,
        include_extensions=True,
        use_symbolic_guardrails=True,
        use_feitelson_scaffold=True,
    ),
    # RQ2 signal ablations (controlled against joint_relational)
    "ablation_intension_only": LLMNamingConfig(
        mode="ablation_intension_only",
        rename_variables=True,
        naming_style="relational",
        include_types=False,
        include_call_sites=False,
        include_extensions=False,
        use_symbolic_guardrails=False,
        use_feitelson_scaffold=False,
    ),
    "ablation_intension_types": LLMNamingConfig(
        mode="ablation_intension_types",
        rename_variables=True,
        naming_style="relational",
        include_types=True,
        include_call_sites=False,
        include_extensions=False,
        use_symbolic_guardrails=False,
        use_feitelson_scaffold=False,
    ),
    "ablation_intension_types_calls": LLMNamingConfig(
        mode="ablation_intension_types_calls",
        rename_variables=True,
        naming_style="relational",
        include_types=True,
        include_call_sites=True,
        include_extensions=False,
        use_symbolic_guardrails=False,
        use_feitelson_scaffold=False,
    ),
}


# ---------------------------------------------------------------------------
# Prolog identifier sanitization & semantic-preserving AST rewrite
# ---------------------------------------------------------------------------


def sanitize_pred_name(raw: str, fallback: str, reserved: set[str]) -> str:
    """Sanitize a predicted predicate name into a unique valid lowercase snake_case Prolog atom."""
    if not isinstance(raw, str) or not raw.strip():
        cand = fallback
    else:
        s = raw.strip()
        # Strip optional `/arity` suffix (e.g. `parent/2` -> `parent`)
        s = re.sub(r"/\d+$", "", s)
        # Convert CamelCase to snake_case
        s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
        s = re.sub(r"[^a-zA-Z0-9_]+", "_", s).lower().strip("_")
        s = re.sub(r"_+", "_", s)
        if not s or not s[0].isalpha():
            cand = fallback
        else:
            cand = s

    # Avoid shadowing any background/target/already-used predicate
    base = cand
    suffix = 2
    while cand in reserved:
        cand = f"{base}_{suffix}"
        suffix += 1
    return cand


def _violates_bfo_var_type(
    cand_name: str,
    inferred_type: str,
    declared_types: set[str],
) -> bool:
    """Return True if a proposed variable name invokes a disjoint `bias.pl` type.

    Example: naming an `order`-typed variable `Customer` or `VerifiedCustomer` when both
    `customer` and `order` are declared in `bias.pl` violates BFO type disjointness.
    """
    my_t = inferred_type.strip().lower()
    other_types = declared_types - {my_t}
    if not my_t or not other_types:
        return False
    base = _to_snake(re.sub(r"\d+$", "", cand_name.strip()))
    if not base:
        return False
    toks = [t for t in base.split("_") if t]
    if base == my_t or my_t in toks:
        return False
    return base in other_types or (bool(toks) and toks[-1] in other_types)


def sanitize_clause_var_map(
    clause: Clause,
    proposed: dict[str, Any],
    fallback_map: dict[str, str],
) -> dict[str, str]:
    """Ensure every variable in `clause` gets a valid, collision-free Prolog variable name.

    Crucial semantic safety checks:
    - Non-singleton variables (occurring >= 2 times) are NEVER mapped to `_`.
    - Two distinct variables in the same clause are NEVER mapped to the same name.
    """
    occs = clause.all_var_occurrences()
    counts = collections.Counter(occs)
    ordered_vars = list(dict.fromkeys(occs))

    cleaned: dict[str, str] = {}
    for v in ordered_vars:
        raw = proposed.get(v)
        fb = fallback_map.get(v, v)
        if v == "_":
            cleaned[v] = "_"
            continue
        if isinstance(raw, str):
            raw_s = raw.strip()
        else:
            raw_s = ""

        if raw_s == "_":
            # Only allow `_` if truly singleton in this clause!
            if counts[v] == 1:
                cleaned[v] = "_"
            else:
                cleaned[v] = fb if fb != "_" else to_camel(v)
        elif raw_s:
            # Ensure valid Prolog variable starting with uppercase letter
            name = re.sub(r"[^a-zA-Z0-9_]", "", raw_s)
            if not name:
                cleaned[v] = fb
            elif name == "_":
                cleaned[v] = "_" if counts[v] == 1 else fb
            elif name[0] == "_" and len(name) > 1:
                cleaned[v] = "_" if counts[v] == 1 else to_camel(name.lstrip("_"))
            elif not name[0].isupper():
                cleaned[v] = to_camel(name)
            else:
                cleaned[v] = name
        else:
            cleaned[v] = fb

    # Resolve any accidental variable collisions deterministically
    val_counts = collections.Counter(val for val in cleaned.values() if val != "_")
    seen: collections.Counter[str] = collections.Counter()
    final_map: dict[str, str] = {}
    for v in ordered_vars:
        val = cleaned[v]
        if val == "_":
            final_map[v] = "_"
        elif val_counts[val] > 1:
            seen[val] += 1
            final_map[v] = f"{val}{seen[val]}"
        else:
            final_map[v] = val
    return final_map


def apply_naming_to_program(
    program: Program,
    pred_map: dict[str, str],
    clause_var_maps: list[dict[str, str]],
) -> str:
    """Apply predicate and per-clause variable renamings cleanly to a Prolog Program AST."""
    pred_rename_by_key: dict[tuple[str, int], str] = {}
    for (p, a) in program.predicates():
        if p in pred_map:
            pred_rename_by_key[(p, a)] = pred_map[p]

    renamed_clauses: list[Clause] = []
    for clause, vmap in zip(program.clauses, clause_var_maps):
        new_head = clause.head.transform_calls(pred_rename_by_key, {})
        new_body = tuple(lit.transform_calls(pred_rename_by_key, {}) for lit in clause.body)
        anon_iter = iter(["_"] * 100)
        new_head = new_head.rename_vars(vmap, anon_iter)
        new_body = tuple(lit.rename_vars(vmap, anon_iter) for lit in new_body)
        assert isinstance(new_head, (Atom, Clause)) or hasattr(new_head, "format")
        renamed_clauses.append(Clause(head=new_head, body=new_body))  # type: ignore[arg-type]
    return Program(tuple(renamed_clauses)).format()


# ---------------------------------------------------------------------------
# Prompt builders
# ---------------------------------------------------------------------------


def _format_types_block(bias_text: str) -> str:
    bias = parse_bias(bias_text)
    if not bias.types:
        return "(none declared)"
    lines = [f"type({p}, ({', '.join(ts)}))." for p, ts in sorted(bias.types.items())]
    return "\n".join(lines)


def _format_extensions_block(extensions: dict[str, list[list[str]]], max_show: int = 6) -> str:
    if not extensions:
        return "(none available)"
    lines: list[str] = []
    for key, tuples in sorted(extensions.items()):
        if not tuples:
            continue
        sample = ", ".join(f"({', '.join(t)})" for t in tuples[:max_show])
        lines.append(f"{key}: {sample}")
    return "\n".join(lines) if lines else "(none available)"


def _to_snake(name: str) -> str:
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name.strip())
    s = re.sub(r"[^a-zA-Z0-9_]+", "_", s).lower().strip("_")
    return re.sub(r"_+", "_", s)


def _permute_term_calls(
    term: Term,
    inv_perms: dict[tuple[str, int], list[int]],
) -> Term:
    """Recursively reorder arguments of reversed invented predicates into canonical BK order."""
    if isinstance(term, Compound):
        new_args = [_permute_term_calls(a, inv_perms) for a in term.args]
        key = (term.functor, term.arity)
        if key in inv_perms:
            perm = inv_perms[key]
            new_args = [new_args[i] for i in perm]
        return Compound(term.functor, tuple(new_args))
    if isinstance(term, ListTerm):
        return ListTerm(
            tuple(_permute_term_calls(e, inv_perms) for e in term.elements),
            _permute_term_calls(term.tail, inv_perms) if term.tail is not None else None,
        )
    if isinstance(term, InfixOp):
        return InfixOp(
            term.op,
            _permute_term_calls(term.left, inv_perms),
            _permute_term_calls(term.right, inv_perms),
        )
    if isinstance(term, PrefixOp):
        return PrefixOp(term.op, _permute_term_calls(term.operand, inv_perms))
    return term


def _alpha_var_name(idx: int) -> str:
    return chr(ord("A") + idx) if idx < 26 else f"V{idx - 25}"


def _canonicalize_reversed_program(
    program: Program,
    profiles: list[PredicateMetaProfile],
    extensions: dict[str, list[list[str]]],
    artifact_syms: set[str],
) -> tuple[
    Program,
    dict[str, list[list[str]]],
    dict[str, list[int]],
    list[dict[str, str]],
]:
    """Functorially align reversed invented predicates to canonical BK argument order.

    Returns:
      - canonical_program: Program with reversed `inv_k` heads/calls aligned to BK order
      - canonical_extensions: Extensions with tuples permuted identically
      - reversed_bk_perms: {sym: bk_perm} mapping original head slot -> canonical slot
      - orig_to_canon_vars: per-clause dict mapping original var name -> canonical var name
    """
    reversed_bk_perms: dict[str, list[int]] = {}
    inv_perms: dict[tuple[str, int], list[int]] = {}

    for p in profiles:
        if p.symbol in artifact_syms:
            continue
        if (
            p.is_reversed_relative_to_bk
            and p.bk_arg_permutation is not None
            and len(p.bk_arg_permutation) == p.arity
            and sorted(p.bk_arg_permutation) == list(range(p.arity))
            and p.bk_arg_permutation != list(range(p.arity))
        ):
            bk_perm = list(p.bk_arg_permutation)
            inv_perm = [0] * p.arity
            for orig_i, canon_i in enumerate(bk_perm):
                inv_perm[canon_i] = orig_i
            reversed_bk_perms[p.symbol] = bk_perm
            inv_perms[(p.symbol, p.arity)] = inv_perm

    if not reversed_bk_perms:
        ident = [{v: v for v in dict.fromkeys(c.all_var_occurrences())} for c in program.clauses]
        return program, extensions, {}, ident

    canon_clauses: list[Clause] = []
    orig_to_canon_vars: list[dict[str, str]] = []

    for clause in program.clauses:
        new_head = _permute_term_calls(clause.head, inv_perms)
        new_body = tuple(_permute_term_calls(lit, inv_perms) for lit in clause.body)
        permuted_clause = Clause(head=new_head, body=new_body)  # type: ignore[arg-type]

        if clause.predicate in reversed_bk_perms:
            # Alpha-rename defining clause vars in canonical first-occurrence order (A, B, ...)
            seen_vars = [v for v in dict.fromkeys(permuted_clause.all_var_occurrences()) if v != "_"]
            vmap = {orig_v: _alpha_var_name(i) for i, orig_v in enumerate(seen_vars)}
            vmap_full = dict(vmap)
            if "_" in permuted_clause.all_var_occurrences():
                vmap_full["_"] = "_"
            anon_iter = iter(["_"] * 100)
            ren_head = permuted_clause.head.rename_vars(vmap, anon_iter)
            ren_body = tuple(lit.rename_vars(vmap, anon_iter) for lit in permuted_clause.body)
            canon_clauses.append(Clause(head=ren_head, body=ren_body))  # type: ignore[arg-type]
            orig_to_canon_vars.append(vmap_full)
        else:
            canon_clauses.append(permuted_clause)
            orig_to_canon_vars.append({v: v for v in dict.fromkeys(clause.all_var_occurrences())})

    canon_ext: dict[str, list[list[str]]] = {}
    for key, tuples in extensions.items():
        parts = key.split("/")
        if len(parts) == 2 and parts[1].isdigit():
            pkey = (parts[0], int(parts[1]))
            if pkey in inv_perms:
                inv_p = inv_perms[pkey]
                canon_ext[key] = [
                    [t[i] for i in inv_p] if len(t) == len(inv_p) else list(t) for t in tuples
                ]
                continue
        canon_ext[key] = tuples

    return Program(tuple(canon_clauses)), canon_ext, reversed_bk_perms, orig_to_canon_vars


_NON_ROLE_MODIFIERS = frozenset(
    {
        "is",
        "has",
        "in",
        "of",
        "on",
        "to",
        "by",
        "for",
        "with",
        "from",
        "non",
        "not",
        "no",
        "two",
        "three",
        "direct",
        "indirect",
        "same",
        "shared",
        "common",
        "valid",
        "active",
        "reachable",
        "connected",
        "inverse",
        "reverse",
        "rev",
        "inv",
        "pair",
        "hop",
    }
)
_GENERIC_VAR_ROLES = frozenset({"a", "b", "c", "d", "e", "x", "y", "z", "arg", "var", "val", "v"})


def _reflect_predicate_name(
    canon_name: str,
    canon_head_vars: list[str],
    bk_perm: list[int],
) -> str:
    """Functorially reflect a canonical forward predicate name back to original arg order.

    `bk_perm` maps `orig_head_idx -> canon_slot`, so the role at original position `i`
    is `canon_roles[bk_perm[i]]`.
    """
    arity = len(bk_perm)
    canon_roles = [_to_snake(v) for v in canon_head_vars]
    has_clean_roles = (
        len(canon_roles) == arity
        and all(r and r not in _GENERIC_VAR_ROLES and not r.startswith("arg_") for r in canon_roles)
        and len(set(canon_roles)) == arity
    )

    if has_clean_roles:
        orig_roles = [canon_roles[bk_perm[i]] for i in range(arity)]
        fwd_prefix = "_".join(canon_roles)
        rev_prefix = "_".join(orig_roles)

        # Case 1: Exact role-compound prefix match (e.g. `parent_child` -> `child_parent`,
        # `seller_buyer_item` -> `buyer_seller_item`, `source_target_two_hop` -> `target_source_two_hop`)
        if canon_name == fwd_prefix:
            return rev_prefix
        if canon_name.startswith(fwd_prefix + "_"):
            suffix = canon_name[len(fwd_prefix) + 1 :]
            return f"{rev_prefix}_{suffix}"

    # Case 2: Clean binary role-noun compound `r1_r2` -> `r2_r1` (only when tokens reflect
    # actual role nouns overlapping head variable roles, not structural nouns like `edge_chain`)
    toks = [t for t in canon_name.split("_") if t]
    canon_role_subtoks = {t for r in canon_roles for t in r.split("_") if t}
    if (
        arity == 2
        and bk_perm == [1, 0]
        and len(toks) == 2
        and toks[0] not in _NON_ROLE_MODIFIERS
        and toks[1] not in _NON_ROLE_MODIFIERS
        and toks[0] != toks[1]
        and (not has_clean_roles or bool(set(toks) & canon_role_subtoks))
    ):
        return f"{toks[1]}_{toks[0]}"

    # Case 3: Compose permuted head variable roles with remaining semantic core
    if has_clean_roles:
        orig_roles = [canon_roles[bk_perm[i]] for i in range(arity)]
        rev_prefix = "_".join(orig_roles)
        role_tok_set = {t for r in orig_roles for t in r.split("_")}
        core_toks = [t for t in toks if t not in role_tok_set and t not in {"is", "has", "of"}]
        if not core_toks:
            return rev_prefix
        return f"{rev_prefix}_{'_'.join(core_toks)}"

    return f"inv_{canon_name}"


def _format_meta_guardrail_block(
    profiles: list[PredicateMetaProfile],
    sym_pred_map: dict[str, str],
) -> str:
    lines: list[str] = []
    for p in profiles:
        lines.append(f"- {p.symbol}/{p.arity}:")
        lines.append(f"    inferred_arg_types: {p.inferred_arg_types}")
        lines.append(f"    meta_constructor: {p.meta_constructor} ({p.owl_correspondence})")
        lines.append(f"    subsumed_by_bk: {p.subsumed_by_bk}")
        lines.append(f"    nameability_verdict: {p.nameability_verdict}")
        if p.is_reversed_relative_to_bk:
            lines.append(
                f"    DIRECTION_NOTE: Head arguments of {p.symbol}/{p.arity} are reversed "
                f"(permutation {p.bk_arg_permutation}) relative to background predicates; "
                f"ensure the relational name matches exact (Arg1, Arg2, ...) order."
            )
        active_alg = [k for k, v in p.algebraic_properties.items() if v is True]
        if active_alg:
            lines.append(f"    algebraic_properties: {active_alg}")
        if p.artifact_reasons:
            lines.append(f"    ARTIFACT_FLAGGED: {p.artifact_reasons}")
        lines.append(f"    symbolic_structure_hint: {sym_pred_map.get(p.symbol, p.symbol)}")
    return "\n".join(lines)


def build_naming_prompts(
    program: Program,
    bias_text: str,
    extensions: dict[str, list[list[str]]],
    config: LLMNamingConfig,
    profiles: list[PredicateMetaProfile],
    sym_pred_map: dict[str, str],
    sym_var_maps: list[dict[str, str]],
) -> tuple[str, str]:
    """Build (system_prompt, user_prompt) for the specified Phase 3 experimental condition."""
    inv_syms = [
        p.symbol
        for p in profiles
        if not (config.use_symbolic_guardrails and p.nameability_verdict == "artifact")
    ]
    all_clauses = list(program.clauses)

    # Filter program view if ablation removes call sites
    if config.include_call_sites:
        shown_clauses = [(idx, c) for idx, c in enumerate(all_clauses)]
    else:
        shown_clauses = [
            (idx, c) for idx, c in enumerate(all_clauses) if c.predicate.startswith("inv")
        ]

    clauses_block = "\n".join(f"[{idx}] {c.format()}" for idx, c in shown_clauses)

    # System prompt (uses strictly out-of-domain examples to avoid benchmark contamination)
    if config.mode == "predicate_only":
        system_prompt = (
            "You are a software engineer specialized in Prolog and Inductive Logic Programming. "
            "Assign a concise, semantically meaningful lowercase snake_case name to each unnamed "
            "`inv*` predicate in the given Prolog rules. Do NOT rename variables or alter rule bodies. "
            "Return ONLY a valid JSON object matching the requested schema."
        )
    elif config.naming_style == "lexical":
        system_prompt = (
            "You are an expert Prolog engineer. Jointly assign concise, meaningful lowercase "
            "snake_case names to unnamed `inv*` predicates (preferring standard concise verb/noun "
            "names like `wrote`, `employs`, `published`) AND meaningful CamelCase Prolog variable "
            "names (using `_` ONLY for singleton variables appearing once in a clause). "
            "Never collide two distinct variables in the same clause. Return ONLY valid JSON."
        )
    else:
        system_prompt = (
            "You are an expert relational Prolog engineer and formal ontologist (following Markus "
            "Triska's relational Prolog style and Basic Formal Ontology principles). "
            "Jointly name unnamed `inv*` predicates and clause variables. "
            "For multi-argument relations, ALWAYS use ordered relational role-compound snake_case "
            "names that lead with the exact argument roles in order (e.g., `author_book` when Arg1 is "
            "Author and Arg2 is Book; `book_author` when Arg1 is Book and Arg2 is Author; "
            "`publisher_author_book` for 3-argument relations). "
            "For variables, use clear semantic CamelCase role names (e.g., `Author`, `Book`, "
            "`Elem`/`Elems`, and `_` ONLY for true singletons appearing once in a clause). "
            "Return ONLY valid JSON."
        )

    # User prompt sections
    sections: list[str] = [f"### Prolog Clauses ###\n{clauses_block}"]

    if config.include_types:
        sections.append(f"### Background Type Declarations (bias.pl) ###\n{_format_types_block(bias_text)}")

    if config.include_extensions:
        sections.append(
            f"### Sampled Ground Positive Tuples (Extension) ###\n{_format_extensions_block(extensions)}"
        )

    if config.use_symbolic_guardrails:
        sections.append(
            "### Symbolic Meta-Level & Ontological Analysis (Verified Guardrails) ###\n"
            + _format_meta_guardrail_block(profiles, sym_pred_map)
        )
        # Report exact singleton variables per clause without anchoring non-singleton names
        singleton_lines: list[str] = []
        for idx, c in shown_clauses:
            counts = collections.Counter(c.all_var_occurrences())
            singles = [v for v, cnt in counts.items() if cnt == 1 and v != "_"]
            if singles:
                singleton_lines.append(f"[{idx}] singletons (prefer `_`): {singles}")
        if singleton_lines:
            sections.append(
                "### Detected Singleton Variables ###\n" + "\n".join(singleton_lines)
            )

    # Output schema instructions
    if not config.rename_variables:
        schema_desc = {
            "predicates": {sym: "<lowercase_snake_case_name>" for sym in inv_syms},
        }
        sections.append(
            f"### Task ###\nRename ONLY these unnamed predicates: {inv_syms}. "
            f"Do NOT rename variables.\nReturn JSON with exact schema:\n{json.dumps(schema_desc, indent=2)}"
        )
    elif config.use_feitelson_scaffold:
        clause_var_schema = {
            str(idx): {v: "<CamelCaseOrUnderscore>" for v in dict.fromkeys(c.all_var_occurrences())}
            for idx, c in shown_clauses
        }
        schema_desc = {
            "feitelson_3step": {
                sym: {
                    "step1_concepts_and_ordered_roles": "<exact concept + ordered (Arg1_role, Arg2_role, ...)>",
                    "step2_lexical_words": "<concise basic-level English words for each role/concept>",
                    "step3_final_relational_name": "<lowercase_snake_case_matching_exact_arg_order>",
                }
                for sym in inv_syms
            },
            "predicates": {sym: "<same as step3_final_relational_name>" for sym in inv_syms},
            "clause_vars": clause_var_schema,
        }
        sections.append(
            f"### Task (Feitelson 3-Step Cognitive Naming + Symbolic Guardrails) ###\n"
            f"1. Follow the 3-step scaffold for each coherent invented predicate in {inv_syms}.\n"
            f"2. Name predicates with concise basic-level English terms that match the exact "
            f"logical scope (no over-specification) and lead with ordered argument roles for "
            f"multi-argument relations (e.g., `author_book` for (Author, Book), `warm_color` for a "
            f"disjunction of warm hues).\n"
            f"3. Choose idiomatic, role-accurate CamelCase variable names for every clause "
            f"(using `_` for detected singletons and keeping distinct variables distinct).\n"
            f"Return ONLY valid JSON with exact schema:\n{json.dumps(schema_desc, indent=2)}"
        )
    else:
        clause_var_schema = {
            str(idx): {v: "<CamelCaseOrUnderscore>" for v in dict.fromkeys(c.all_var_occurrences())}
            for idx, c in shown_clauses
        }
        schema_desc = {
            "predicates": {sym: "<lowercase_snake_case_name>" for sym in inv_syms},
            "clause_vars": clause_var_schema,
        }
        sections.append(
            f"### Task ###\nName the invented predicates {inv_syms} AND every variable in each clause "
            f"(keyed by clause index).\nReturn ONLY valid JSON with exact schema:\n{json.dumps(schema_desc, indent=2)}"
        )

    return system_prompt, "\n\n".join(sections)


# ---------------------------------------------------------------------------
# Factory returning a Phase 2-compatible NamerFn
# ---------------------------------------------------------------------------


def make_llm_namer(
    client: BaseLLMClient,
    config: LLMNamingConfig | str,
) -> NamerFn:
    """Create a NamerFn running an LLM (or neuro-symbolic guarded LLM) naming pipeline."""
    cfg = PRESET_CONFIGS[config] if isinstance(config, str) else config

    def _run(
        program_abc: str,
        bias_pl: str,
        extensions: dict[str, list[list[str]]],
    ) -> NamerPrediction:
        program = parse_program(program_abc)
        bias = parse_bias(bias_pl)
        profiles, per_clause_vars = analyze_invented_predicates(program_abc, bias_pl, extensions)
        declared_types = {t.strip().lower() for ts in bias.types.values() for t in ts if t.strip()}

        # Always compute symbolic baseline as safe fallback (and guardrail scaffold when enabled)
        sym_res = name_program_symbolically(program_abc, bias_pl, extensions, style="relational")

        # Identify which invented predicates should be named by LLM vs kept as flagged artifacts
        artifact_syms = {
            p.symbol
            for p in profiles
            if cfg.use_symbolic_guardrails and p.nameability_verdict == "artifact"
        }
        llm_target_syms = [p.symbol for p in profiles if p.symbol not in artifact_syms]

        # Reserved symbols that renamed predicates must never shadow
        reserved: set[str] = (
            {c.predicate for c in program.clauses if not c.predicate.startswith("inv")}
            | {p for c in program.clauses for (p, _) in c.referenced_predicates() if not p.startswith("inv")}
            | {p for (p, _) in bias.body_preds}
            | set(bias.types.keys())
        )

        # If every invented predicate is a flagged artifact under guardrails, abstain cleanly without LLM call!
        if cfg.use_symbolic_guardrails and not llm_target_syms:
            return NamerPrediction(
                pred_map=sym_res.pred_map,
                clause_var_maps=sym_res.clause_var_maps,
                program_renamed=sym_res.program_renamed,
                meta={
                    "mode": cfg.mode,
                    "abstained_all_artifacts": True,
                    "artifact_syms": sorted(artifact_syms),
                },
            )

        # Structural Functorial owl:inverseOf Guardrail: canonicalize reversed invented
        # predicates into forward BK argument order before calling LLM, then reflect back.
        if cfg.use_symbolic_guardrails:
            (
                prompt_program,
                prompt_ext,
                reversed_bk_perms,
                orig_to_canon_vars,
            ) = _canonicalize_reversed_program(program, profiles, extensions, artifact_syms)
            if reversed_bk_perms:
                prompt_prog_text = prompt_program.format()
                prompt_profiles, _ = analyze_invented_predicates(
                    prompt_prog_text, bias_pl, prompt_ext
                )
                prompt_sym_res = name_program_symbolically(
                    prompt_prog_text, bias_pl, prompt_ext, style="relational"
                )
            else:
                prompt_profiles = profiles
                prompt_sym_res = sym_res
        else:
            prompt_program = program
            prompt_ext = extensions
            reversed_bk_perms = {}
            orig_to_canon_vars = [
                {v: v for v in dict.fromkeys(c.all_var_occurrences())} for c in program.clauses
            ]
            prompt_profiles = profiles
            prompt_sym_res = sym_res

        sys_prompt, user_prompt = build_naming_prompts(
            program=prompt_program,
            bias_text=bias_pl,
            extensions=prompt_ext,
            config=cfg,
            profiles=prompt_profiles,
            sym_pred_map=prompt_sym_res.pred_map,
            sym_var_maps=prompt_sym_res.clause_var_maps,
        )
        resp = client.generate(
            system_prompt=sys_prompt,
            user_prompt=user_prompt,
            json_mode=True,
            extra_tag=f"{cfg.mode}_v2",
        )
        parsed = resp.parsed_json or {}

        # Extract clause variable maps FIRST (mapped back from canonical var names to original AST)
        raw_cvars = parsed.get("clause_vars") if isinstance(parsed.get("clause_vars"), dict) else {}
        final_var_maps: list[dict[str, str]] = []
        canon_var_maps: list[dict[str, str]] = []
        bfo_var_type_fixes: list[dict[str, Any]] = []
        for idx, clause in enumerate(program.clauses):
            if not cfg.rename_variables:
                # Preserve exact anonymized variables A, B, C...
                identity = {v: v for v in dict.fromkeys(clause.all_var_occurrences())}
                final_var_maps.append(identity)
                canon_var_maps.append(identity)
            else:
                prop_canon = raw_cvars.get(str(idx))
                if not isinstance(prop_canon, dict):
                    prop_canon = {}
                o2c = orig_to_canon_vars[idx]
                prop_orig: dict[str, Any] = {}
                clause_vinfo = per_clause_vars[idx] if idx < len(per_clause_vars) else {}
                for orig_v in dict.fromkeys(clause.all_var_occurrences()):
                    cv = o2c.get(orig_v, orig_v)
                    if cv not in prop_canon:
                        continue
                    cand = prop_canon[cv]
                    # BFO variable-type disjointness guardrail: reject LLM variable names
                    # that invoke a different declared `bias.pl` type (e.g. `Customer` for `order`).
                    if (
                        cfg.use_symbolic_guardrails
                        and isinstance(cand, str)
                        and cand.strip()
                        and cand.strip() != "_"
                        and orig_v in clause_vinfo
                        and len(clause_vinfo[orig_v].inferred_types) == 1
                        and _violates_bfo_var_type(
                            cand, clause_vinfo[orig_v].inferred_types[0], declared_types
                        )
                    ):
                        bfo_var_type_fixes.append(
                            {
                                "clause_idx": idx,
                                "var": orig_v,
                                "inferred_type": clause_vinfo[orig_v].inferred_types[0],
                                "rejected_name": cand,
                                "fallback_name": sym_res.clause_var_maps[idx].get(orig_v, orig_v),
                            }
                        )
                        continue
                    prop_orig[orig_v] = cand
                # For neuro_symbolic_guarded, fall back to symbolic var scaffold; for pure LLM, keep A,B,C on missing vars
                fb_map = (
                    sym_res.clause_var_maps[idx]
                    if cfg.use_symbolic_guardrails
                    else {v: v for v in dict.fromkeys(clause.all_var_occurrences())}
                )
                sanitized_orig = sanitize_clause_var_map(clause, prop_orig, fb_map)
                final_var_maps.append(sanitized_orig)
                canon_var_maps.append(
                    {o2c.get(orig_v, orig_v): new_v for orig_v, new_v in sanitized_orig.items()}
                )

        # Collect canonical head variable names for functorial predicate reflection
        canon_head_vars_by_sym: dict[str, list[str]] = {}
        for idx, c_clause in enumerate(prompt_program.clauses):
            if (
                c_clause.predicate in reversed_bk_perms
                and c_clause.predicate not in canon_head_vars_by_sym
                and isinstance(c_clause.head, Compound)
            ):
                cvmap = canon_var_maps[idx]
                hvars = [
                    cvmap.get(a.name, a.name) if isinstance(a, Var) else ""
                    for a in c_clause.head.args
                ]
                canon_head_vars_by_sym[c_clause.predicate] = hvars

        # Extract predicate names (with functorial reflection for reversed predicates)
        raw_preds = parsed.get("predicates") if isinstance(parsed.get("predicates"), dict) else {}
        feitelson = (
            parsed.get("feitelson_3step")
            if isinstance(parsed.get("feitelson_3step"), dict)
            else {}
        )

        final_pred_map: dict[str, str] = {}
        for p in profiles:
            sym = p.symbol
            if sym in artifact_syms:
                # Hard BFO guardrail: preserve explicit artifact warning label!
                final_pred_map[sym] = sym_res.pred_map[sym]
                reserved.add(final_pred_map[sym])
                continue

            raw_cand = raw_preds.get(sym)
            if (not raw_cand) and sym in feitelson and isinstance(feitelson[sym], dict):
                raw_cand = feitelson[sym].get("step3_final_relational_name")

            fallback_name = sym_res.pred_map[sym] if cfg.use_symbolic_guardrails else sym
            if sym in reversed_bk_perms and raw_cand:
                # Format canonical name first (without reserving), reflect functorially, then reserve
                canon_clean = sanitize_pred_name(str(raw_cand), sym, set())
                reflected = _reflect_predicate_name(
                    canon_clean,
                    canon_head_vars_by_sym.get(sym, []),
                    reversed_bk_perms[sym],
                )
                clean_name = sanitize_pred_name(reflected, fallback_name, reserved)
            else:
                clean_name = sanitize_pred_name(str(raw_cand or ""), fallback_name, reserved)
            reserved.add(clean_name)
            final_pred_map[sym] = clean_name

        renamed_program = apply_naming_to_program(program, final_pred_map, final_var_maps)
        return NamerPrediction(
            pred_map=final_pred_map,
            clause_var_maps=final_var_maps,
            program_renamed=renamed_program,
            meta={
                "mode": cfg.mode,
                "provider": resp.provider,
                "model": resp.model,
                "from_cache": resp.from_cache,
                "input_tokens": resp.input_tokens,
                "output_tokens": resp.output_tokens,
                "thinking_tokens": resp.thinking_tokens,
                "error": resp.error,
                "artifact_syms": sorted(artifact_syms),
                "reflected_syms": sorted(reversed_bk_perms.keys()),
                "bfo_var_type_fixes": bfo_var_type_fixes,
                "feitelson_3step": feitelson if feitelson else None,
            },
        )

    return _run
