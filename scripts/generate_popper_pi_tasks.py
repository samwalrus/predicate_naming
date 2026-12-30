"""Generate reproducible Popper predicate-invention tasks across 7 domains.

Tasks are written to benchmarks/popper_pi/tasks/<task_id>/{bk.pl,exs.pl,bias.pl,meta.json}.
Includes both adapted built-in Popper examples (with enable_pi) and curated multi-domain
ILP tasks designed to elicit diverse predicate invention patterns (disjunction reuse,
recursive PI, ternary relations, unary object properties, conjunctive macro-actions,
multi-predicate invention, and syntactic conjunction-splitting artifacts).
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
POPPER_EXAMPLES = REPO_ROOT / "third_party" / "Popper" / "examples"
TASKS_ROOT = REPO_ROOT / "benchmarks" / "popper_pi" / "tasks"


def write_task(
    task_id: str,
    domain: str,
    source: str,
    description: str,
    bk: str,
    exs: str,
    bias: str,
    expected_pattern: str,
    timeout_sec: float = 45.0,
) -> None:
    d = TASKS_ROOT / task_id
    d.mkdir(parents=True, exist_ok=True)
    (d / "bk.pl").write_text(bk.strip() + "\n", encoding="utf-8")
    (d / "exs.pl").write_text(exs.strip() + "\n", encoding="utf-8")
    (d / "bias.pl").write_text(bias.strip() + "\n", encoding="utf-8")
    meta: dict[str, Any] = {
        "task_id": task_id,
        "domain": domain,
        "source": source,
        "description": description,
        "expected_pattern": expected_pattern,
        "timeout_sec": timeout_sec,
    }
    (d / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


def copy_builtin_with_bias(
    src_name: str,
    task_id: str,
    domain: str,
    description: str,
    bias_transform: Any,
    expected_pattern: str,
    timeout_sec: float = 60.0,
) -> None:
    src = POPPER_EXAMPLES / src_name
    d = TASKS_ROOT / task_id
    d.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src / "bk.pl", d / "bk.pl")
    shutil.copy2(src / "exs.pl", d / "exs.pl")
    orig_bias = (src / "bias.pl").read_text(encoding="utf-8")
    new_bias = bias_transform(orig_bias)
    (d / "bias.pl").write_text(new_bias.strip() + "\n", encoding="utf-8")
    meta = {
        "task_id": task_id,
        "domain": domain,
        "source": f"popper_builtin:{src_name}",
        "description": description,
        "expected_pattern": expected_pattern,
        "timeout_sec": timeout_sec,
    }
    (d / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


def build_all_tasks() -> None:
    TASKS_ROOT.mkdir(parents=True, exist_ok=True)

    # =========================================================================
    # 1. BUILT-IN POPPER EXAMPLES (verbatim & PI-enabled variants)
    # =========================================================================
    copy_builtin_with_bias(
        src_name="kinship-pi",
        task_id="builtin_kinship_pi",
        domain="kinship",
        description="Built-in Popper kinship-pi task (untyped grandparent from mother/father).",
        bias_transform=lambda b: b,
        expected_pattern="disjunctive_binary_untyped",
        timeout_sec=30.0,
    )

    copy_builtin_with_bias(
        src_name="kinship-ancestor",
        task_id="builtin_kinship_ancestor_pi",
        domain="kinship",
        description="Built-in kinship-ancestor with enable_pi and types added (recursive ancestor via invented parent).",
        bias_transform=lambda b: (
            "max_vars(4).\n"
            "max_body(2).\n"
            "max_clauses(4).\n"
            "enable_pi.\n"
            "enable_recursion.\n\n"
            "head_pred(ancestor,2).\n"
            "body_pred(father,2).\n"
            "body_pred(mother,2).\n\n"
            "type(ancestor,(person,person)).\n"
            "type(father,(person,person)).\n"
            "type(mother,(person,person)).\n"
        ),
        expected_pattern="recursive_with_disjunctive_pi",
        timeout_sec=45.0,
    )

    def _trains_pi_bias(orig: str, max_body: int = 3, drop_unique: bool = True) -> str:
        text = orig
        if drop_unique:
            text = re.sub(r"unique_type\([^)]+\)\.", "", text)
        prefix = f"enable_pi.\nmax_vars(5).\nmax_body({max_body}).\nmax_clauses(3).\n\n"
        return prefix + text

    copy_builtin_with_bias(
        src_name="trains1",
        task_id="builtin_trains1_pi_split",
        domain="trains",
        description="Built-in Michalski trains1 with enable_pi and max_body(3) forcing conjunction splitting.",
        bias_transform=lambda b: _trains_pi_bias(b, max_body=3, drop_unique=True),
        expected_pattern="conjunction_split_artifact_or_concept",
        timeout_sec=60.0,
    )

    copy_builtin_with_bias(
        src_name="zendo1",
        task_id="builtin_zendo1_pi_split",
        domain="zendo",
        description="Built-in Zendo1 (5-literal target rule) with enable_pi and max_body(3) forcing helper invention.",
        bias_transform=lambda b: _trains_pi_bias(b, max_body=3, drop_unique=True),
        expected_pattern="conjunction_split_artifact_or_concept",
        timeout_sec=60.0,
    )

    copy_builtin_with_bias(
        src_name="imdb3",
        task_id="builtin_imdb3_pi",
        domain="relational_db",
        description="Built-in IMDB3 relational database task with enable_pi and max_body(3).",
        bias_transform=lambda b: "enable_pi.\nmax_vars(5).\nmax_body(3).\nmax_clauses(3).\n\n" + b,
        expected_pattern="relational_db_pi_or_split",
        timeout_sec=45.0,
    )

    # =========================================================================
    # 2. KINSHIP DOMAIN (typed, varied arities/structures/directions)
    # =========================================================================
    kinship_bk = """
mother(ann, amy).
mother(ann, andy).
mother(amy, amelia).
mother(linda, gavin).
mother(amelia, emma).
mother(claire, ben).
mother(sara, dan).
father(steve, amy).
father(steve, andy).
father(gavin, amelia).
father(andy, bob).
father(bob, carol).
father(tom, ben).
father(ben, zoe).
father(mark, dan).
father(dan, liam).
"""

    write_task(
        task_id="kinship_grandparent_typed",
        domain="kinship",
        source="popper_custom_pi",
        description="Typed grandparent(Person, Person) from mother/2 and father/2.",
        bk=kinship_bk,
        exs="""
pos(grandparent(ann, amelia)).
pos(grandparent(ann, bob)).
pos(grandparent(steve, amelia)).
pos(grandparent(steve, bob)).
pos(grandparent(linda, amelia)).
pos(grandparent(amy, emma)).
pos(grandparent(gavin, emma)).
pos(grandparent(andy, carol)).
pos(grandparent(claire, zoe)).
pos(grandparent(tom, zoe)).
pos(grandparent(sara, liam)).
pos(grandparent(mark, liam)).
neg(grandparent(ann, amy)).
neg(grandparent(amelia, ann)).
neg(grandparent(bob, andy)).
neg(grandparent(ann, emma)).
neg(grandparent(steve, carol)).
neg(grandparent(amy, bob)).
neg(grandparent(claire, ben)).
neg(grandparent(zoe, tom)).
neg(grandparent(linda, emma)).
neg(grandparent(mark, dan)).
""",
        bias="""
max_vars(4).
max_body(3).
max_clauses(3).
enable_pi.

head_pred(grandparent,2).
body_pred(mother,2).
body_pred(father,2).

type(grandparent,(person,person)).
type(mother,(person,person)).
type(father,(person,person)).
""",
        expected_pattern="disjunctive_binary",
        timeout_sec=30.0,
    )

    write_task(
        task_id="kinship_great_grandparent",
        domain="kinship",
        source="popper_custom_pi",
        description="Great-grandparent (3-hop parent chain) from mother/2 and father/2.",
        bk=kinship_bk,
        exs="""
pos(great_grandparent(ann, emma)).
pos(great_grandparent(steve, emma)).
pos(great_grandparent(ann, carol)).
pos(great_grandparent(steve, carol)).
pos(great_grandparent(linda, emma)).
neg(great_grandparent(ann, amelia)).
neg(great_grandparent(ann, bob)).
neg(great_grandparent(ann, amy)).
neg(great_grandparent(emma, ann)).
neg(great_grandparent(carol, steve)).
neg(great_grandparent(amy, emma)).
neg(great_grandparent(claire, zoe)).
neg(great_grandparent(sara, liam)).
neg(great_grandparent(linda, amelia)).
""",
        bias="""
max_vars(4).
max_body(3).
max_clauses(3).
enable_pi.

head_pred(great_grandparent,2).
body_pred(mother,2).
body_pred(father,2).

type(great_grandparent,(person,person)).
type(mother,(person,person)).
type(father,(person,person)).
""",
        expected_pattern="disjunctive_3hop_chain",
        timeout_sec=45.0,
    )

    write_task(
        task_id="kinship_descendant_pi",
        domain="kinship",
        source="popper_custom_pi",
        description="Recursive descendant(Descendant, Ancestor) with reversed direction relative to mother/father.",
        bk=kinship_bk,
        exs="""
pos(descendant(amy, ann)).
pos(descendant(amelia, ann)).
pos(descendant(emma, ann)).
pos(descendant(bob, steve)).
pos(descendant(carol, steve)).
pos(descendant(amelia, linda)).
pos(descendant(emma, linda)).
pos(descendant(zoe, claire)).
pos(descendant(zoe, tom)).
pos(descendant(liam, sara)).
pos(descendant(liam, mark)).
pos(descendant(ben, tom)).
pos(descendant(dan, sara)).
neg(descendant(ann, amy)).
neg(descendant(ann, amelia)).
neg(descendant(ann, emma)).
neg(descendant(steve, bob)).
neg(descendant(linda, emma)).
neg(descendant(amy, bob)).
neg(descendant(claire, zoe)).
neg(descendant(tom, ben)).
neg(descendant(dan, liam)).
neg(descendant(ann, ann)).
neg(descendant(amelia, tom)).
neg(descendant(bob, claire)).
neg(descendant(zoe, ann)).
neg(descendant(liam, steve)).
neg(descendant(emma, mark)).
neg(descendant(carol, sara)).
""",
        bias="""
max_vars(4).
max_body(2).
max_clauses(4).
enable_pi.
enable_recursion.

head_pred(descendant,2).
body_pred(mother,2).
body_pred(father,2).

type(descendant,(person,person)).
type(mother,(person,person)).
type(father,(person,person)).
""",
        expected_pattern="recursive_reversed_direction_pi",
        timeout_sec=45.0,
    )

    write_task(
        task_id="artifact_overfit_kinship_sparse",
        domain="kinship",
        source="popper_custom_pi",
        description="Sparse-negative kinship descendant task where Popper invents a spurious hybrid overfit predicate (RQ4).",
        bk=kinship_bk,
        exs="""
pos(descendant(amy, ann)).
pos(descendant(amelia, ann)).
pos(descendant(emma, ann)).
pos(descendant(bob, steve)).
pos(descendant(carol, steve)).
pos(descendant(amelia, linda)).
pos(descendant(emma, linda)).
pos(descendant(zoe, claire)).
pos(descendant(zoe, tom)).
pos(descendant(liam, sara)).
pos(descendant(liam, mark)).
neg(descendant(ann, amy)).
neg(descendant(ann, amelia)).
neg(descendant(ann, emma)).
neg(descendant(steve, bob)).
neg(descendant(linda, emma)).
neg(descendant(amy, bob)).
neg(descendant(claire, zoe)).
neg(descendant(tom, ben)).
neg(descendant(dan, liam)).
neg(descendant(ann, ann)).
""",
        bias="""
max_vars(4).
max_body(2).
max_clauses(4).
enable_pi.
enable_recursion.

head_pred(descendant,2).
body_pred(mother,2).
body_pred(father,2).

type(descendant,(person,person)).
type(mother,(person,person)).
type(father,(person,person)).
""",
        expected_pattern="spurious_overfit_artifact",
        timeout_sec=30.0,
    )

    write_task(
        task_id="kinship_cousin",
        domain="kinship",
        source="popper_custom_pi",
        description="Cousin(Person, Person) via shared sibling parents (tests inv1=parent used with reversed var positions).",
        bk="""
mother(ann, amy).
mother(ann, andy).
mother(amy, amelia).
mother(linda, gavin).
mother(linda, helen).
mother(helen, iris).
mother(sara, clara).
mother(sara, derek).
mother(clara, finn).
father(steve, amy).
father(steve, andy).
father(andy, bob).
father(gavin, amelia).
father(derek, grace).
sibling(amy, andy).
sibling(andy, amy).
sibling(gavin, helen).
sibling(helen, gavin).
sibling(clara, derek).
sibling(derek, clara).
""",
        exs="""
pos(cousin(amelia, bob)).
pos(cousin(bob, amelia)).
pos(cousin(amelia, iris)).
pos(cousin(iris, amelia)).
pos(cousin(finn, grace)).
pos(cousin(grace, finn)).
neg(cousin(amy, andy)).
neg(cousin(ann, amelia)).
neg(cousin(amelia, amelia)).
neg(cousin(bob, bob)).
neg(cousin(amelia, finn)).
neg(cousin(bob, iris)).
neg(cousin(helen, amelia)).
neg(cousin(clara, grace)).
neg(cousin(derek, finn)).
""",
        bias="""
max_vars(4).
max_body(3).
max_clauses(3).
enable_pi.

head_pred(cousin,2).
body_pred(mother,2).
body_pred(father,2).
body_pred(sibling,2).

type(cousin,(person,person)).
type(mother,(person,person)).
type(father,(person,person)).
type(sibling,(person,person)).
""",
        expected_pattern="disjunctive_binary_join",
        timeout_sec=45.0,
    )

    write_task(
        task_id="kinship_aunt_or_uncle",
        domain="kinship",
        source="popper_custom_pi",
        description="Aunt/uncle from brother/sister and mother/father covering all 4 gender combinations (2-predicate invention).",
        bk="""
mother(amy, amelia).
father(andy, bob).
mother(helen, iris).
father(gavin, leo).
mother(clara, finn).
father(derek, grace).
mother(nina, oscar).
father(paul, quinn).
sister(amy, andy).
brother(andy, amy).
brother(gavin, helen).
sister(helen, gavin).
sister(clara, derek).
brother(derek, clara).
sister(amy, clara).
brother(derek, paul).
""",
        exs="""
pos(aunt_or_uncle(amy, bob)).
pos(aunt_or_uncle(amy, finn)).
pos(aunt_or_uncle(andy, amelia)).
pos(aunt_or_uncle(helen, leo)).
pos(aunt_or_uncle(gavin, iris)).
pos(aunt_or_uncle(clara, grace)).
pos(aunt_or_uncle(derek, finn)).
pos(aunt_or_uncle(derek, quinn)).
neg(aunt_or_uncle(amy, amelia)).
neg(aunt_or_uncle(andy, bob)).
neg(aunt_or_uncle(bob, amy)).
neg(aunt_or_uncle(amelia, andy)).
neg(aunt_or_uncle(helen, iris)).
neg(aunt_or_uncle(gavin, leo)).
neg(aunt_or_uncle(clara, finn)).
neg(aunt_or_uncle(derek, grace)).
neg(aunt_or_uncle(amy, andy)).
neg(aunt_or_uncle(amy, iris)).
neg(aunt_or_uncle(gavin, bob)).
neg(aunt_or_uncle(derek, oscar)).
""",
        bias="""
max_vars(4).
max_body(2).
max_clauses(5).
enable_pi.

head_pred(aunt_or_uncle,2).
body_pred(mother,2).
body_pred(father,2).
body_pred(brother,2).
body_pred(sister,2).

type(aunt_or_uncle,(person,person)).
type(mother,(person,person)).
type(father,(person,person)).
type(brother,(person,person)).
type(sister,(person,person)).
""",
        expected_pattern="multi_predicate_invention",
        timeout_sec=60.0,
    )

    # =========================================================================
    # 3. GRAPHS & NETWORKS DOMAIN
    # =========================================================================
    transit_bk = """
road(london, oxford).
road(oxford, bristol).
road(bristol, cardiff).
road(york, leeds).
road(edinburgh, glasgow).
rail(london, cambridge).
rail(cambridge, norwich).
rail(oxford, birmingham).
rail(birmingham, manchester).
rail(leeds, manchester).
rail(glasgow, aberdeen).
rail(cardiff, swansea).
"""

    write_task(
        task_id="graph_two_hop_transit",
        domain="graphs",
        source="popper_custom_pi",
        description="Two-hop transit route between cities using road or rail links.",
        bk=transit_bk,
        exs="""
pos(two_hop_route(london, bristol)).
pos(two_hop_route(london, birmingham)).
pos(two_hop_route(london, norwich)).
pos(two_hop_route(oxford, cardiff)).
pos(two_hop_route(oxford, manchester)).
pos(two_hop_route(bristol, swansea)).
pos(two_hop_route(york, manchester)).
pos(two_hop_route(edinburgh, aberdeen)).
neg(two_hop_route(london, oxford)).
neg(two_hop_route(london, cambridge)).
neg(two_hop_route(london, cardiff)).
neg(two_hop_route(bristol, london)).
neg(two_hop_route(manchester, oxford)).
neg(two_hop_route(norwich, london)).
neg(two_hop_route(york, leeds)).
neg(two_hop_route(edinburgh, glasgow)).
neg(two_hop_route(aberdeen, edinburgh)).
neg(two_hop_route(london, london)).
""",
        bias="""
max_vars(4).
max_body(3).
max_clauses(3).
enable_pi.

head_pred(two_hop_route,2).
body_pred(road,2).
body_pred(rail,2).

type(two_hop_route,(city,city)).
type(road,(city,city)).
type(rail,(city,city)).
""",
        expected_pattern="disjunctive_binary",
        timeout_sec=30.0,
    )

    write_task(
        task_id="graph_reachable_transit",
        domain="graphs",
        source="popper_custom_pi",
        description="Recursive transit reachability over road and rail network.",
        bk=transit_bk,
        exs="""
pos(reachable(london, oxford)).
pos(reachable(london, bristol)).
pos(reachable(london, cardiff)).
pos(reachable(london, swansea)).
pos(reachable(london, cambridge)).
pos(reachable(london, norwich)).
pos(reachable(london, birmingham)).
pos(reachable(london, manchester)).
pos(reachable(york, manchester)).
pos(reachable(edinburgh, aberdeen)).
pos(reachable(cambridge, norwich)).
pos(reachable(leeds, manchester)).
neg(reachable(oxford, london)).
neg(reachable(norwich, london)).
neg(reachable(manchester, york)).
neg(reachable(london, york)).
neg(reachable(london, edinburgh)).
neg(reachable(london, leeds)).
neg(reachable(london, aberdeen)).
neg(reachable(york, norwich)).
neg(reachable(york, bristol)).
neg(reachable(york, oxford)).
neg(reachable(edinburgh, cambridge)).
neg(reachable(edinburgh, manchester)).
neg(reachable(aberdeen, glasgow)).
neg(reachable(swansea, london)).
neg(reachable(cambridge, bristol)).
neg(reachable(bristol, manchester)).
""",
        bias="""
max_vars(4).
max_body(2).
max_clauses(4).
enable_pi.
enable_recursion.

head_pred(reachable,2).
body_pred(road,2).
body_pred(rail,2).

type(reachable,(city,city)).
type(road,(city,city)).
type(rail,(city,city)).
""",
        expected_pattern="recursive_with_disjunctive_pi",
        timeout_sec=45.0,
    )

    write_task(
        task_id="graph_undirected_two_hop",
        domain="graphs",
        source="popper_custom_pi",
        description="Undirected 2-hop walk over a directed edge/2 graph (invents symmetric adjacent/2).",
        bk="""
edge(n1, n2).
edge(n3, n2).
edge(n3, n4).
edge(n5, n4).
edge(n6, n7).
edge(n7, n8).
edge(n9, n8).
""",
        exs="""
pos(undirected_two_hop(n1, n3)).
pos(undirected_two_hop(n3, n1)).
pos(undirected_two_hop(n2, n4)).
pos(undirected_two_hop(n4, n2)).
pos(undirected_two_hop(n3, n5)).
pos(undirected_two_hop(n5, n3)).
pos(undirected_two_hop(n6, n8)).
pos(undirected_two_hop(n8, n6)).
pos(undirected_two_hop(n7, n9)).
pos(undirected_two_hop(n9, n7)).
pos(undirected_two_hop(n1, n1)).
pos(undirected_two_hop(n2, n2)).
neg(undirected_two_hop(n1, n2)).
neg(undirected_two_hop(n2, n3)).
neg(undirected_two_hop(n1, n4)).
neg(undirected_two_hop(n1, n5)).
neg(undirected_two_hop(n1, n6)).
neg(undirected_two_hop(n6, n7)).
neg(undirected_two_hop(n6, n9)).
neg(undirected_two_hop(n4, n8)).
""",
        bias="""
max_vars(4).
max_body(2).
max_clauses(3).
enable_pi.

head_pred(undirected_two_hop,2).
body_pred(edge,2).

type(undirected_two_hop,(node,node)).
type(edge,(node,node)).
""",
        expected_pattern="symmetric_closure_pi",
        timeout_sec=30.0,
    )

    write_task(
        task_id="graph_four_hop_path",
        domain="graphs",
        source="popper_custom_pi",
        description="Four-hop directed path from edge/2 with max_body(2) (pure conjunctive macro-invention: two_hop).",
        bk="""
edge(a1, a2).
edge(a2, a3).
edge(a3, a4).
edge(a4, a5).
edge(a5, a6).
edge(b1, b2).
edge(b2, b3).
edge(b3, b4).
edge(b4, b5).
edge(c1, c2).
edge(c2, c3).
edge(c3, c4).
""",
        exs="""
pos(four_hop(a1, a5)).
pos(four_hop(a2, a6)).
pos(four_hop(b1, b5)).
neg(four_hop(a1, a2)).
neg(four_hop(a1, a3)).
neg(four_hop(a1, a4)).
neg(four_hop(a1, a6)).
neg(four_hop(a5, a1)).
neg(four_hop(b1, b4)).
neg(four_hop(c1, c4)).
neg(four_hop(a1, b5)).
neg(four_hop(b2, b5)).
""",
        bias="""
max_vars(3).
max_body(2).
max_clauses(2).
enable_pi.

head_pred(four_hop,2).
body_pred(edge,2).

type(four_hop,(node,node)).
type(edge,(node,node)).
""",
        expected_pattern="conjunctive_macro_binary",
        timeout_sec=30.0,
    )

    write_task(
        task_id="graph_colored_edge",
        domain="graphs",
        source="popper_custom_pi",
        description="Directed edge whose endpoints are both primary-colored (red or blue) across all 4 color pairs — unary PI.",
        bk="""
edge(v1, v2).
edge(v2, v4).
edge(v1, v4).
edge(v6, v7).
edge(v2, v3).
edge(v3, v4).
edge(v4, v5).
edge(v5, v6).
edge(v7, v8).
edge(v8, v1).
red(v1).
blue(v2).
green(v3).
red(v4).
yellow(v5).
blue(v6).
blue(v7).
green(v8).
""",
        exs="""
pos(valid_link(v1, v2)).
pos(valid_link(v2, v4)).
pos(valid_link(v1, v4)).
pos(valid_link(v6, v7)).
neg(valid_link(v2, v3)).
neg(valid_link(v3, v4)).
neg(valid_link(v4, v5)).
neg(valid_link(v5, v6)).
neg(valid_link(v7, v8)).
neg(valid_link(v8, v1)).
neg(valid_link(v2, v1)).
neg(valid_link(v4, v1)).
neg(valid_link(v1, v6)).
neg(valid_link(v6, v2)).
neg(valid_link(v4, v7)).
neg(valid_link(v1, v1)).
neg(valid_link(v2, v2)).
""",
        bias="""
max_vars(3).
max_body(3).
max_clauses(3).
enable_pi.

head_pred(valid_link,2).
body_pred(edge,2).
body_pred(red,1).
body_pred(blue,1).
body_pred(green,1).
body_pred(yellow,1).

type(valid_link,(node,node)).
type(edge,(node,node)).
type(red,(node,)).
type(blue,(node,)).
type(green,(node,)).
type(yellow,(node,)).
""",
        expected_pattern="disjunctive_unary",
        timeout_sec=30.0,
    )

    write_task(
        task_id="graph_pkg_indirect_dep",
        domain="graphs",
        source="popper_custom_pi",
        description="Two-step software package dependency over runtime depends/2 and build requires/2.",
        bk="""
depends(app, web).
depends(web, http).
depends(http, tls).
depends(cli, parser).
requires(web, logger).
requires(logger, fmt).
requires(parser, lexer).
requires(app, linter).
requires(linter, ast).
""",
        exs="""
pos(indirect_dep(app, http)).
pos(indirect_dep(app, logger)).
pos(indirect_dep(app, ast)).
pos(indirect_dep(web, tls)).
pos(indirect_dep(web, fmt)).
pos(indirect_dep(cli, lexer)).
neg(indirect_dep(app, web)).
neg(indirect_dep(app, tls)).
neg(indirect_dep(http, web)).
neg(indirect_dep(web, app)).
neg(indirect_dep(cli, parser)).
neg(indirect_dep(app, lexer)).
neg(indirect_dep(logger, fmt)).
neg(indirect_dep(linter, ast)).
""",
        bias="""
max_vars(4).
max_body(3).
max_clauses(3).
enable_pi.

head_pred(indirect_dep,2).
body_pred(depends,2).
body_pred(requires,2).

type(indirect_dep,(package,package)).
type(depends,(package,package)).
type(requires,(package,package)).
""",
        expected_pattern="disjunctive_binary",
        timeout_sec=30.0,
    )

    # =========================================================================
    # 4. RELATIONAL DATABASES / COMMERCE / ACCESS CONTROL / ACADEMIA
    # =========================================================================
    write_task(
        task_id="db_trade_chain_ternary",
        domain="relational_db",
        source="popper_custom_pi",
        description="Two-step item ownership transfer across sold(Person,Person,Item) and gifted(Person,Person,Item) — ternary PI!",
        bk="""
sold(alice, bob, guitar).
gifted(bob, carol, guitar).
gifted(dave, eve, watch).
sold(eve, frank, watch).
sold(alice, dave, book).
sold(dave, grace, book).
gifted(carol, heidi, ring).
gifted(heidi, ivan, ring).
sold(frank, grace, bike).
gifted(bob, dave, lamp).
""",
        exs="""
pos(transferred_twice(alice, carol, guitar)).
pos(transferred_twice(dave, frank, watch)).
pos(transferred_twice(alice, grace, book)).
pos(transferred_twice(carol, ivan, ring)).
neg(transferred_twice(alice, bob, guitar)).
neg(transferred_twice(bob, carol, guitar)).
neg(transferred_twice(carol, alice, guitar)).
neg(transferred_twice(alice, carol, watch)).
neg(transferred_twice(dave, eve, watch)).
neg(transferred_twice(frank, grace, bike)).
neg(transferred_twice(alice, dave, lamp)).
neg(transferred_twice(bob, grace, book)).
""",
        bias="""
max_vars(4).
max_body(2).
max_clauses(3).
enable_pi.

head_pred(transferred_twice,3).
body_pred(sold,3).
body_pred(gifted,3).

type(transferred_twice,(person,person,item)).
type(sold,(person,person,item)).
type(gifted,(person,person,item)).
""",
        expected_pattern="disjunctive_ternary",
        timeout_sec=45.0,
    )

    write_task(
        task_id="db_vendor_supply_double_pi",
        domain="relational_db",
        source="popper_custom_pi",
        description="Client can obtain item via primary/backup vendor that manufactures/distributes item across all 4 combos (2-predicate invention).",
        bk="""
primary_vendor(acme, alpha).
backup_vendor(acme, beta).
primary_vendor(globex, gamma).
backup_vendor(globex, delta).
primary_vendor(initech, epsilon).
backup_vendor(initech, zeta).
manufactures(alpha, bolt).
distributes(alpha, nut).
distributes(beta, washer).
manufactures(beta, screw).
manufactures(gamma, gear).
distributes(delta, spring).
manufactures(epsilon, rivet).
manufactures(zeta, pin).
""",
        exs="""
pos(can_source(acme, bolt)).
pos(can_source(acme, nut)).
pos(can_source(acme, washer)).
pos(can_source(acme, screw)).
pos(can_source(globex, gear)).
pos(can_source(globex, spring)).
pos(can_source(initech, rivet)).
pos(can_source(initech, pin)).
neg(can_source(acme, gear)).
neg(can_source(acme, spring)).
neg(can_source(acme, rivet)).
neg(can_source(acme, pin)).
neg(can_source(globex, bolt)).
neg(can_source(globex, washer)).
neg(can_source(globex, screw)).
neg(can_source(initech, bolt)).
neg(can_source(initech, nut)).
neg(can_source(initech, spring)).
""",
        bias="""
max_vars(3).
max_body(2).
max_clauses(5).
enable_pi.

head_pred(can_source,2).
body_pred(primary_vendor,2).
body_pred(backup_vendor,2).
body_pred(manufactures,2).
body_pred(distributes,2).

type(can_source,(client,item)).
type(primary_vendor,(client,vendor)).
type(backup_vendor,(client,vendor)).
type(manufactures,(vendor,item)).
type(distributes,(vendor,item)).
""",
        expected_pattern="multi_predicate_invention_multitype",
        timeout_sec=45.0,
    )

    write_task(
        task_id="db_conflict_of_interest",
        domain="relational_db",
        source="popper_custom_pi",
        description="Two-hop academic conflict of interest across coauthor/2 and advisor/2 covering all 4 hop pairs.",
        bk="""
coauthor(r1, r2).
advisor(r2, r3).
advisor(r4, r5).
coauthor(r5, r6).
advisor(r1, r7).
advisor(r7, r8).
coauthor(r3, r9).
coauthor(r9, r10).
""",
        exs="""
pos(indirect_conflict(r1, r3)).
pos(indirect_conflict(r1, r8)).
pos(indirect_conflict(r4, r6)).
pos(indirect_conflict(r2, r9)).
pos(indirect_conflict(r3, r10)).
neg(indirect_conflict(r1, r2)).
neg(indirect_conflict(r2, r3)).
neg(indirect_conflict(r3, r1)).
neg(indirect_conflict(r6, r4)).
neg(indirect_conflict(r1, r4)).
neg(indirect_conflict(r1, r9)).
neg(indirect_conflict(r1, r10)).
neg(indirect_conflict(r4, r5)).
neg(indirect_conflict(r8, r1)).
neg(indirect_conflict(r3, r9)).
neg(indirect_conflict(r1, r6)).
neg(indirect_conflict(r4, r8)).
""",
        bias="""
max_vars(4).
max_body(2).
max_clauses(3).
enable_pi.

head_pred(indirect_conflict,2).
body_pred(coauthor,2).
body_pred(advisor,2).

type(indirect_conflict,(researcher,researcher)).
type(coauthor,(researcher,researcher)).
type(advisor,(researcher,researcher)).
""",
        expected_pattern="disjunctive_binary",
        timeout_sec=30.0,
    )

    write_task(
        task_id="db_access_control",
        domain="relational_db",
        source="popper_custom_pi",
        description="RBAC user access via direct/inherited role and read/write permission (multi-type double PI).",
        bk="""
direct_role(u_alice, dev).
temp_role(u_bob, qa).
direct_role(u_carol, ops).
temp_role(u_dave, dev).
read_perm(dev, repo_a).
write_perm(dev, repo_b).
read_perm(qa, staging_db).
write_perm(ops, prod_db).
read_perm(ops, logs).
""",
        exs="""
pos(can_access(u_alice, repo_a)).
pos(can_access(u_alice, repo_b)).
pos(can_access(u_bob, staging_db)).
pos(can_access(u_carol, prod_db)).
pos(can_access(u_carol, logs)).
pos(can_access(u_dave, repo_a)).
pos(can_access(u_dave, repo_b)).
neg(can_access(u_alice, prod_db)).
neg(can_access(u_alice, staging_db)).
neg(can_access(u_bob, repo_a)).
neg(can_access(u_bob, prod_db)).
neg(can_access(u_carol, repo_a)).
neg(can_access(u_dave, logs)).
""",
        bias="""
max_vars(3).
max_body(2).
max_clauses(5).
enable_pi.

head_pred(can_access,2).
body_pred(direct_role,2).
body_pred(temp_role,2).
body_pred(read_perm,2).
body_pred(write_perm,2).

type(can_access,(user,resource)).
type(direct_role,(user,role)).
type(temp_role,(user,role)).
type(read_perm,(role,resource)).
type(write_perm,(role,resource)).
""",
        expected_pattern="multi_predicate_invention_multitype",
        timeout_sec=45.0,
    )

    write_task(
        task_id="db_course_prereq_chain",
        domain="relational_db",
        source="popper_custom_pi",
        description="Recursive prerequisite chain over mandatory and recommended prerequisites.",
        bk="""
mandatory_prereq(cs101, cs102).
mandatory_prereq(cs102, cs201).
recommended_prereq(cs201, cs301).
recommended_prereq(math101, cs201).
mandatory_prereq(cs301, cs401).
mandatory_prereq(math101, math201).
recommended_prereq(math201, ml301).
""",
        exs="""
pos(any_prereq(cs101, cs102)).
pos(any_prereq(cs101, cs201)).
pos(any_prereq(cs101, cs301)).
pos(any_prereq(cs101, cs401)).
pos(any_prereq(math101, cs201)).
pos(any_prereq(math101, cs301)).
pos(any_prereq(math101, cs401)).
pos(any_prereq(math101, ml301)).
pos(any_prereq(cs201, cs401)).
neg(any_prereq(cs401, cs101)).
neg(any_prereq(cs201, cs101)).
neg(any_prereq(cs101, math201)).
neg(any_prereq(cs101, ml301)).
neg(any_prereq(math201, cs201)).
neg(any_prereq(cs301, math101)).
neg(any_prereq(cs101, cs101)).
""",
        bias="""
max_vars(4).
max_body(2).
max_clauses(4).
enable_pi.
enable_recursion.

head_pred(any_prereq,2).
body_pred(mandatory_prereq,2).
body_pred(recommended_prereq,2).

type(any_prereq,(course,course)).
type(mandatory_prereq,(course,course)).
type(recommended_prereq,(course,course)).
""",
        expected_pattern="recursive_with_disjunctive_pi",
        timeout_sec=45.0,
    )

    write_task(
        task_id="db_academic_lineage",
        domain="relational_db",
        source="popper_custom_pi",
        description="Academic grandparent across phd_advisor/2 and postdoc_mentor/2.",
        bk="""
phd_advisor(prof_a, prof_b).
postdoc_mentor(prof_b, prof_c).
postdoc_mentor(prof_d, prof_e).
phd_advisor(prof_e, prof_f).
phd_advisor(prof_a, prof_g).
phd_advisor(prof_g, prof_h).
postdoc_mentor(prof_c, prof_i).
postdoc_mentor(prof_i, prof_j).
""",
        exs="""
pos(academic_grandparent(prof_a, prof_c)).
pos(academic_grandparent(prof_d, prof_f)).
pos(academic_grandparent(prof_a, prof_h)).
pos(academic_grandparent(prof_b, prof_i)).
pos(academic_grandparent(prof_c, prof_j)).
neg(academic_grandparent(prof_a, prof_b)).
neg(academic_grandparent(prof_c, prof_a)).
neg(academic_grandparent(prof_a, prof_i)).
neg(academic_grandparent(prof_d, prof_e)).
neg(academic_grandparent(prof_f, prof_d)).
neg(academic_grandparent(prof_a, prof_f)).
neg(academic_grandparent(prof_g, prof_c)).
""",
        bias="""
max_vars(4).
max_body(2).
max_clauses(3).
enable_pi.

head_pred(academic_grandparent,2).
body_pred(phd_advisor,2).
body_pred(postdoc_mentor,2).

type(academic_grandparent,(scholar,scholar)).
type(phd_advisor,(scholar,scholar)).
type(postdoc_mentor,(scholar,scholar)).
""",
        expected_pattern="disjunctive_binary",
        timeout_sec=30.0,
    )

    # =========================================================================
    # 5. TRAINS & ZENDO STRUCTURAL OBJECT DOMAINS
    # =========================================================================
    write_task(
        task_id="trains_two_special_cars",
        domain="trains",
        source="popper_custom_pi",
        description="Train has two coupled cars (coupled(Car,Car)) both satisfying a disjunctive car property (short or roof_closed).",
        bk="""
has_car(t1, c11). has_car(t1, c12). coupled(c11, c12). short(c11). roof_closed(c12).
has_car(t2, c21). has_car(t2, c22). coupled(c21, c22). short(c21). short(c22).
has_car(t3, c31). has_car(t3, c32). coupled(c31, c32). roof_closed(c31). roof_closed(c32).
has_car(t4, c41). has_car(t4, c42). coupled(c41, c42). roof_closed(c41). short(c42).
has_car(t5, c51). has_car(t5, c52). coupled(c51, c52). long(c51). roof_open(c51). short(c52).
has_car(t6, c61). has_car(t6, c62). coupled(c61, c62). roof_closed(c61). long(c62). roof_open(c62).
has_car(t7, c71). has_car(t7, c72). coupled(c71, c72). long(c71). roof_open(c71). long(c72). roof_open(c72).
has_car(t8, c81). has_car(t8, c82). coupled(c81, c82). short(c81). long(c82). roof_open(c82).
has_car(t9, c91). has_car(t9, c92). coupled(c91, c92). long(c91). roof_open(c91). roof_closed(c92).
has_car(t10, c101). has_car(t10, c102). short(c101). roof_closed(c102).
""",
        exs="""
pos(eastbound(t1)).
pos(eastbound(t2)).
pos(eastbound(t3)).
pos(eastbound(t4)).
neg(eastbound(t5)).
neg(eastbound(t6)).
neg(eastbound(t7)).
neg(eastbound(t8)).
neg(eastbound(t9)).
neg(eastbound(t10)).
""",
        bias="""
max_vars(4).
max_body(4).
max_clauses(3).
enable_pi.

head_pred(eastbound,1).
body_pred(has_car,2).
body_pred(coupled,2).
body_pred(short,1).
body_pred(long,1).
body_pred(roof_closed,1).
body_pred(roof_open,1).

type(eastbound,(train,)).
type(has_car,(train,car)).
type(coupled,(car,car)).
type(short,(car,)).
type(long,(car,)).
type(roof_closed,(car,)).
type(roof_open,(car,)).
""",
        expected_pattern="disjunctive_unary_object_property",
        timeout_sec=45.0,
    )

    write_task(
        task_id="trains_coupled_conjunctive_cars",
        domain="trains",
        source="popper_custom_pi",
        description="Train has two coupled cars both satisfying conjunctive property (short & roof_closed) with max_body(3).",
        bk="""
has_car(t1, c11). has_car(t1, c12). coupled(c11, c12). short(c11). roof_closed(c11). short(c12). roof_closed(c12).
has_car(t2, c21). has_car(t2, c22). has_car(t2, c23). coupled(c21, c22). coupled(c22, c23). long(c21). short(c22). roof_closed(c22). short(c23). roof_closed(c23).
has_car(t3, c31). has_car(t3, c32). coupled(c31, c32). short(c31). roof_closed(c31). short(c32). roof_open(c32).
has_car(t4, c41). has_car(t4, c42). coupled(c41, c42). short(c41). roof_closed(c41). long(c42). roof_closed(c42).
has_car(t5, c51). has_car(t5, c52). coupled(c51, c52). short(c51). roof_open(c51). short(c52). roof_open(c52).
has_car(t6, c61). has_car(t6, c62). coupled(c61, c62). long(c61). roof_closed(c61). long(c62). roof_closed(c62).
has_car(t7, c71). has_car(t7, c72). has_car(t7, c73). coupled(c71, c72). coupled(c72, c73). short(c71). roof_closed(c71). long(c72). short(c73). roof_closed(c73).
""",
        exs="""
pos(eastbound(t1)).
pos(eastbound(t2)).
neg(eastbound(t3)).
neg(eastbound(t4)).
neg(eastbound(t5)).
neg(eastbound(t6)).
neg(eastbound(t7)).
""",
        bias="""
max_vars(4).
max_body(4).
max_clauses(2).
enable_pi.

head_pred(eastbound,1).
body_pred(has_car,2).
body_pred(coupled,2).
body_pred(short,1).
body_pred(long,1).
body_pred(roof_closed,1).
body_pred(roof_open,1).

type(eastbound,(train,)).
type(has_car,(train,car)).
type(coupled,(car,car)).
type(short,(car,)).
type(long,(car,)).
type(roof_closed,(car,)).
type(roof_open,(car,)).
""",
        expected_pattern="conjunctive_unary_object_property",
        timeout_sec=45.0,
    )

    write_task(
        task_id="zendo_contact_colored_pair",
        domain="zendo",
        source="popper_custom_pi",
        description="Zendo scene has two touching pieces that are both warm-colored (red or yellow).",
        bk="""
piece(s1, p11). piece(s1, p12). contact(p11, p12). red(p11). yellow(p12).
piece(s2, p21). piece(s2, p22). contact(p21, p22). red(p21). red(p22).
piece(s3, p31). piece(s3, p32). contact(p31, p32). yellow(p31). yellow(p32).
piece(s4, p41). piece(s4, p42). contact(p41, p42). yellow(p41). red(p42).
piece(s5, p51). piece(s5, p52). contact(p51, p52). red(p51). blue(p52).
piece(s6, p61). piece(s6, p62). contact(p61, p62). blue(p61). yellow(p62).
piece(s7, p71). piece(s7, p72). contact(p71, p72). blue(p71). green(p72).
piece(s8, p81). piece(s8, p82). red(p81). yellow(p82).
""",
        exs="""
pos(zendo(s1)).
pos(zendo(s2)).
pos(zendo(s3)).
pos(zendo(s4)).
neg(zendo(s5)).
neg(zendo(s6)).
neg(zendo(s7)).
neg(zendo(s8)).
""",
        bias="""
max_vars(4).
max_body(4).
max_clauses(3).
enable_pi.

head_pred(zendo,1).
body_pred(piece,2).
body_pred(contact,2).
body_pred(red,1).
body_pred(yellow,1).
body_pred(blue,1).
body_pred(green,1).

type(zendo,(state,)).
type(piece,(state,piece)).
type(contact,(piece,piece)).
type(red,(piece,)).
type(yellow,(piece,)).
type(blue,(piece,)).
type(green,(piece,)).
""",
        expected_pattern="disjunctive_unary_object_property",
        timeout_sec=45.0,
    )

    # =========================================================================
    # 6. LISTS & SEQUENCES DOMAIN (datalog-friendly encoded lists & sequences)
    # =========================================================================
    write_task(
        task_id="list_drop4_macro",
        domain="lists",
        source="popper_custom_pi",
        description="Drop 4 elements from a list using tail/2 with max_body(2) (invents drop2/2).",
        bk="""
tail([_|T], T).
""",
        exs="""
pos(drop4([a,b,c,d,e], [e])).
pos(drop4([1,2,3,4], [])).
pos(drop4([x,y,z,w,u,v], [u,v])).
pos(drop4([p,q,r,s,t], [t])).
neg(drop4([a,b,c,d,e], [d,e])).
neg(drop4([a,b,c,d,e], [c,d,e])).
neg(drop4([a,b,c,d,e], [])).
neg(drop4([1,2,3,4], [4])).
neg(drop4([1,2,3], [])).
neg(drop4([x,y,z,w,u,v], [w,u,v])).
""",
        bias="""
max_vars(3).
max_body(2).
max_clauses(2).
enable_pi.

head_pred(drop4,2).
body_pred(tail,2).

type(drop4,(list,list)).
type(tail,(list,list)).
""",
        expected_pattern="conjunctive_macro_list",
        timeout_sec=30.0,
    )

    write_task(
        task_id="list_first_two_alnum",
        domain="lists",
        source="popper_custom_pi",
        description="List starts with two elements that are each a vowel or digit (invents unary element classifier).",
        bk="""
first_elem([H|_], H).
second_elem([_,H|_], H).
vowel(a). vowel(e). vowel(i). vowel(o). vowel(u).
digit(0). digit(1). digit(2). digit(3). digit(4).
consonant(b). consonant(c). consonant(d). consonant(k). consonant(m).
""",
        exs="""
pos(valid_prefix([a, 1, b])).
pos(valid_prefix([e, o, c])).
pos(valid_prefix([2, 3, d])).
pos(valid_prefix([4, u, k])).
pos(valid_prefix([i, 0])).
neg(valid_prefix([b, a, c])).
neg(valid_prefix([a, b, c])).
neg(valid_prefix([1, k, o])).
neg(valid_prefix([d, 2, e])).
neg(valid_prefix([c, m, 3])).
neg(valid_prefix([k, e, 1])).
neg(valid_prefix([a])).
neg(valid_prefix([])).
""",
        bias="""
max_vars(4).
max_body(4).
max_clauses(3).
enable_pi.

head_pred(valid_prefix,1).
body_pred(first_elem,2).
body_pred(second_elem,2).
body_pred(vowel,1).
body_pred(digit,1).
body_pred(consonant,1).

type(valid_prefix,(list,)).
type(first_elem,(list,element)).
type(second_elem,(list,element)).
type(vowel,(element,)).
type(digit,(element,)).
type(consonant,(element,)).
""",
        expected_pattern="disjunctive_unary_list_element",
        timeout_sec=30.0,
    )

    write_task(
        task_id="seq_double_valid_token",
        domain="strings",
        source="popper_custom_pi",
        description="Token sequence where both first_char and second_char are upper or digit.",
        bk="""
first_char(s1, c_A). second_char(s1, c_1).
first_char(s2, c_B). second_char(s2, c_C).
first_char(s3, c_2). second_char(s3, c_3).
first_char(s4, c_4). second_char(s4, c_D).
first_char(s5, c_a). second_char(s5, c_1).
first_char(s6, c_A). second_char(s6, c_b).
first_char(s7, c_x). second_char(s7, c_y).
first_char(s8, c_1). second_char(s8, c_z).
first_char(s9, c_a). second_char(s9, c_B).
first_char(s10, c_x). second_char(s10, c_3).
upper(c_A). upper(c_B). upper(c_C). upper(c_D).
digit(c_1). digit(c_2). digit(c_3). digit(c_4).
lower(c_a). lower(c_b). lower(c_x). lower(c_y). lower(c_z).
""",
        exs="""
pos(valid_code(s1)).
pos(valid_code(s2)).
pos(valid_code(s3)).
pos(valid_code(s4)).
neg(valid_code(s5)).
neg(valid_code(s6)).
neg(valid_code(s7)).
neg(valid_code(s8)).
neg(valid_code(s9)).
neg(valid_code(s10)).
""",
        bias="""
max_vars(4).
max_body(4).
max_clauses(3).
enable_pi.

head_pred(valid_code,1).
body_pred(first_char,2).
body_pred(second_char,2).
body_pred(upper,1).
body_pred(digit,1).
body_pred(lower,1).

type(valid_code,(token,)).
type(first_char,(token,char)).
type(second_char,(token,char)).
type(upper,(char,)).
type(digit,(char,)).
type(lower,(char,)).
""",
        expected_pattern="disjunctive_unary_char_class",
        timeout_sec=30.0,
    )

    # =========================================================================
    # 7. ROBOTS / GRIDWORLD / GAMES DOMAIN
    # =========================================================================
    # Ground finite 5x5 grid so Popper runs fast and datalog-cleanly
    grid_facts = []
    for x in range(5):
        for y in range(5):
            if x + 1 < 5:
                grid_facts.append(f"move_right(s_{x}_{y}, s_{x+1}_{y}).")
                grid_facts.append(f"move_left(s_{x+1}_{y}, s_{x}_{y}).")
            if y + 1 < 5:
                grid_facts.append(f"move_up(s_{x}_{y}, s_{x}_{y+1}).")
                grid_facts.append(f"move_down(s_{x}_{y+1}, s_{x}_{y}).")
    grid_bk = "\n".join(grid_facts)

    write_task(
        task_id="robot_double_diagonal",
        domain="games",
        source="popper_custom_pi",
        description="Robot moves two diagonal steps (right+up twice) with max_body(2) — invents diagonal macro-action.",
        bk=grid_bk,
        exs="""
pos(two_diagonals(s_0_0, s_2_2)).
pos(two_diagonals(s_1_0, s_3_2)).
pos(two_diagonals(s_0_1, s_2_3)).
pos(two_diagonals(s_2_2, s_4_4)).
pos(two_diagonals(s_1_2, s_3_4)).
neg(two_diagonals(s_0_0, s_1_1)).
neg(two_diagonals(s_0_0, s_2_1)).
neg(two_diagonals(s_0_0, s_1_2)).
neg(two_diagonals(s_0_0, s_2_0)).
neg(two_diagonals(s_0_0, s_0_2)).
neg(two_diagonals(s_2_2, s_0_0)).
neg(two_diagonals(s_1_1, s_2_2)).
neg(two_diagonals(s_0_0, s_3_3)).
""",
        bias="""
max_vars(3).
max_body(2).
max_clauses(2).
enable_pi.

head_pred(two_diagonals,2).
body_pred(move_right,2).
body_pred(move_up,2).

type(two_diagonals,(state,state)).
type(move_right,(state,state)).
type(move_up,(state,state)).
""",
        expected_pattern="conjunctive_macro_action",
        timeout_sec=30.0,
    )

    write_task(
        task_id="robot_two_horiz_steps",
        domain="games",
        source="popper_custom_pi",
        description="Robot makes two horizontal moves (left or right each step) — invents horizontal_step.",
        bk=grid_bk,
        exs="""
pos(two_horiz(s_0_0, s_2_0)).
pos(two_horiz(s_2_0, s_0_0)).
pos(two_horiz(s_1_1, s_3_1)).
pos(two_horiz(s_2_2, s_2_2)).
pos(two_horiz(s_1_0, s_1_0)).
pos(two_horiz(s_4_3, s_2_3)).
neg(two_horiz(s_0_0, s_1_0)).
neg(two_horiz(s_0_0, s_3_0)).
neg(two_horiz(s_0_0, s_0_2)).
neg(two_horiz(s_0_0, s_1_1)).
neg(two_horiz(s_1_1, s_2_1)).
neg(two_horiz(s_2_2, s_2_4)).
neg(two_horiz(s_0_0, s_2_1)).
""",
        bias="""
max_vars(3).
max_body(2).
max_clauses(3).
enable_pi.

head_pred(two_horiz,2).
body_pred(move_left,2).
body_pred(move_right,2).
body_pred(move_up,2).
body_pred(move_down,2).

type(two_horiz,(state,state)).
type(move_left,(state,state)).
type(move_right,(state,state)).
type(move_up,(state,state)).
type(move_down,(state,state)).
""",
        expected_pattern="disjunctive_binary_action",
        timeout_sec=30.0,
    )

    write_task(
        task_id="game_queen_two_steps",
        domain="games",
        source="popper_custom_pi",
        description="Board piece moves two steps where each step is a rook_step or bishop_step (invents queen_step).",
        bk="""
rook_step(a1, a2). rook_step(a2, a3). rook_step(a1, b1). rook_step(b1, c1).
rook_step(b2, b3). rook_step(b2, c2). rook_step(c2, c3).
bishop_step(a1, b2). bishop_step(b2, c3). bishop_step(a2, b3). bishop_step(b1, c2).
bishop_step(c1, b2). bishop_step(b2, a3).
""",
        exs="""
pos(two_queen_steps(a1, a3)).
pos(two_queen_steps(a1, c1)).
pos(two_queen_steps(a1, c3)).
pos(two_queen_steps(a1, b3)).
pos(two_queen_steps(a1, c2)).
pos(two_queen_steps(c1, a3)).
pos(two_queen_steps(c1, c3)).
pos(two_queen_steps(b1, c3)).
neg(two_queen_steps(a1, a2)).
neg(two_queen_steps(a1, b1)).
neg(two_queen_steps(a1, b2)).
neg(two_queen_steps(a3, a1)).
neg(two_queen_steps(c3, a1)).
neg(two_queen_steps(b2, a1)).
neg(two_queen_steps(b3, c1)).
""",
        bias="""
max_vars(4).
max_body(2).
max_clauses(3).
enable_pi.

head_pred(two_queen_steps,2).
body_pred(rook_step,2).
body_pred(bishop_step,2).

type(two_queen_steps,(square,square)).
type(rook_step,(square,square)).
type(bishop_step,(square,square)).
""",
        expected_pattern="disjunctive_binary_game",
        timeout_sec=30.0,
    )

    write_task(
        task_id="game_safe_knight_jump",
        domain="games",
        source="popper_custom_pi",
        description="Knight jump between two safe squares (each protected or fortified) across all 4 pairs — unary square PI.",
        bk="""
knight_jump(a1, b3).
knight_jump(b3, c1).
knight_jump(a1, c2).
knight_jump(c2, b4).
knight_jump(b4, d3).
knight_jump(c1, a2).
knight_jump(b1, c3).
knight_jump(c3, a2).
knight_jump(a2, c1).
knight_jump(d1, b2).
protected(a1).
fortified(b3).
protected(c1).
fortified(c2).
fortified(b4).
protected(d3).
exposed(a2).
exposed(b1).
protected(c3).
exposed(d1).
fortified(b2).
""",
        exs="""
pos(safe_jump(a1, b3)).
pos(safe_jump(b3, c1)).
pos(safe_jump(a1, c2)).
pos(safe_jump(c2, b4)).
pos(safe_jump(b4, d3)).
neg(safe_jump(c1, a2)).
neg(safe_jump(b1, c3)).
neg(safe_jump(c3, a2)).
neg(safe_jump(a2, c1)).
neg(safe_jump(d1, b2)).
neg(safe_jump(b3, a1)).
neg(safe_jump(a1, c1)).
neg(safe_jump(c1, b3)).
neg(safe_jump(a1, b4)).
neg(safe_jump(b3, d3)).
neg(safe_jump(c2, c1)).
""",
        bias="""
max_vars(3).
max_body(3).
max_clauses(3).
enable_pi.

head_pred(safe_jump,2).
body_pred(knight_jump,2).
body_pred(protected,1).
body_pred(fortified,1).
body_pred(exposed,1).

type(safe_jump,(square,square)).
type(knight_jump,(square,square)).
type(protected,(square,)).
type(fortified,(square,)).
type(exposed,(square,)).
""",
        expected_pattern="disjunctive_unary_game",
        timeout_sec=30.0,
    )

    # =========================================================================
    # 8. INTENTIONAL CONJUNCTION-SPLITTING / COMPRESSION ARTIFACT PROBES (RQ4)
    # =========================================================================
    write_task(
        task_id="artifact_flat_rule_split_commerce",
        domain="relational_db",
        source="popper_custom_pi",
        description="Single 4-literal flat commerce rule forced through max_body(2) to elicit a syntactic compression split.",
        bk="""
ordered(alice, ord1). item_in(ord1, laptop). high_value(laptop). verified(alice).
ordered(bob, ord2). item_in(ord2, camera). high_value(camera). verified(bob).
ordered(carol, ord3). item_in(ord3, mouse). low_value(mouse). verified(carol).
ordered(dave, ord4). item_in(ord4, laptop). high_value(laptop). unverified(dave).
ordered(eve, ord5). item_in(ord5, phone). high_value(phone). verified(eve).
ordered(frank, ord6). item_in(ord6, cable). low_value(cable). unverified(frank).
""",
        exs="""
pos(priority_customer(alice)).
pos(priority_customer(bob)).
pos(priority_customer(eve)).
neg(priority_customer(carol)).
neg(priority_customer(dave)).
neg(priority_customer(frank)).
""",
        bias="""
max_vars(4).
max_body(2).
max_clauses(3).
enable_pi.

head_pred(priority_customer,1).
body_pred(ordered,2).
body_pred(item_in,2).
body_pred(high_value,1).
body_pred(low_value,1).
body_pred(verified,1).
body_pred(unverified,1).

type(priority_customer,(customer,)).
type(ordered,(customer,order)).
type(item_in,(order,item)).
type(high_value,(item,)).
type(low_value,(item,)).
type(verified,(customer,)).
type(unverified,(customer,)).
""",
        expected_pattern="conjunction_split_artifact",
        timeout_sec=30.0,
    )

    write_task(
        task_id="artifact_flat_rule_split_graph",
        domain="graphs",
        source="popper_custom_pi",
        description="3-hop typed path a->b->c->d forced through max_body(2) to elicit an arbitrary intermediate split.",
        bk="""
edge(n1, n2). edge(n2, n3). edge(n3, n4).
edge(m1, m2). edge(m2, m3). edge(m3, m4).
edge(k1, k2). edge(k2, k3).
start_node(n1). start_node(m1). start_node(k1).
end_node(n4). end_node(m4). end_node(k3).
""",
        exs="""
pos(valid_three_hop(n1, n4)).
pos(valid_three_hop(m1, m4)).
neg(valid_three_hop(n1, n2)).
neg(valid_three_hop(n1, n3)).
neg(valid_three_hop(n2, n4)).
neg(valid_three_hop(k1, k3)).
neg(valid_three_hop(m1, m3)).
neg(valid_three_hop(n4, n1)).
neg(valid_three_hop(n1, m4)).
""",
        bias="""
max_vars(4).
max_body(2).
max_clauses(2).
enable_pi.

head_pred(valid_three_hop,2).
body_pred(edge,2).
body_pred(start_node,1).
body_pred(end_node,1).

type(valid_three_hop,(node,node)).
type(edge,(node,node)).
type(start_node,(node,)).
type(end_node,(node,)).
""",
        expected_pattern="conjunction_split_3hop",
        timeout_sec=30.0,
    )

    print(f"Generated tasks in {TASKS_ROOT}: {len(list(TASKS_ROOT.iterdir()))} tasks")


if __name__ == "__main__":
    build_all_tasks()
