"""Unit tests for the deterministic Logical English gloss compiler."""

from __future__ import annotations

from pathlib import Path

from predicate_naming.eval_harness import make_symbolic_namer
from predicate_naming.logical_english import (
    compile_logical_english_entries,
    compile_single_rule_to_logical_english,
)
from predicate_naming.schema import load_benchmark_items

REPO_ROOT = Path(__file__).resolve().parents[1]
POPPER_DATASET = REPO_ROOT / "benchmarks" / "popper_pi" / "dataset.json"


def test_le_compiler_zero_ontology_and_micro_ontology_on_reversed_kinship():
    items = load_benchmark_items(POPPER_DATASET)
    kin = next(it for it in items if it.id == "popper_pi/builtin_kinship_pi")
    sym = make_symbolic_namer("relational")(kin.program_abc, kin.bias_pl, {})

    entries_zero = compile_logical_english_entries(kin.program_abc, kin.bias_pl, sym)
    assert len(entries_zero) == 1
    e0 = entries_zero[0]
    assert e0.used_ontology_templates is False
    assert e0.direction_note is not None
    assert "owl:inverseOf" in e0.direction_note
    assert "relates via 'father' to" in e0.logical_english
    assert "relates via 'mother' to" in e0.logical_english

    templates = {
        ("father", 2): "{0} is the father of {1}",
        ("mother", 2): "{0} is the mother of {1}",
    }
    entries_onto = compile_logical_english_entries(
        kin.program_abc, kin.bias_pl, sym, ontology_templates=templates
    )
    e1 = entries_onto[0]
    assert e1.used_ontology_templates is True
    assert "is the father of" in e1.logical_english
    assert "is the mother of" in e1.logical_english


def test_le_compiler_exposes_bfo_artifact_warning_and_head_mismatch_on_zendo():
    items = load_benchmark_items(POPPER_DATASET)
    zendo = next(it for it in items if it.id == "popper_pi/builtin_zendo1_pi_split")
    sym = make_symbolic_namer("relational")(zendo.program_abc, zendo.bias_pl, {})

    entries = compile_logical_english_entries(zendo.program_abc, zendo.bias_pl, sym)
    assert len(entries) == 1
    e = entries[0]
    assert e.nameability_verdict == "artifact"
    assert e.artifact_warning is not None
    assert "ONTOLOGICAL ARTIFACT WARNING" in e.logical_english
    assert "[for head (State)]" in e.logical_english


def test_le_compiler_handles_gocam_subgroup_with_curies():
    rule = (
        "immune_complex_substrate_gene(Gene) :- "
        "in_go_bp(Gene, 'GO:0006955'), "
        "enables_activity(Gene, Activity), "
        "has_protein_input(Activity, Substrate)."
    )
    bias = """
    type(immune_complex_substrate_gene, (gene,)).
    type(in_go_bp, (gene, go_term)).
    type(enables_activity, (gene, molecular_activity)).
    type(has_protein_input, (molecular_activity, protein)).
    """
    templates = {
        ("in_go_bp", 2): "{0} participates in biological process {1}",
        ("enables_activity", 2): "{0} enables molecular activity {1} (RO:0002327)",
        ("has_protein_input", 2): "{0} acts on curated protein substrate {1} (RO:0002233)",
    }
    labels = {"GO:0006955": "immune response"}

    le = compile_single_rule_to_logical_english(
        rule, bias, ontology_templates=templates, curie_labels=labels
    )
    assert "A gene Gene satisfies `immune_complex_substrate_gene` if" in le
    assert "there exist a molecular activity Activity and a protein Substrate" in le
    assert "'immune response' (GO:0006955)" in le
    assert "RO:0002233" in le
