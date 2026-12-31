"""High-level public API for naming ILP-invented predicates, clause variables, and LE glosses."""

from __future__ import annotations

import dataclasses
import json
from typing import Any

from predicate_naming.eval_harness import (
    NamerPrediction,
    make_symbolic_namer,
    raw_ilp_namer,
)
from predicate_naming.llm_clients import (
    BaseLLMClient,
    DiskLLMCache,
    GeminiClient,
    OllamaClient,
)
from predicate_naming.llm_namer import make_llm_namer
from predicate_naming.logical_english import (
    ConceptEntry,
    compile_logical_english_entries,
)
from predicate_naming.meta_analyzer import analyze_invented_predicates
from predicate_naming.prolog import parse_program

MODE_ALIASES: dict[str, str] = {
    "raw": "raw_ilp",
    "raw_ilp": "raw_ilp",
    "symbolic": "symbolic_relational",
    "symbolic_relational": "symbolic_relational",
    "symbolic_compositional": "symbolic_compositional",
    "predicate_only": "predicate_only",
    "predicate-only": "predicate_only",
    "joint_lexical": "joint_lexical",
    "joint-lexical": "joint_lexical",
    "joint_relational": "joint_relational",
    "joint-relational": "joint_relational",
    "neuro_symbolic": "neuro_symbolic_guarded",
    "neuro-symbolic": "neuro_symbolic_guarded",
    "neuro_symbolic_guarded": "neuro_symbolic_guarded",
}


@dataclasses.dataclass
class NamingResult:
    """Complete output of naming a Prolog program with invented predicates."""

    mode: str
    program_original: str
    program_renamed: str
    pred_map: dict[str, str]
    clause_var_maps: list[dict[str, str]]
    profiles: list[dict[str, Any]]
    concept_entries: list[ConceptEntry]
    meta: dict[str, Any] = dataclasses.field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "program_original": self.program_original,
            "program_renamed": self.program_renamed,
            "pred_map": self.pred_map,
            "clause_var_maps": self.clause_var_maps,
            "profiles": self.profiles,
            "concept_entries": [e.to_dict() for e in self.concept_entries],
            "meta": self.meta,
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent) + "\n"

    def to_prolog_with_comments(
        self,
        include_gloss: bool = True,
        include_yall: bool = False,
    ) -> str:
        """Format renamed Prolog with consultable `%` Logical English & BFO doc-comments."""
        if not include_gloss and not include_yall:
            return self.program_renamed.strip() + "\n"

        profile_by_sym = {f"{p['symbol']}/{p['arity']}": p for p in self.profiles}
        entry_by_key = {e.key: e for e in self.concept_entries}
        emitted_keys: set[str] = set()
        lines: list[str] = []

        prog = parse_program(self.program_renamed)
        for clause in prog.clauses:
            key = clause.predicate
            if key in entry_by_key and key not in emitted_keys:
                emitted_keys.add(key)
                entry = entry_by_key[key]
                prof = profile_by_sym.get(entry.original_symbol, {})
                if lines:
                    lines.append("")
                if include_gloss:
                    lines.append(
                        f"% --- {entry.signature} [from {entry.original_symbol} | "
                        f"OWL: {entry.owl_correspondence} | verdict: {entry.nameability_verdict}] ---"
                    )
                    for gl_line in entry.logical_english.splitlines():
                        lines.append(f"% {gl_line}")
                if include_yall and prof.get("canonical_yall_adapter"):
                    lines.append(
                        f"% SWI-Prolog library(yall) forward adapter: {prof['canonical_yall_adapter']}"
                    )
            lines.append(clause.format())

        return "\n".join(lines).strip() + "\n"

    def to_markdown(self, include_yall: bool = True) -> str:
        """Render a human-readable Markdown report with renamed Prolog & LE concept cards."""
        profile_by_sym = {f"{p['symbol']}/{p['arity']}": p for p in self.profiles}
        parts: list[str] = [
            f"## Renamed Prolog (`{self.mode}`)",
            "",
            "```prolog",
            self.program_renamed.strip(),
            "```",
            "",
            "## Invented Predicate Dictionary (Key -> Logical English Gloss)",
            "",
        ]
        if not self.concept_entries:
            parts.append("_No invented `inv*` predicates detected in input program._")
        for entry in self.concept_entries:
            prof = profile_by_sym.get(entry.original_symbol, {})
            parts.append(f"### `{entry.signature}` *(from `{entry.original_symbol}`)*")
            parts.append(
                f"- **OWL / Meta-Level Pattern:** `{entry.owl_correspondence}`  \n"
                f"- **Nameability Verdict:** `{entry.nameability_verdict}`"
            )
            if include_yall and prof.get("canonical_yall_adapter"):
                parts.append(
                    f"- **Canonical `library(yall)` Adapter:** `{prof['canonical_yall_adapter']}`"
                )
            parts.append("")
            for gl_line in entry.logical_english.splitlines():
                parts.append(f"> {gl_line}")
            parts.append("")
        return "\n".join(parts).strip() + "\n"


def rename_prolog_program(
    program_code: str,
    bias_code: str = "",
    mode: str = "symbolic",
    provider: str | None = None,
    model: str | None = None,
    llm_client: BaseLLMClient | None = None,
    extensions: dict[str, list[list[str]]] | None = None,
    ontology_templates: dict[tuple[str, int], str] | None = None,
    curie_labels: dict[str, str] | None = None,
    cite_symbols: bool = False,
    use_cache: bool = True,
) -> NamingResult:
    """Rename invented predicates & clause variables and compile deterministic LE glosses.

    Supports both zero-LLM offline mode (`mode="symbolic"`, default) and LLM /
    neuro-symbolic guarded modes (`mode="neuro_symbolic_guarded"` with `provider="ollama"`
    or `provider="gemini"`, or an injected `llm_client`).
    """
    canonical_mode = MODE_ALIASES.get(mode.strip().lower())
    if not canonical_mode:
        raise ValueError(
            f"Unknown mode {mode!r}. Expected one of: {sorted(set(MODE_ALIASES.values()))}"
        )

    exts = extensions or {}
    profiles_obj, _ = analyze_invented_predicates(program_code, bias_code, exts)

    if canonical_mode == "raw_ilp":
        pred: NamerPrediction = raw_ilp_namer(program_code, bias_code, exts)
    elif canonical_mode == "symbolic_relational":
        pred = make_symbolic_namer("relational")(program_code, bias_code, exts)
    elif canonical_mode == "symbolic_compositional":
        pred = make_symbolic_namer("compositional")(program_code, bias_code, exts)
    else:
        client = llm_client
        if client is None:
            prov = (provider or "ollama").strip().lower()
            cache = DiskLLMCache() if use_cache else None
            if prov == "ollama":
                client = OllamaClient(model=model or "qwen2.5-coder:14b", cache=cache)
            elif prov == "gemini":
                client = GeminiClient(model=model or "gemini-2.5-flash", cache=cache)
            else:
                raise ValueError(f"Unsupported LLM provider: {prov!r} (use 'ollama' or 'gemini')")
        pred = make_llm_namer(client, canonical_mode)(program_code, bias_code, exts)

    entries = compile_logical_english_entries(
        program_abc=program_code,
        bias_pl=bias_code,
        prediction=pred,
        extensions=exts,
        ontology_templates=ontology_templates,
        curie_labels=curie_labels,
        cite_symbols=cite_symbols,
    )

    return NamingResult(
        mode=canonical_mode,
        program_original=program_code.strip(),
        program_renamed=pred.program_renamed,
        pred_map=pred.pred_map,
        clause_var_maps=pred.clause_var_maps,
        profiles=[p.to_dict() for p in profiles_obj],
        concept_entries=entries,
        meta=pred.meta,
    )
