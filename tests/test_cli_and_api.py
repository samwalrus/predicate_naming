"""Unit and CLI tests for the drop-in `predicate-name` tool and public Python API."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from predicate_naming import rename_prolog_program
from predicate_naming.llm_clients import MockLLMClient
from predicate_naming.prolog import verify_program_examples

REPO_ROOT = Path(__file__).resolve().parents[1]
EX_PROG = REPO_ROOT / "examples" / "popper_access_control.pl"
EX_BIAS = REPO_ROOT / "examples" / "popper_access_control_bias.pl"
EX_TMPL = REPO_ROOT / "examples" / "micro_ontology_templates.json"


def test_public_api_symbolic_prolog_comments_are_swipl_consultable():
    prog = EX_PROG.read_text(encoding="utf-8")
    bias = EX_BIAS.read_text(encoding="utf-8")
    res = rename_prolog_program(
        program_code=prog,
        bias_code=bias,
        mode="symbolic",
        ontology_templates={
            ("direct_role", 2): "{0} directly holds role {1}",
            ("temp_role", 2): "{0} temporarily holds role {1}",
        },
    )
    assert res.pred_map["inv1"] == "role_user"
    assert len(res.concept_entries) == 1
    assert "directly holds role" in res.concept_entries[0].logical_english

    # Verify the commented Prolog output executes identically in isolated SWI-Prolog!
    prolog_out = res.to_prolog_with_comments(include_gloss=True, include_yall=True)
    assert "% --- role_user(Role, User)" in prolog_out
    assert "library(yall)" in prolog_out
    bk = "direct_role(alice, admin). write_perm(admin, prod_db)."
    chk = verify_program_examples(
        bk, prolog_out, ["can_access(alice, prod_db)"], ["can_access(prod_db, alice)"]
    )
    assert chk["tp"] == 1 and chk["fp"] == 0


def test_public_api_neuro_symbolic_with_mock_client():
    prog = "inv1(A, B) :- mother(B, A).\ngrandparent(A, B) :- inv1(B, C), inv1(C, A)."
    bias = (
        "head_pred(grandparent,2). body_pred(mother,2). "
        "type(grandparent,(person,person)). type(mother,(person,person))."
    )
    mock = MockLLMClient(
        lambda _s, _u: {
            "predicates": {"inv1": "parent_child"},
            "clause_vars": {
                "0": {"A": "Parent", "B": "Child"},
                "1": {"A": "Grandparent", "B": "Grandchild", "C": "Parent"},
            },
        }
    )
    res = rename_prolog_program(
        program_code=prog,
        bias_code=bias,
        mode="neuro-symbolic",
        llm_client=mock,
    )
    assert res.pred_map["inv1"] == "child_parent"
    assert "child_parent(Child, Parent)" in res.to_markdown()


def test_cli_formats_and_stdin(tmp_path: Path):
    env = {"PYTHONPATH": str(REPO_ROOT / "src")}

    # 1. Markdown output with micro-ontology templates
    md_proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "predicate_naming",
            str(EX_PROG),
            "--bias",
            str(EX_BIAS),
            "--templates",
            str(EX_TMPL),
            "--format",
            "markdown",
            "--yall",
        ],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    assert "role_user(Role, User)" in md_proc.stdout
    assert "directly holds role" in md_proc.stdout

    # 2. JSON output via stdin (`-`) written to file
    out_json = tmp_path / "named.json"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "predicate_naming",
            "-",
            "--bias",
            str(EX_BIAS),
            "--format",
            "json",
            "-o",
            str(out_json),
        ],
        input=EX_PROG.read_text(encoding="utf-8"),
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    payload = json.loads(out_json.read_text(encoding="utf-8"))
    assert payload["pred_map"]["inv1"] == "role_user"
    assert payload["concept_entries"][0]["key"] == "role_user"
