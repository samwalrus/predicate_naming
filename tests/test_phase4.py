"""Automated verification tests for Phase 4 human study bundle and statistical analyzer."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

from analyze_phase4_study import (
    analyze_responses,
    exact_mcnemar_pvalue,
    load_response_source,
)

from predicate_naming.prolog import verify_program_examples

STUDY_DIR = REPO_ROOT / "study"
STUDY_JSON = STUDY_DIR / "study_data.json"


def test_phase4_study_assets_and_latin_square_balance():
    for fname in [
        "index.html",
        "style.css",
        "app.js",
        "config.js",
        "google_apps_script.gs",
        "study_data.json",
        "study_data.js",
        "README.md",
    ]:
        assert (STUDY_DIR / fname).exists(), f"Missing Phase 4 study file: {fname}"

    data = json.loads(STUDY_JSON.read_text(encoding="utf-8"))
    conds = data["conditions"]
    ls = data["latin_square"]
    assert len(conds) == 4 and len(ls) == 4
    # Every row and every column of the Latin square must contain all 4 conditions exactly once
    for row in ls:
        assert sorted(row) == sorted(conds)
    for col_idx in range(4):
        assert sorted(row[col_idx] for row in ls) == sorted(conds)

    assert len(data["query_prediction"]) == 4
    assert len(data["bug_spotting"]) == 4
    assert len(data["artifact_triage"]) == 3
    assert len(data["style_preference"]) == 2


def test_phase4_query_prediction_items_verified_in_swipl():
    data = json.loads(STUDY_JSON.read_text(encoding="utf-8"))
    for item in data["query_prediction"]:
        pos = [o["query"] for o in item["options"] if o["is_correct"]]
        neg = [o["query"] for o in item["options"] if not o["is_correct"]]
        assert len(pos) == 1 and len(neg) == 3
        for cond in data["conditions"]:
            prog = item["variants"][cond]["program"]
            res = verify_program_examples(item["facts"], prog, pos, neg)
            assert res["tp"] == 1 and res["fp"] == 0 and res["fn"] == 0, (
                f"Failed SWI-Prolog check on {item['id']} ({cond}): {res}"
            )
            if cond == "neuro_symbolic_le":
                assert len(item["variants"][cond]["glosses"]) >= 1


def test_phase4_artifact_triage_counterbalancing_and_warnings():
    data = json.loads(STUDY_JSON.read_text(encoding="utf-8"))
    arts = {it["id"]: it for it in data["artifact_triage"]}
    # Real artifacts are counterbalanced 2 guarded / 2 unguarded across the 4 Latin groups
    for aid in ["art_zendo_clash", "art_kinship_overfit"]:
        gmap = arts[aid]["group_variant_map"]
        assert gmap.count("guarded") == 2 and gmap.count("unguarded") == 2
        assert arts[aid]["gold_verdict"] == "reject"
        glosses = arts[aid]["variants"]["guarded"]["glosses"]
        assert glosses and glosses[0]["artifact_warning"] is not None
    # Opposite counterbalancing so every participant sees 1 guarded + 1 unguarded artifact
    for g in range(4):
        assert arts["art_zendo_clash"]["group_variant_map"][g] != arts["art_kinship_overfit"]["group_variant_map"][g]


def test_phase4_response_analyzer_and_mcnemar_exact():
    # Exact binomial two-sided McNemar: 10 wins vs 0 losses -> p = 2 / 1024 = 0.001953
    assert abs(exact_mcnemar_pvalue(10, 0) - (2.0 / 1024.0)) < 1e-6
    assert exact_mcnemar_pvalue(0, 0) == 1.0

    # Build a synthetic 16-participant Latin-square cohort (8 novices, 8 experts)
    participants = []
    for i in range(16):
        is_exp = i >= 8
        participants.append(
            {
                "participant_id": f"P-TEST-{i:02d}",
                "latin_group": (i % 4) + 1,
                "background": {
                    "experience_level": "expert" if is_exp else "novice_student",
                    "years_prolog": "3_to_10" if is_exp else "lt_1",
                    "recruitment_source": "swi_discourse" if is_exp else "university_class",
                },
                "query_prediction": [
                    {"item_id": "qp1", "condition": "raw_ilp", "is_correct": i < 6, "reaction_time_ms": 42000, "confidence": 2, "gloss_available": False, "gloss_open_count": 0},
                    {"item_id": "qp2", "condition": "predicate_only", "is_correct": i < 8, "reaction_time_ms": 38000, "confidence": 3, "gloss_available": False, "gloss_open_count": 0},
                    {"item_id": "qp3", "condition": "neuro_symbolic", "is_correct": i < 14, "reaction_time_ms": 22000, "confidence": 4, "gloss_available": False, "gloss_open_count": 0},
                    {"item_id": "qp4", "condition": "neuro_symbolic_le", "is_correct": True, "reaction_time_ms": 19000, "confidence": 5, "gloss_available": True, "gloss_open_count": 1},
                ],
                "bug_spotting": [
                    {"item_id": "b1", "condition": "raw_ilp", "is_correct": False, "reaction_time_ms": 50000, "confidence": 2, "gloss_available": False, "gloss_open_count": 0},
                    {"item_id": "b2", "condition": "predicate_only", "is_correct": i % 4 == 0, "reaction_time_ms": 46000, "confidence": 3, "gloss_available": False, "gloss_open_count": 0},
                    {"item_id": "b3", "condition": "neuro_symbolic", "is_correct": True, "reaction_time_ms": 21000, "confidence": 5, "gloss_available": False, "gloss_open_count": 0},
                    {"item_id": "b4", "condition": "neuro_symbolic_le", "is_correct": True, "reaction_time_ms": 20000, "confidence": 5, "gloss_available": True, "gloss_open_count": 1},
                ],
                "artifact_triage": [
                    {"item_id": "art_zendo_clash", "arm": "unguarded" if i % 2 == 0 else "guarded", "verdict": "approve" if i % 2 == 0 else "reject", "gold_verdict": "reject", "is_correct": i % 2 == 1, "reaction_time_ms": 25000},
                    {"item_id": "art_zendo_coherent", "arm": "guarded", "verdict": "approve", "gold_verdict": "approve", "is_correct": True, "reaction_time_ms": 15000},
                ],
                "style_preference": [
                    {"item_id": "pref_kinship", "most_readable_system": "neuro_symbolic_le", "most_safe_system": "neuro_symbolic_le", "reaction_time_ms": 18000}
                ],
            }
        )

    rep = analyze_responses(participants)
    assert rep["n_participants"] == 16
    assert rep["latin_group_counts"] == {"1": 4, "2": 4, "3": 4, "4": 4}
    assert rep["overall"]["bug_spotting"]["by_condition"]["neuro_symbolic"]["accuracy"] == 1.0
    assert rep["overall"]["bug_spotting"]["paired_tests"]["neuro_symbolic_vs_raw_ilp"]["mcnemar_p"] < 0.001
    assert rep["overall"]["artifact_triage"]["true_artifact__guarded"]["reject_rate"] == 1.0
    assert rep["overall"]["artifact_triage"]["true_artifact__unguarded"]["approve_rate"] == 1.0
    assert rep["overall"]["style_preference"]["most_safe_share"]["neuro_symbolic_le"] == 1.0
    assert rep["by_expertise"]["novice_or_intermediate"]["n"] == 8
    assert rep["by_expertise"]["expert_or_researcher"]["n"] == 8


def test_phase4_google_sheets_csv_importer_and_deduplication(tmp_path: Path):
    import csv

    p1 = {
        "participant_id": "P-20261231-AA11",
        "latin_group": 1,
        "background": {"experience_level": "expert", "recruitment_source": "swi_discourse"},
        "query_prediction": [
            {"item_id": "qp_access", "condition": "raw_ilp", "is_correct": True, "reaction_time_ms": 12000}
        ],
        "bug_spotting": [],
        "artifact_triage": [],
        "style_preference": [],
    }
    p2 = {
        "participant_id": "P-20261231-BB22",
        "latin_group": 2,
        "background": {"experience_level": "novice_student", "recruitment_source": "university_class"},
        "query_prediction": [
            {"item_id": "qp_access", "condition": "neuro_symbolic", "is_correct": True, "reaction_time_ms": 9000}
        ],
        "bug_spotting": [],
        "artifact_triage": [],
        "style_preference": [],
    }
    csv_path = tmp_path / "sheets_export.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["submitted_at_utc", "participant_id", "latin_group", "payload_json"])
        w.writerow(["2026-12-31T12:00:00Z", p1["participant_id"], 1, json.dumps(p1)])
        # Duplicate row for p1 should be deduplicated automatically
        w.writerow(["2026-12-31T12:00:05Z", p1["participant_id"], 1, json.dumps(p1)])
        w.writerow(["2026-12-31T12:01:00Z", p2["participant_id"], 2, json.dumps(p2)])

    loaded = load_response_source(csv_path)
    assert len(loaded) == 2
    assert {r["participant_id"] for r in loaded} == {"P-20261231-AA11", "P-20261231-BB22"}
    rep = analyze_responses(loaded)
    assert rep["n_participants"] == 2
    assert rep["by_expertise"]["expert_or_researcher"]["n"] == 1
    assert rep["by_expertise"]["novice_or_intermediate"]["n"] == 1
