"""Unified benchmark data schema for Benchmark A (anonymized_gold) and Benchmark B (popper_pi)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any, Literal


@dataclasses.dataclass
class InventedPredicateRecord:
    """Metadata, intension, call sites, extension, and optional gold labels for one invented predicate."""

    symbol: str  # e.g., "inv1"
    arity: int
    clauses_raw: list[str]
    clauses_abc: list[str]
    call_sites_abc: list[str]
    sampled_pos_tuples: list[list[str]] = dataclasses.field(default_factory=list)
    sampled_neg_tuples: list[list[str]] = dataclasses.field(default_factory=list)
    gold_name: str | None = None
    gold_relational_name: str | None = None
    gold_lexical_name: str | None = None
    gold_arg_types: list[str] | None = None
    is_asymmetric_binary: bool = False
    clause_var_gold: list[dict[str, str]] | None = None
    audit_category: str | None = None
    audit_notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> InventedPredicateRecord:
        return cls(**data)


@dataclasses.dataclass
class BenchmarkItem:
    """One benchmark problem containing a learned or anonymized Prolog program with invented predicates."""

    id: str
    benchmark: Literal["popper_pi", "anonymized_gold"]
    domain: str
    source: str
    target_pred: str
    program_raw: str
    program_abc: str
    program_gold: str | None
    bias_pl: str
    types: dict[str, list[str]]
    directions: dict[str, list[str]]
    body_preds: list[str]
    bk_path: str | None
    bk_sample_facts: list[str]
    invented_predicates: list[InventedPredicateRecord]
    clause_var_gold_all: list[dict[str, str]] | None = None
    swapped_variants: list[dict[str, Any]] = dataclasses.field(default_factory=list)
    popper_stats: dict[str, Any] | None = None
    description: str = ""
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        d = dataclasses.asdict(self)
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BenchmarkItem:
        d = dict(data)
        d["invented_predicates"] = [
            InventedPredicateRecord.from_dict(x) for x in d.get("invented_predicates", [])
        ]
        return cls(**d)


def save_benchmark_items(items: list[BenchmarkItem], path: Path) -> None:
    """Write benchmark items to a formatted JSON file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "1.0",
        "count": len(items),
        "total_invented_predicates": sum(len(item.invented_predicates) for item in items),
        "domains": sorted({item.domain for item in items}),
        "items": [item.to_dict() for item in items],
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def load_benchmark_items(path: Path) -> list[BenchmarkItem]:
    """Load benchmark items from a JSON file."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [BenchmarkItem.from_dict(x) for x in payload["items"]]
