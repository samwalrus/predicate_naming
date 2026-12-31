"""Automatic predicate and variable naming for ILP predicate invention."""

from predicate_naming.api import NamingResult, rename_prolog_program
from predicate_naming.logical_english import (
    ConceptEntry,
    compile_logical_english_entries,
    compile_single_rule_to_logical_english,
)

__version__ = "0.1.0"

__all__ = [
    "ConceptEntry",
    "NamingResult",
    "__version__",
    "compile_logical_english_entries",
    "compile_single_rule_to_logical_english",
    "rename_prolog_program",
]
