"""Curated gold Prolog programs with helper predicates (Part 1: Kinship, Graphs/Trees, Relational DB/Commerce, Lists)."""

from __future__ import annotations

from typing import Any

# Each spec defines a self-contained, executable Prolog problem with:
# - id, domain, description, target_pred
# - helpers: list of dicts {name, arity, relational_name, lexical_name, arg_types, is_asymmetric_binary}
# - gold_program: idiomatic human-written Prolog with meaningful helper and variable names
# - bk: ground facts / helper predicates representing background knowledge
# - bias: Popper-style bias.pl declarations (head_pred, body_pred, type, optional direction)
# - pos_exs, neg_exs: ground queries verifying the target predicate in SWI-Prolog

GOLD_SPECS_PART1: list[dict[str, Any]] = [
    # -------------------------------------------------------------------------
    # DOMAIN 1: KINSHIP & SOCIAL RELATIONS (8 programs)
    # -------------------------------------------------------------------------
    {
        "id": "kinship_01_grandparent",
        "domain": "kinship",
        "description": "Grandparent via disjunctive parent(Parent, Child) helper.",
        "target_pred": "grandparent/2",
        "helpers": [
            {
                "name": "parent",
                "arity": 2,
                "relational_name": "parent_child",
                "lexical_name": "parent",
                "arg_types": ["person", "person"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
parent(Parent, Child) :- mother(Parent, Child).
parent(Parent, Child) :- father(Parent, Child).
grandparent(Grandparent, Grandchild) :- parent(Grandparent, Parent), parent(Parent, Grandchild).
""",
        "bk": """
mother(ann, amy). mother(amy, amelia). mother(linda, gavin).
father(steve, amy). father(gavin, amelia). father(andy, bob). father(steve, andy).
""",
        "bias": """
head_pred(grandparent,2).
body_pred(mother,2).
body_pred(father,2).
type(grandparent,(person,person)).
type(mother,(person,person)).
type(father,(person,person)).
""",
        "pos_exs": ["grandparent(ann, amelia)", "grandparent(steve, bob)", "grandparent(linda, amelia)"],
        "neg_exs": ["grandparent(ann, amy)", "grandparent(amelia, ann)", "grandparent(amy, bob)"],
    },
    {
        "id": "kinship_02_ancestor",
        "domain": "kinship",
        "description": "Recursive ancestor via parent_child(Parent, Child) helper.",
        "target_pred": "ancestor/2",
        "helpers": [
            {
                "name": "parent_child",
                "arity": 2,
                "relational_name": "parent_child",
                "lexical_name": "parent",
                "arg_types": ["person", "person"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
parent_child(Parent, Child) :- mother(Parent, Child).
parent_child(Parent, Child) :- father(Parent, Child).
ancestor(Ancestor, Descendant) :- parent_child(Ancestor, Descendant).
ancestor(Ancestor, Descendant) :- parent_child(Ancestor, Intermediate), ancestor(Intermediate, Descendant).
""",
        "bk": """
mother(ann, amy). mother(amy, amelia). mother(amelia, emma).
father(steve, amy). father(andy, bob). father(steve, andy).
""",
        "bias": """
head_pred(ancestor,2).
body_pred(mother,2).
body_pred(father,2).
type(ancestor,(person,person)).
type(mother,(person,person)).
type(father,(person,person)).
""",
        "pos_exs": ["ancestor(ann, amy)", "ancestor(ann, amelia)", "ancestor(ann, emma)", "ancestor(steve, bob)"],
        "neg_exs": ["ancestor(emma, ann)", "ancestor(amy, bob)", "ancestor(ann, ann)"],
    },
    {
        "id": "kinship_03_descendant",
        "domain": "kinship",
        "description": "Descendant via reversed child_parent(Child, Parent) helper.",
        "target_pred": "descendant/2",
        "helpers": [
            {
                "name": "child_parent",
                "arity": 2,
                "relational_name": "child_parent",
                "lexical_name": "child_of",
                "arg_types": ["person", "person"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
child_parent(Child, Parent) :- mother(Parent, Child).
child_parent(Child, Parent) :- father(Parent, Child).
descendant(Descendant, Ancestor) :- child_parent(Descendant, Ancestor).
descendant(Descendant, Ancestor) :- child_parent(Descendant, Parent), descendant(Parent, Ancestor).
""",
        "bk": """
mother(ann, amy). mother(amy, amelia). mother(amelia, emma).
father(steve, amy). father(steve, andy). father(andy, bob).
""",
        "bias": """
head_pred(descendant,2).
body_pred(mother,2).
body_pred(father,2).
type(descendant,(person,person)).
type(mother,(person,person)).
type(father,(person,person)).
""",
        "pos_exs": ["descendant(amy, ann)", "descendant(emma, ann)", "descendant(bob, steve)"],
        "neg_exs": ["descendant(ann, emma)", "descendant(steve, bob)", "descendant(amy, bob)"],
    },
    {
        "id": "kinship_04_cousin",
        "domain": "kinship",
        "description": "First cousin via shared-parent sibling helper and parent helper (2 helpers).",
        "target_pred": "cousin/2",
        "helpers": [
            {
                "name": "parent",
                "arity": 2,
                "relational_name": "parent_child",
                "lexical_name": "parent",
                "arg_types": ["person", "person"],
                "is_asymmetric_binary": True,
            },
            {
                "name": "sibling",
                "arity": 2,
                "relational_name": "sibling_pair",
                "lexical_name": "sibling",
                "arg_types": ["person", "person"],
                "is_asymmetric_binary": False,
            },
        ],
        "gold_program": """
parent(Parent, Child) :- mother(Parent, Child).
parent(Parent, Child) :- father(Parent, Child).
sibling(Person1, Person2) :- parent(Parent, Person1), parent(Parent, Person2), Person1 \\= Person2.
cousin(Person1, Person2) :- parent(Parent1, Person1), parent(Parent2, Person2), sibling(Parent1, Parent2).
""",
        "bk": """
mother(ann, amy). mother(ann, andy). mother(amy, amelia).
father(andy, bob). father(steve, amy). father(steve, andy).
mother(linda, gavin). father(gavin, amelia).
""",
        "bias": """
head_pred(cousin,2).
body_pred(mother,2).
body_pred(father,2).
type(cousin,(person,person)).
type(mother,(person,person)).
type(father,(person,person)).
""",
        "pos_exs": ["cousin(amelia, bob)", "cousin(bob, amelia)"],
        "neg_exs": ["cousin(amy, andy)", "cousin(amelia, amelia)", "cousin(ann, amelia)"],
    },
    {
        "id": "kinship_05_aunt_uncle",
        "domain": "kinship",
        "description": "Aunt or uncle via sibling and parent helpers.",
        "target_pred": "aunt_or_uncle/2",
        "helpers": [
            {
                "name": "sibling",
                "arity": 2,
                "relational_name": "sibling_pair",
                "lexical_name": "sibling",
                "arg_types": ["person", "person"],
                "is_asymmetric_binary": False,
            },
            {
                "name": "parent",
                "arity": 2,
                "relational_name": "parent_child",
                "lexical_name": "parent",
                "arg_types": ["person", "person"],
                "is_asymmetric_binary": True,
            },
        ],
        "gold_program": """
sibling(Person1, Person2) :- brother(Person1, Person2).
sibling(Person1, Person2) :- sister(Person1, Person2).
parent(Parent, Child) :- mother(Parent, Child).
parent(Parent, Child) :- father(Parent, Child).
aunt_or_uncle(AuntUncle, Nibling) :- sibling(AuntUncle, Parent), parent(Parent, Nibling).
""",
        "bk": """
sister(amy, andy). brother(andy, amy).
mother(amy, amelia). father(andy, bob).
""",
        "bias": """
head_pred(aunt_or_uncle,2).
body_pred(brother,2).
body_pred(sister,2).
body_pred(mother,2).
body_pred(father,2).
type(aunt_or_uncle,(person,person)).
type(brother,(person,person)).
type(sister,(person,person)).
type(mother,(person,person)).
type(father,(person,person)).
""",
        "pos_exs": ["aunt_or_uncle(amy, bob)", "aunt_or_uncle(andy, amelia)"],
        "neg_exs": ["aunt_or_uncle(amy, amelia)", "aunt_or_uncle(bob, amy)", "aunt_or_uncle(amy, andy)"],
    },
    {
        "id": "kinship_06_parent_in_law",
        "domain": "kinship",
        "description": "Parent-in-law via symmetric spouse helper and parent helper.",
        "target_pred": "parent_in_law/2",
        "helpers": [
            {
                "name": "spouse",
                "arity": 2,
                "relational_name": "spouse_pair",
                "lexical_name": "spouse",
                "arg_types": ["person", "person"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
spouse(Person1, Person2) :- married(Person1, Person2).
spouse(Person1, Person2) :- married(Person2, Person1).
parent_in_law(ParentInLaw, ChildInLaw) :- parent(ParentInLaw, Partner), spouse(Partner, ChildInLaw).
""",
        "bk": """
parent(ann, amy). parent(linda, gavin).
married(amy, gavin). married(bob, clara). parent(andy, bob).
""",
        "bias": """
head_pred(parent_in_law,2).
body_pred(parent,2).
body_pred(married,2).
type(parent_in_law,(person,person)).
type(parent,(person,person)).
type(married,(person,person)).
""",
        "pos_exs": ["parent_in_law(ann, gavin)", "parent_in_law(linda, amy)", "parent_in_law(andy, clara)"],
        "neg_exs": ["parent_in_law(ann, amy)", "parent_in_law(gavin, ann)", "parent_in_law(clara, andy)"],
    },
    {
        "id": "kinship_07_oldest_generation",
        "domain": "kinship",
        "description": "Root ancestor (person with children but no recorded parents) using singleton has_parent/1.",
        "target_pred": "founder/1",
        "helpers": [
            {
                "name": "has_parent",
                "arity": 1,
                "relational_name": "child_with_parent",
                "lexical_name": "has_parent",
                "arg_types": ["person"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
has_parent(Child) :- parent(_, Child).
founder(Person) :- parent(Person, _), \\+ has_parent(Person).
""",
        "bk": """
parent(ann, amy). parent(amy, amelia). parent(steve, amy). parent(linda, gavin).
""",
        "bias": """
head_pred(founder,1).
body_pred(parent,2).
type(founder,(person,)).
type(parent,(person,person)).
""",
        "pos_exs": ["founder(ann)", "founder(steve)", "founder(linda)"],
        "neg_exs": ["founder(amy)", "founder(amelia)", "founder(gavin)"],
    },
    {
        "id": "kinship_08_maternal_line",
        "domain": "kinship",
        "description": "Grandmother via female_parent helper filtering parent by female/1.",
        "target_pred": "grandmother/2",
        "helpers": [
            {
                "name": "female_parent",
                "arity": 2,
                "relational_name": "mother_child",
                "lexical_name": "female_parent",
                "arg_types": ["person", "person"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
female_parent(Mother, Child) :- parent(Mother, Child), female(Mother).
grandmother(Grandmother, Grandchild) :- female_parent(Grandmother, Parent), parent(Parent, Grandchild).
""",
        "bk": """
parent(ann, amy). parent(steve, amy). parent(amy, amelia). parent(linda, gavin). parent(gavin, amelia).
female(ann). female(amy). female(amelia). female(linda).
male(steve). male(gavin).
""",
        "bias": """
head_pred(grandmother,2).
body_pred(parent,2).
body_pred(female,1).
type(grandmother,(person,person)).
type(parent,(person,person)).
type(female,(person,)).
""",
        "pos_exs": ["grandmother(ann, amelia)", "grandmother(linda, amelia)"],
        "neg_exs": ["grandmother(steve, amelia)", "grandmother(ann, amy)", "grandmother(amelia, ann)"],
    },
    # -------------------------------------------------------------------------
    # DOMAIN 2: GRAPHS & TREES (8 programs)
    # -------------------------------------------------------------------------
    {
        "id": "graph_01_transit_reachable",
        "domain": "graphs",
        "description": "City reachability over direct road or rail link helper.",
        "target_pred": "reachable/2",
        "helpers": [
            {
                "name": "direct_link",
                "arity": 2,
                "relational_name": "origin_destination",
                "lexical_name": "direct_link",
                "arg_types": ["city", "city"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
direct_link(Origin, Destination) :- road(Origin, Destination).
direct_link(Origin, Destination) :- rail(Origin, Destination).
reachable(Start, End) :- direct_link(Start, End).
reachable(Start, End) :- direct_link(Start, Mid), reachable(Mid, End).
""",
        "bk": """
road(london, oxford). road(oxford, bristol).
rail(bristol, cardiff). rail(london, cambridge).
""",
        "bias": """
head_pred(reachable,2).
body_pred(road,2).
body_pred(rail,2).
type(reachable,(city,city)).
type(road,(city,city)).
type(rail,(city,city)).
""",
        "pos_exs": ["reachable(london, oxford)", "reachable(london, cardiff)", "reachable(london, cambridge)"],
        "neg_exs": ["reachable(cardiff, london)", "reachable(cambridge, oxford)", "reachable(oxford, london)"],
    },
    {
        "id": "graph_02_undirected_two_hop",
        "domain": "graphs",
        "description": "Undirected two-hop walk using symmetric adjacent helper over directed edges.",
        "target_pred": "two_hop_neighbors/2",
        "helpers": [
            {
                "name": "adjacent",
                "arity": 2,
                "relational_name": "node_neighbor",
                "lexical_name": "adjacent",
                "arg_types": ["node", "node"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
adjacent(Node1, Node2) :- edge(Node1, Node2).
adjacent(Node1, Node2) :- edge(Node2, Node1).
two_hop_neighbors(Start, Target) :- adjacent(Start, Bridge), adjacent(Bridge, Target), Start \\= Target.
""",
        "bk": """
edge(a, b). edge(c, b). edge(c, d). edge(e, f).
""",
        "bias": """
head_pred(two_hop_neighbors,2).
body_pred(edge,2).
type(two_hop_neighbors,(node,node)).
type(edge,(node,node)).
""",
        "pos_exs": ["two_hop_neighbors(a, c)", "two_hop_neighbors(b, d)", "two_hop_neighbors(c, a)"],
        "neg_exs": ["two_hop_neighbors(a, b)", "two_hop_neighbors(a, a)", "two_hop_neighbors(a, e)"],
    },
    {
        "id": "graph_03_four_hop",
        "domain": "graphs",
        "description": "Four-hop path via conjunctive two_hop_path macro helper.",
        "target_pred": "four_hop_path/2",
        "helpers": [
            {
                "name": "two_hop_path",
                "arity": 2,
                "relational_name": "source_two_hop_target",
                "lexical_name": "two_hop_path",
                "arg_types": ["node", "node"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
two_hop_path(Source, Target) :- edge(Source, Middle), edge(Middle, Target).
four_hop_path(Start, End) :- two_hop_path(Start, Midpoint), two_hop_path(Midpoint, End).
""",
        "bk": """
edge(n1, n2). edge(n2, n3). edge(n3, n4). edge(n4, n5). edge(n5, n6).
""",
        "bias": """
head_pred(four_hop_path,2).
body_pred(edge,2).
type(four_hop_path,(node,node)).
type(edge,(node,node)).
""",
        "pos_exs": ["four_hop_path(n1, n5)", "four_hop_path(n2, n6)"],
        "neg_exs": ["four_hop_path(n1, n3)", "four_hop_path(n1, n4)", "four_hop_path(n5, n1)"],
    },
    {
        "id": "graph_04_triangle_edge",
        "domain": "graphs",
        "description": "Nodes sharing a directed common neighbor via out_neighbor / two_step check.",
        "target_pred": "in_triangle/3",
        "helpers": [
            {
                "name": "connected_pair",
                "arity": 2,
                "relational_name": "node_connected_node",
                "lexical_name": "connected_pair",
                "arg_types": ["node", "node"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
connected_pair(NodeA, NodeB) :- edge(NodeA, NodeB).
connected_pair(NodeA, NodeB) :- edge(NodeB, NodeA).
in_triangle(First, Second, Third) :- connected_pair(First, Second), connected_pair(Second, Third), connected_pair(Third, First), First \\= Second, Second \\= Third, First \\= Third.
""",
        "bk": """
edge(a, b). edge(b, c). edge(a, c). edge(c, d). edge(d, e).
""",
        "bias": """
head_pred(in_triangle,3).
body_pred(edge,2).
type(in_triangle,(node,node,node)).
type(edge,(node,node)).
""",
        "pos_exs": ["in_triangle(a, b, c)", "in_triangle(c, a, b)"],
        "neg_exs": ["in_triangle(b, c, d)", "in_triangle(c, d, e)", "in_triangle(a, a, b)"],
    },
    {
        "id": "graph_05_primary_colored_edge",
        "domain": "graphs",
        "description": "Edge connecting two primary-colored nodes via unary primary_color/1 helper.",
        "target_pred": "primary_edge/2",
        "helpers": [
            {
                "name": "primary_colored",
                "arity": 1,
                "relational_name": "primary_node",
                "lexical_name": "primary_colored",
                "arg_types": ["node"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
primary_colored(Node) :- red(Node).
primary_colored(Node) :- blue(Node).
primary_colored(Node) :- yellow(Node).
primary_edge(Source, Target) :- edge(Source, Target), primary_colored(Source), primary_colored(Target).
""",
        "bk": """
edge(v1, v2). edge(v2, v3). edge(v3, v4). edge(v1, v4).
red(v1). blue(v2). green(v3). yellow(v4).
""",
        "bias": """
head_pred(primary_edge,2).
body_pred(edge,2).
body_pred(red,1).
body_pred(blue,1).
body_pred(yellow,1).
body_pred(green,1).
type(primary_edge,(node,node)).
type(edge,(node,node)).
type(red,(node,)).
type(blue,(node,)).
type(yellow,(node,)).
type(green,(node,)).
""",
        "pos_exs": ["primary_edge(v1, v2)", "primary_edge(v1, v4)"],
        "neg_exs": ["primary_edge(v2, v3)", "primary_edge(v3, v4)", "primary_edge(v2, v1)"],
    },
    {
        "id": "graph_06_dag_dependency",
        "domain": "graphs",
        "description": "Transitive software dependency over direct runtime/build dependency helper.",
        "target_pred": "transitive_dep/2",
        "helpers": [
            {
                "name": "direct_dep",
                "arity": 2,
                "relational_name": "package_dependency",
                "lexical_name": "direct_dep",
                "arg_types": ["package", "package"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
direct_dep(Package, Dep) :- runtime_dep(Package, Dep).
direct_dep(Package, Dep) :- build_dep(Package, Dep).
transitive_dep(Package, Dep) :- direct_dep(Package, Dep).
transitive_dep(Package, Dep) :- direct_dep(Package, MidPkg), transitive_dep(MidPkg, Dep).
""",
        "bk": """
runtime_dep(app, web). runtime_dep(web, http).
build_dep(web, bundler). build_dep(bundler, parser).
""",
        "bias": """
head_pred(transitive_dep,2).
body_pred(runtime_dep,2).
body_pred(build_dep,2).
type(transitive_dep,(package,package)).
type(runtime_dep,(package,package)).
type(build_dep,(package,package)).
""",
        "pos_exs": ["transitive_dep(app, http)", "transitive_dep(app, parser)", "transitive_dep(web, parser)"],
        "neg_exs": ["transitive_dep(http, app)", "transitive_dep(parser, bundler)", "transitive_dep(http, bundler)"],
    },
    {
        "id": "graph_07_tree_leaf_ancestor",
        "domain": "graphs",
        "description": "Node above a leaf in a tree using leaf_node/1 (negation + singleton) helper.",
        "target_pred": "has_leaf_child/1",
        "helpers": [
            {
                "name": "leaf_node",
                "arity": 1,
                "relational_name": "leaf_node",
                "lexical_name": "is_leaf",
                "arg_types": ["node"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
leaf_node(Node) :- tree_node(Node), \\+ tree_child(Node, _).
has_leaf_child(Parent) :- tree_child(Parent, Child), leaf_node(Child).
""",
        "bk": """
tree_node(root). tree_node(left). tree_node(right). tree_node(ll). tree_node(lr).
tree_child(root, left). tree_child(root, right). tree_child(left, ll). tree_child(left, lr).
""",
        "bias": """
head_pred(has_leaf_child,1).
body_pred(tree_node,1).
body_pred(tree_child,2).
type(has_leaf_child,(node,)).
type(tree_node,(node,)).
type(tree_child,(node,node)).
""",
        "pos_exs": ["has_leaf_child(root)", "has_leaf_child(left)"],
        "neg_exs": ["has_leaf_child(right)", "has_leaf_child(ll)", "has_leaf_child(lr)"],
    },
    {
        "id": "graph_08_cheap_two_hop",
        "domain": "graphs",
        "description": "Two-hop cheap flight route via cheap_flight(Origin, Dest) threshold helper.",
        "target_pred": "cheap_connection/2",
        "helpers": [
            {
                "name": "cheap_flight",
                "arity": 2,
                "relational_name": "origin_cheap_dest",
                "lexical_name": "cheap_flight",
                "arg_types": ["airport", "airport"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
cheap_flight(Origin, Dest) :- flight_cost(Origin, Dest, Cost), Cost =< 200.
cheap_connection(Origin, FinalDest) :- cheap_flight(Origin, Layover), cheap_flight(Layover, FinalDest).
""",
        "bk": """
flight_cost(lhr, ams, 120). flight_cost(ams, ber, 150).
flight_cost(lhr, cdg, 110). flight_cost(cdg, jfk, 450).
flight_cost(man, dub, 80). flight_cost(dub, edi, 90).
""",
        "bias": """
head_pred(cheap_connection,2).
body_pred(flight_cost,3).
type(cheap_connection,(airport,airport)).
type(flight_cost,(airport,airport,cost)).
""",
        "pos_exs": ["cheap_connection(lhr, ber)", "cheap_connection(man, edi)"],
        "neg_exs": ["cheap_connection(lhr, jfk)", "cheap_connection(ber, lhr)", "cheap_connection(lhr, ams)"],
    },
    # -------------------------------------------------------------------------
    # DOMAIN 3: RELATIONAL DB / COMMERCE / ACCESS CONTROL (8 programs)
    # -------------------------------------------------------------------------
    {
        "id": "db_01_trade_chain_ternary",
        "domain": "relational_db",
        "description": "Two-step item transfer via ternary transfer(FromPerson, ToPerson, Item) helper.",
        "target_pred": "transferred_twice/3",
        "helpers": [
            {
                "name": "transferred_item",
                "arity": 3,
                "relational_name": "sender_receiver_item",
                "lexical_name": "transfer",
                "arg_types": ["person", "person", "item"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
transferred_item(Sender, Receiver, Item) :- sold(Sender, Receiver, Item).
transferred_item(Sender, Receiver, Item) :- gifted(Sender, Receiver, Item).
transferred_twice(OriginalOwner, FinalOwner, Item) :- transferred_item(OriginalOwner, MiddleOwner, Item), transferred_item(MiddleOwner, FinalOwner, Item).
""",
        "bk": """
sold(alice, bob, guitar). gifted(bob, carol, guitar).
gifted(dave, eve, watch). sold(eve, frank, watch).
sold(alice, dave, book).
""",
        "bias": """
head_pred(transferred_twice,3).
body_pred(sold,3).
body_pred(gifted,3).
type(transferred_twice,(person,person,item)).
type(sold,(person,person,item)).
type(gifted,(person,person,item)).
""",
        "pos_exs": ["transferred_twice(alice, carol, guitar)", "transferred_twice(dave, frank, watch)"],
        "neg_exs": ["transferred_twice(carol, alice, guitar)", "transferred_twice(alice, bob, guitar)", "transferred_twice(alice, carol, watch)"],
    },
    {
        "id": "db_02_vendor_sourcing",
        "domain": "relational_db",
        "description": "Client sourcing item via approved_vendor and supplies helpers (2 multi-type helpers).",
        "target_pred": "can_source/2",
        "helpers": [
            {
                "name": "approved_vendor",
                "arity": 2,
                "relational_name": "client_vendor",
                "lexical_name": "approved_vendor",
                "arg_types": ["client", "vendor"],
                "is_asymmetric_binary": True,
            },
            {
                "name": "supplies_item",
                "arity": 2,
                "relational_name": "vendor_item",
                "lexical_name": "supplies",
                "arg_types": ["vendor", "item"],
                "is_asymmetric_binary": True,
            },
        ],
        "gold_program": """
approved_vendor(Client, Vendor) :- primary_vendor(Client, Vendor).
approved_vendor(Client, Vendor) :- backup_vendor(Client, Vendor).
supplies_item(Vendor, Item) :- manufactures(Vendor, Item).
supplies_item(Vendor, Item) :- distributes(Vendor, Item).
can_source(Client, Item) :- approved_vendor(Client, Vendor), supplies_item(Vendor, Item).
""",
        "bk": """
primary_vendor(acme, alpha). backup_vendor(acme, beta). primary_vendor(globex, gamma).
manufactures(alpha, bolt). distributes(beta, washer). manufactures(gamma, gear).
""",
        "bias": """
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
        "pos_exs": ["can_source(acme, bolt)", "can_source(acme, washer)", "can_source(globex, gear)"],
        "neg_exs": ["can_source(acme, gear)", "can_source(globex, bolt)", "can_source(globex, washer)"],
    },
    {
        "id": "db_03_rbac_access",
        "domain": "relational_db",
        "description": "RBAC user access via effective_role and role_permission helpers.",
        "target_pred": "can_access/2",
        "helpers": [
            {
                "name": "user_role",
                "arity": 2,
                "relational_name": "user_role",
                "lexical_name": "has_role",
                "arg_types": ["user", "role"],
                "is_asymmetric_binary": True,
            },
            {
                "name": "role_permits",
                "arity": 2,
                "relational_name": "role_resource",
                "lexical_name": "permits",
                "arg_types": ["role", "resource"],
                "is_asymmetric_binary": True,
            },
        ],
        "gold_program": """
user_role(User, Role) :- direct_role(User, Role).
user_role(User, Role) :- delegated_role(User, Role).
role_permits(Role, Resource) :- read_perm(Role, Resource).
role_permits(Role, Resource) :- write_perm(Role, Resource).
can_access(User, Resource) :- user_role(User, Role), role_permits(Role, Resource).
""",
        "bk": """
direct_role(alice, dev). delegated_role(bob, qa). direct_role(carol, ops).
read_perm(dev, repo_a). write_perm(dev, repo_b). read_perm(qa, staging). write_perm(ops, prod).
""",
        "bias": """
head_pred(can_access,2).
body_pred(direct_role,2).
body_pred(delegated_role,2).
body_pred(read_perm,2).
body_pred(write_perm,2).
type(can_access,(user,resource)).
type(direct_role,(user,role)).
type(delegated_role,(user,role)).
type(read_perm,(role,resource)).
type(write_perm,(role,resource)).
""",
        "pos_exs": ["can_access(alice, repo_a)", "can_access(alice, repo_b)", "can_access(bob, staging)", "can_access(carol, prod)"],
        "neg_exs": ["can_access(alice, prod)", "can_access(bob, repo_a)", "can_access(carol, staging)"],
    },
    {
        "id": "db_04_manager_chain",
        "domain": "relational_db",
        "description": "Senior manager reporting chain via direct_manager(Employee, Manager) helper.",
        "target_pred": "reports_to/2",
        "helpers": [
            {
                "name": "direct_manager",
                "arity": 2,
                "relational_name": "employee_manager",
                "lexical_name": "direct_manager",
                "arg_types": ["employee", "employee"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
direct_manager(Employee, Manager) :- team_lead(Manager, Employee).
direct_manager(Employee, Manager) :- dept_head(Manager, Employee).
reports_to(Employee, Boss) :- direct_manager(Employee, Boss).
reports_to(Employee, Boss) :- direct_manager(Employee, Lead), reports_to(Lead, Boss).
""",
        "bk": """
team_lead(bob, alice). dept_head(carol, bob). dept_head(dave, carol).
""",
        "bias": """
head_pred(reports_to,2).
body_pred(team_lead,2).
body_pred(dept_head,2).
type(reports_to,(employee,employee)).
type(team_lead,(employee,employee)).
type(dept_head,(employee,employee)).
""",
        "pos_exs": ["reports_to(alice, bob)", "reports_to(alice, carol)", "reports_to(alice, dave)", "reports_to(bob, dave)"],
        "neg_exs": ["reports_to(dave, alice)", "reports_to(bob, alice)", "reports_to(carol, bob)"],
    },
    {
        "id": "db_05_course_eligible",
        "domain": "relational_db",
        "description": "Student eligibility for course via passed_course(Student, Course) grade threshold helper.",
        "target_pred": "eligible_for_course/2",
        "helpers": [
            {
                "name": "passed_course",
                "arity": 2,
                "relational_name": "student_passed_course",
                "lexical_name": "passed",
                "arg_types": ["student", "course"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
passed_course(Student, Course) :- grade(Student, Course, Score), Score >= 50.
eligible_for_course(Student, Course) :- prereq(Prereq, Course), passed_course(Student, Prereq), \\+ passed_course(Student, Course).
""",
        "bk": """
prereq(cs101, cs201). prereq(cs201, cs301).
grade(alice, cs101, 85). grade(bob, cs101, 40).
grade(carol, cs101, 75). grade(carol, cs201, 90).
""",
        "bias": """
head_pred(eligible_for_course,2).
body_pred(prereq,2).
body_pred(grade,3).
type(eligible_for_course,(student,course)).
type(prereq,(course,course)).
type(grade,(student,course,score)).
""",
        "pos_exs": ["eligible_for_course(alice, cs201)", "eligible_for_course(carol, cs301)"],
        "neg_exs": ["eligible_for_course(bob, cs201)", "eligible_for_course(carol, cs201)", "eligible_for_course(alice, cs301)"],
    },
    {
        "id": "db_06_coi_reviewer",
        "domain": "relational_db",
        "description": "Paper reviewer conflict of interest via close_tie(Researcher, Researcher) helper.",
        "target_pred": "has_conflict/2",
        "helpers": [
            {
                "name": "close_tie",
                "arity": 2,
                "relational_name": "researcher_collaborator",
                "lexical_name": "close_tie",
                "arg_types": ["researcher", "researcher"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
close_tie(PersonA, PersonB) :- coauthor(PersonA, PersonB).
close_tie(PersonA, PersonB) :- coauthor(PersonB, PersonA).
close_tie(PersonA, PersonB) :- advisor(PersonA, PersonB).
close_tie(PersonA, PersonB) :- advisor(PersonB, PersonA).
has_conflict(Reviewer, Paper) :- authored(Author, Paper), close_tie(Reviewer, Author).
""",
        "bk": """
authored(r1, p1). authored(r4, p2).
coauthor(r1, r2). advisor(r3, r1). coauthor(r4, r5).
""",
        "bias": """
head_pred(has_conflict,2).
body_pred(authored,2).
body_pred(coauthor,2).
body_pred(advisor,2).
type(has_conflict,(researcher,paper)).
type(authored,(researcher,paper)).
type(coauthor,(researcher,researcher)).
type(advisor,(researcher,researcher)).
""",
        "pos_exs": ["has_conflict(r2, p1)", "has_conflict(r3, p1)", "has_conflict(r5, p2)"],
        "neg_exs": ["has_conflict(r4, p1)", "has_conflict(r2, p2)", "has_conflict(r3, p2)"],
    },
    {
        "id": "db_07_vip_order",
        "domain": "relational_db",
        "description": "VIP customer detection via luxury_item_order(Customer, Order) conjunctive helper.",
        "target_pred": "vip_customer/1",
        "helpers": [
            {
                "name": "high_value_order",
                "arity": 2,
                "relational_name": "customer_high_value_order",
                "lexical_name": "high_value_order",
                "arg_types": ["customer", "order"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
high_value_order(Customer, Order) :- placed_order(Customer, Order), order_item(Order, Item), expensive(Item).
vip_customer(Customer) :- verified(Customer), high_value_order(Customer, Order1), high_value_order(Customer, Order2), Order1 \\= Order2.
""",
        "bk": """
verified(alice). verified(bob).
placed_order(alice, o1). placed_order(alice, o2).
placed_order(bob, o3).
placed_order(carol, o4). placed_order(carol, o5).
order_item(o1, laptop). order_item(o2, camera). order_item(o3, laptop).
order_item(o4, laptop). order_item(o5, camera).
expensive(laptop). expensive(camera).
""",
        "bias": """
head_pred(vip_customer,1).
body_pred(verified,1).
body_pred(placed_order,2).
body_pred(order_item,2).
body_pred(expensive,1).
type(vip_customer,(customer,)).
type(verified,(customer,)).
type(placed_order,(customer,order)).
type(order_item,(order,item)).
type(expensive,(item,)).
""",
        "pos_exs": ["vip_customer(alice)"],
        "neg_exs": ["vip_customer(bob)", "vip_customer(carol)"],
    },
    {
        "id": "db_08_book_overdue",
        "domain": "relational_db",
        "description": "Library member with overdue item via overdue_loan(Member, Book) helper.",
        "target_pred": "blocked_member/1",
        "helpers": [
            {
                "name": "overdue_loan",
                "arity": 2,
                "relational_name": "member_overdue_book",
                "lexical_name": "overdue_loan",
                "arg_types": ["member", "book"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
overdue_loan(Member, Book) :- borrowed(Member, Book, Days), Days > 14, \\+ returned(Member, Book).
blocked_member(Member) :- overdue_loan(Member, _).
""",
        "bk": """
borrowed(alice, b1, 20). borrowed(bob, b2, 10).
borrowed(carol, b3, 30). returned(carol, b3).
borrowed(dave, b4, 18).
""",
        "bias": """
head_pred(blocked_member,1).
body_pred(borrowed,3).
body_pred(returned,2).
type(blocked_member,(member,)).
type(borrowed,(member,book,days)).
type(returned,(member,book)).
""",
        "pos_exs": ["blocked_member(alice)", "blocked_member(dave)"],
        "neg_exs": ["blocked_member(bob)", "blocked_member(carol)"],
    },
    # -------------------------------------------------------------------------
    # DOMAIN 4: LISTS & FUNCTIONAL PROLOG IDIOMS (10 programs)
    # -------------------------------------------------------------------------
    {
        "id": "list_01_reverse_acc",
        "domain": "lists",
        "description": "Classic tail-recursive list reversal via reverse_acc(List, Acc, Reversed) helper.",
        "target_pred": "list_reversed/2",
        "helpers": [
            {
                "name": "reverse_acc",
                "arity": 3,
                "relational_name": "list_acc_reversed",
                "lexical_name": "reverse_acc",
                "arg_types": ["list", "list", "list"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
reverse_acc([], Acc, Acc).
reverse_acc([Elem|Elems], Acc, Reversed) :- reverse_acc(Elems, [Elem|Acc], Reversed).
list_reversed(List, Reversed) :- reverse_acc(List, [], Reversed).
""",
        "bk": "",
        "bias": """
head_pred(list_reversed,2).
type(list_reversed,(list,list)).
direction(list_reversed,(in,out)).
""",
        "pos_exs": ["list_reversed([a,b,c], [c,b,a])", "list_reversed([], [])", "list_reversed([1,2], [2,1])"],
        "neg_exs": ["list_reversed([a,b,c], [a,b,c])", "list_reversed([1,2], [1,2])"],
    },
    {
        "id": "list_02_palindrome",
        "domain": "lists",
        "description": "Palindrome list check via list_reverse helper.",
        "target_pred": "palindrome/1",
        "helpers": [
            {
                "name": "rev_acc",
                "arity": 3,
                "relational_name": "list_acc_reversed",
                "lexical_name": "rev_acc",
                "arg_types": ["list", "list", "list"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
rev_acc([], Reversed, Reversed).
rev_acc([Head|Tail], Acc, Reversed) :- rev_acc(Tail, [Head|Acc], Reversed).
palindrome(List) :- rev_acc(List, [], List).
""",
        "bk": "",
        "bias": """
head_pred(palindrome,1).
type(palindrome,(list,)).
""",
        "pos_exs": ["palindrome([a,b,a])", "palindrome([1,2,2,1])", "palindrome([])"],
        "neg_exs": ["palindrome([a,b,c])", "palindrome([1,2])"],
    },
    {
        "id": "list_03_drop4",
        "domain": "lists",
        "description": "Drop 4 elements from a list via drop_two(List, Rest) helper.",
        "target_pred": "drop_four/2",
        "helpers": [
            {
                "name": "drop_two",
                "arity": 2,
                "relational_name": "list_after_drop_two",
                "lexical_name": "drop_two",
                "arg_types": ["list", "list"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
drop_two([_,_|Tail], Tail).
drop_four(List, Rest) :- drop_two(List, MidList), drop_two(MidList, Rest).
""",
        "bk": "",
        "bias": """
head_pred(drop_four,2).
type(drop_four,(list,list)).
""",
        "pos_exs": ["drop_four([a,b,c,d,e], [e])", "drop_four([1,2,3,4], [])"],
        "neg_exs": ["drop_four([a,b,c], [])", "drop_four([a,b,c,d,e], [d,e])"],
    },
    {
        "id": "list_04_sum_acc",
        "domain": "lists",
        "description": "Sum of list elements via tail-recursive sum_acc(Nums, Acc, Total) helper.",
        "target_pred": "list_sum/2",
        "helpers": [
            {
                "name": "sum_acc",
                "arity": 3,
                "relational_name": "nums_acc_total",
                "lexical_name": "sum_acc",
                "arg_types": ["list", "int", "int"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
sum_acc([], Total, Total).
sum_acc([Num|Nums], Acc, Total) :- NextAcc is Acc + Num, sum_acc(Nums, NextAcc, Total).
list_sum(Nums, Total) :- sum_acc(Nums, 0, Total).
""",
        "bk": "",
        "bias": """
head_pred(list_sum,2).
type(list_sum,(list,int)).
direction(list_sum,(in,out)).
""",
        "pos_exs": ["list_sum([1,2,3,4], 10)", "list_sum([], 0)", "list_sum([5,5], 10)"],
        "neg_exs": ["list_sum([1,2,3], 7)", "list_sum([5], 0)"],
    },
    {
        "id": "list_05_max_element",
        "domain": "lists",
        "description": "Maximum element in non-empty list via max_acc(Nums, CurrentMax, Max) helper.",
        "target_pred": "list_max/2",
        "helpers": [
            {
                "name": "max_acc",
                "arity": 3,
                "relational_name": "nums_current_max",
                "lexical_name": "max_acc",
                "arg_types": ["list", "int", "int"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
max_acc([], Max, Max).
max_acc([Num|Nums], CurrentMax, Max) :- Num >= CurrentMax, max_acc(Nums, Num, Max).
max_acc([Num|Nums], CurrentMax, Max) :- Num < CurrentMax, max_acc(Nums, CurrentMax, Max).
list_max([First|Rest], Max) :- max_acc(Rest, First, Max).
""",
        "bk": "",
        "bias": """
head_pred(list_max,2).
type(list_max,(list,int)).
direction(list_max,(in,out)).
""",
        "pos_exs": ["list_max([3,1,9,4], 9)", "list_max([7], 7)", "list_max([2,8,5], 8)"],
        "neg_exs": ["list_max([3,1,9,4], 4)", "list_max([], 0)"],
    },
    {
        "id": "list_06_all_valid_elements",
        "domain": "lists",
        "description": "Check all list elements are vowels or digits via alnum_special(Elem) helper.",
        "target_pred": "all_special/1",
        "helpers": [
            {
                "name": "alnum_special",
                "arity": 1,
                "relational_name": "special_element",
                "lexical_name": "is_special",
                "arg_types": ["element"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
alnum_special(Elem) :- vowel(Elem).
alnum_special(Elem) :- digit(Elem).
all_special([]).
all_special([Elem|Elems]) :- alnum_special(Elem), all_special(Elems).
""",
        "bk": """
vowel(a). vowel(e). vowel(i). vowel(o). vowel(u).
digit(0). digit(1). digit(2). digit(3).
""",
        "bias": """
head_pred(all_special,1).
body_pred(vowel,1).
body_pred(digit,1).
type(all_special,(list,)).
type(vowel,(element,)).
type(digit,(element,)).
""",
        "pos_exs": ["all_special([a, 1, e, 2])", "all_special([])", "all_special([o, 0])"],
        "neg_exs": ["all_special([a, b, 1])", "all_special([x])"],
    },
    {
        "id": "list_07_filter_positive_even",
        "domain": "lists",
        "description": "Filter list keeping positive even numbers via pos_even(Num) helper.",
        "target_pred": "filter_pos_even/2",
        "helpers": [
            {
                "name": "pos_even",
                "arity": 1,
                "relational_name": "positive_even_int",
                "lexical_name": "pos_even",
                "arg_types": ["int"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
pos_even(Num) :- Num > 0, Rem is Num mod 2, Rem =:= 0.
filter_pos_even([], []).
filter_pos_even([Num|Nums], [Num|Filtered]) :- pos_even(Num), filter_pos_even(Nums, Filtered).
filter_pos_even([Num|Nums], Filtered) :- \\+ pos_even(Num), filter_pos_even(Nums, Filtered).
""",
        "bk": "",
        "bias": """
head_pred(filter_pos_even,2).
type(filter_pos_even,(list,list)).
direction(filter_pos_even,(in,out)).
""",
        "pos_exs": ["filter_pos_even([-2, 0, 1, 2, 3, 4], [2, 4])", "filter_pos_even([1, 3, 5], [])"],
        "neg_exs": ["filter_pos_even([-2, 0, 2, 4], [-2, 0, 2, 4])", "filter_pos_even([2, 3, 4], [2, 3, 4])"],
    },
    {
        "id": "list_08_insertion_sort",
        "domain": "lists",
        "description": "Insertion sort via insert_ordered(Elem, Sorted, Result) helper.",
        "target_pred": "insertion_sort/2",
        "helpers": [
            {
                "name": "insert_ordered",
                "arity": 3,
                "relational_name": "elem_sorted_result",
                "lexical_name": "insert_ordered",
                "arg_types": ["int", "list", "list"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
insert_ordered(Elem, [], [Elem]).
insert_ordered(Elem, [Head|Tail], [Elem, Head|Tail]) :- Elem =< Head.
insert_ordered(Elem, [Head|Tail], [Head|Inserted]) :- Elem > Head, insert_ordered(Elem, Tail, Inserted).
insertion_sort([], []).
insertion_sort([Elem|Elems], Sorted) :- insertion_sort(Elems, SortedTail), insert_ordered(Elem, SortedTail, Sorted).
""",
        "bk": "",
        "bias": """
head_pred(insertion_sort,2).
type(insertion_sort,(list,list)).
direction(insertion_sort,(in,out)).
""",
        "pos_exs": ["insertion_sort([3,1,4,2], [1,2,3,4])", "insertion_sort([], [])", "insertion_sort([2,2,1], [1,2,2])"],
        "neg_exs": ["insertion_sort([3,1,4,2], [3,1,4,2])", "insertion_sort([2,1], [2,1])"],
    },
    {
        "id": "list_09_list_length_acc",
        "domain": "lists",
        "description": "Tail-recursive list length via length_acc(List, Acc, Length) with singleton head.",
        "target_pred": "list_length/2",
        "helpers": [
            {
                "name": "length_acc",
                "arity": 3,
                "relational_name": "list_acc_length",
                "lexical_name": "length_acc",
                "arg_types": ["list", "int", "int"],
                "is_asymmetric_binary": False,
            }
        ],
        "gold_program": """
length_acc([], Length, Length).
length_acc([_|Tail], Acc, Length) :- NextAcc is Acc + 1, length_acc(Tail, NextAcc, Length).
list_length(List, Length) :- length_acc(List, 0, Length).
""",
        "bk": "",
        "bias": """
head_pred(list_length,2).
type(list_length,(list,int)).
direction(list_length,(in,out)).
""",
        "pos_exs": ["list_length([a,b,c], 3)", "list_length([], 0)", "list_length([x], 1)"],
        "neg_exs": ["list_length([a,b], 3)", "list_length([], 1)"],
    },
    {
        "id": "list_10_has_duplicate",
        "domain": "lists",
        "description": "Detect duplicate element in list via list_member(Elem, List) helper.",
        "target_pred": "has_duplicate/1",
        "helpers": [
            {
                "name": "list_member",
                "arity": 2,
                "relational_name": "elem_list",
                "lexical_name": "contains",
                "arg_types": ["element", "list"],
                "is_asymmetric_binary": True,
            }
        ],
        "gold_program": """
list_member(Elem, [Elem|_]).
list_member(Elem, [_|Tail]) :- list_member(Elem, Tail).
has_duplicate([Elem|Elems]) :- list_member(Elem, Elems).
has_duplicate([_|Elems]) :- has_duplicate(Elems).
""",
        "bk": "",
        "bias": """
head_pred(has_duplicate,1).
type(has_duplicate,(list,)).
""",
        "pos_exs": ["has_duplicate([a,b,a])", "has_duplicate([1,2,3,2])"],
        "neg_exs": ["has_duplicate([a,b,c])", "has_duplicate([1])", "has_duplicate([])"],
    },
]
