"""Command-line interface (`predicate-name` / `python -m predicate_naming`).

Drop-in tool for renaming Popper / Metagol / ILP invented predicates (`inv1`, `inv2`)
and clause variables, emitting executable SWI-Prolog with deterministic Logical English
glosses, BFO artifact warnings, and optional `library(yall)` forward adapters.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from predicate_naming.api import MODE_ALIASES, rename_prolog_program


def _load_templates_json(path: Path) -> tuple[dict[tuple[str, int], str], dict[str, str]]:
    """Load optional micro-ontology JSON (`{"templates": {"pred/2": "..."}, "curie_labels": {...}}`)."""
    raw: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    tmpl_src = raw.get("templates", raw) if isinstance(raw, dict) else {}
    templates: dict[tuple[str, int], str] = {}
    for key, val in tmpl_src.items():
        if key == "curie_labels" or not isinstance(val, str):
            continue
        if "/" in key:
            pred, arity_s = key.rsplit("/", 1)
            if arity_s.isdigit():
                templates[(pred.strip(), int(arity_s))] = val
    curies = raw.get("curie_labels", {}) if isinstance(raw.get("curie_labels"), dict) else {}
    return templates, {str(k): str(v) for k, v in curies.items()}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="predicate-name",
        description=(
            "Automatically name ILP-invented predicates & clause variables with BFO ontological "
            "guardrails, Functorial owl:inverseOf reflection, and deterministic Logical English glosses."
        ),
    )
    parser.add_argument(
        "program",
        help="Path to Prolog program file containing inv* clauses, or '-' to read from stdin",
    )
    parser.add_argument(
        "--bias",
        type=Path,
        default=None,
        help="Optional Popper bias.pl file providing type(...) and body_pred(...) declarations",
    )
    parser.add_argument(
        "--mode",
        choices=sorted(MODE_ALIASES.keys()),
        default="symbolic",
        help="Naming mode (default: symbolic [zero-LLM, offline]; use neuro-symbolic for guarded LLM)",
    )
    parser.add_argument(
        "--provider",
        choices=["ollama", "gemini"],
        default="ollama",
        help="LLM provider when using an LLM or neuro-symbolic mode (default: ollama)",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="Model name (defaults: qwen2.5-coder:14b for ollama, gemini-2.5-flash for gemini)",
    )
    parser.add_argument(
        "--templates",
        type=Path,
        default=None,
        help="Optional micro-ontology JSON file mapping 'pred/arity' -> Logical English template",
    )
    parser.add_argument(
        "--format",
        dest="out_format",
        choices=["prolog", "markdown", "json"],
        default="prolog",
        help="Output format (default: prolog with consultable %% Logical English doc-comments)",
    )
    parser.add_argument(
        "--no-gloss",
        action="store_true",
        help="Omit Logical English doc-comments in prolog output",
    )
    parser.add_argument(
        "--yall",
        action="store_true",
        help="Include SWI-Prolog library(yall) forward adapter notes for reversed predicates",
    )
    parser.add_argument(
        "--cite-symbols",
        action="store_true",
        help="Append [pred/arity] citations inside Logical English clauses",
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Disable SHA-256 disk cache for LLM calls",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="Optional output file path (defaults to stdout)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.program == "-":
        program_code = sys.stdin.read()
    else:
        prog_path = Path(args.program)
        if not prog_path.exists():
            parser.error(f"Program file not found: {prog_path}")
        program_code = prog_path.read_text(encoding="utf-8")

    bias_code = ""
    if args.bias is not None:
        if not args.bias.exists():
            parser.error(f"Bias file not found: {args.bias}")
        bias_code = args.bias.read_text(encoding="utf-8")

    templates: dict[tuple[str, int], str] | None = None
    curie_labels: dict[str, str] | None = None
    if args.templates is not None:
        if not args.templates.exists():
            parser.error(f"Templates file not found: {args.templates}")
        templates, curie_labels = _load_templates_json(args.templates)

    res = rename_prolog_program(
        program_code=program_code,
        bias_code=bias_code,
        mode=args.mode,
        provider=args.provider,
        model=args.model,
        ontology_templates=templates,
        curie_labels=curie_labels,
        cite_symbols=args.cite_symbols,
        use_cache=not args.no_cache,
    )

    if args.out_format == "json":
        rendered = res.to_json()
    elif args.out_format == "markdown":
        rendered = res.to_markdown(include_yall=args.yall)
    else:
        rendered = res.to_prolog_with_comments(
            include_gloss=not args.no_gloss,
            include_yall=args.yall,
        )

    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
