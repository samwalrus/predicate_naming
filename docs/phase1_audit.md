# Phase 1 Corpus & Audit Report

This document summarizes the completed Phase 1 benchmark corpora (**Benchmark A: `anonymized_gold`** and **Benchmark B: `popper_pi`**) and reports our qualitative and quantitative audit of real Popper-invented predicates to guide Phase 2–4 design.

---

## 1. Benchmark Overview

| Benchmark | File | Programs | Invented / Helper Predicates | Domains | Verified Argument-Swap Variants | Verification |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **Benchmark A (`anonymized_gold`)** | [dataset.json](../benchmarks/anonymized_gold/dataset.json) | 60 | 64 (14 unary, 39 binary, 11 ternary) | 11 | 31 | 100% SWI-Prolog TP/TN equivalence on gold, anonymized (`inv_k` + `A,B,C`), and swapped variants |
| **Benchmark B (`popper_pi`)** | [dataset.json](../benchmarks/popper_pi/dataset.json) | 26 (from 35 runs) | 27 (8 unary, 18 binary, 1 ternary) | 8 | 14 | Real Popper 5.0 outputs at 100% precision & 100% recall, active `inv_k` calls, SWI-Prolog extensions |

Both datasets conform to the unified schema in [schema.py](../src/predicate_naming/schema.py), capturing all four RQ2 signals for every invented predicate:
1. **Intension:** defining clauses (raw `V0, V1` and canonical `A, B, C`),
2. **Type/role metadata:** full `bias.pl` declarations (`type(...)`, `direction(...)`, `body_pred`),
3. **Pragmatic / call-site context:** calling clauses and full learned/anonymized program,
4. **Extension:** verified positive (and contrastive negative) ground tuples sampled in isolated SWI-Prolog (`sample_predicate_extensions` + trace-based `sample_extensions_from_examples`).

---

## 2. Benchmark A (`anonymized_gold`) Composition

Built reproducibly by [build_anonymized_gold.py](../scripts/build_anonymized_gold.py) from curated Prolog programs ([gold_specs_part1.py](../src/predicate_naming/gold_specs_part1.py), [gold_specs_part2.py](../src/predicate_naming/gold_specs_part2.py)):

- **Domain distribution (60 programs):** `lists` (10), `kinship` (8), `graphs` (8), `relational_db` (8), `games` (6), `numbers` (6), `strings` (6), `biomedical` (3), `knowledge_graph` (2), `trains` (2), `zendo` (1).
- **Variable naming ground truth:** **440** gold clause-variable labels across all clauses, including **15** anonymous singletons (`_`) expanded to positional variables during anonymization to test singleton rediscovery, plus classic Prolog pluralization pairs (`Elem`/`Elems`, `Num`/`Nums`, `Head`/`Tail`, `Acc`/`NextAcc`).
- **Dual naming targets (RQ3):** Every helper records both a **Triska-style relational role-compound name** (e.g., `parent_child`, `sender_receiver_item`, `list_acc_reversed`) and a **concise lexical/verb name** (e.g., `parent`, `transfer`, `reverse_acc`), alongside the original author identifier.
- **Argument-swap stress set:** **31** asymmetric binary helpers with pre-built, SWI-Prolog-verified `(A, B) -> (B, A)` swapped program variants.

---

## 3. Benchmark B (`popper_pi`) Empirical Audit

Generated via [generate_popper_pi_tasks.py](../scripts/generate_popper_pi_tasks.py) and executed in isolated Popper subprocesses via [collect_popper_pi.py](../scripts/collect_popper_pi.py) (full run log in [run_summary.json](../benchmarks/popper_pi/run_summary.json)).

### 3.1 Taxonomy of the 27 Real Popper-Invented Predicates

| Audit Category | Count | Share | Representative Examples |
| :--- | :---: | :---: | :--- |
| `coherent_reversed_binary` | 9 | 33.3% | `inv1(A,B) :- direct_role(B,A).` (`role_user/2`); `inv1(A,B) :- mother(B,A).` (`child_parent/2`) |
| `coherent_unary` | 4 | 14.8% | `inv1(A) :- vowel(A). inv1(A) :- digit(A).`; `inv1(A) :- roof_closed(A), short(A).` |
| `coherent_unary_hierarchical` | 2 | 7.4% | `inv2(A) :- high_value(B), item_in(A,B).` called by `inv1(A) :- inv2(B), ordered(A,B).` |
| `coherent_reversed_macro` | 2 | 7.4% | `inv1(A,B) :- edge(B,C), edge(C,A).` (`target_two_hop_source/2`) |
| `coherent_canonical_binary` | 2 | 7.4% | `inv1(A,B) :- road(A,B). inv1(A,B) :- rail(A,B).` |
| `coherent_canonical_macro` | 2 | 7.4% | `inv1(A,B) :- tail(A,C), tail(C,B).` (`drop2/2`); `inv1(A,B) :- move_up(C,B), move_right(A,C).` |
| `coherent_symmetric_binary` | 2 | 7.4% | `inv1(A,B) :- edge(A,B). inv1(A,B) :- edge(B,A).` (`adjacent/2`) |
| `coherent_reversed_ternary` | 1 | 3.7% | `inv1(A,B,C) :- sold(B,A,C). inv1(A,B,C) :- gifted(B,A,C).` (`receiver_sender_item/3`) |
| `borderline_disjunction` | 1 | 3.7% | `inv1(A) :- roof_closed(A). inv1(A) :- short(A).` (valid logic, no standard English noun) |
| `artifact_type_clash` | 1 | 3.7% | `builtin_zendo1_pi_split`: `inv1(A)` mixes `A: piece` (clauses 1, 3) and `A: state` (clause 2) |
| `artifact_overfit_hybrid` | 1 | 3.7% | `artifact_overfit_kinship_sparse`: `mother(B,A)` OR `father(B,C), father(C,A)` |

---

### 3.2 Five Key Empirical Findings for Phases 2–4

#### Finding 1: Argument reversal is the default in real Popper outputs (75% of directional inventions!)
Among the **16 coherent directional (asymmetric) binary/ternary predicates** invented by Popper, **12 of 16 (75.0%)** came out with **reversed argument order** relative to the defining background predicates (13 of 17 = 76.5% including the overfit kinship predicate):

```prolog
% db_access_control — cross-type reversal: (role, user) instead of (user, role)
inv1(A, B) :- direct_role(B, A).
inv1(A, B) :- temp_role(B, A).
can_access(A, B) :- inv1(C, A), write_perm(C, B).

% db_trade_chain_ternary — ternary 1st/2nd argument swap: (receiver, sender, item)
inv1(A, B, C) :- gifted(B, A, C).
inv1(A, B, C) :- sold(B, A, C).
transferred_twice(A, B, C) :- inv1(D, A, C), inv1(B, D, C).
```

Because ASP search assigns equal program cost to `inv1(V0, V1)` and `inv1(V1, V0)`, Popper has zero inductive bias toward canonical human argument ordering. **Implication for RQ3:** Post-hoc verb/lexical names like `parent/2`, `depends/2`, `user_role/2`, or `transfer/3` actively mislead readers on three-quarters of real Popper outputs. Triska-style relational role-compound names (`child_parent/2`, `role_user/2`, `receiver_sender_item/3`)—or explicit argument canonicalization / `library(yall)`—directly eliminate this failure mode.

#### Finding 2: Real-world type-clashing and overfit artifacts occur naturally (RQ4)
- **Type-clashing disjunctive artifact (`builtin_zendo1_pi_split`):** On Popper's built-in `zendo1` benchmark (`P=1.0, R=1.0, size=16`), Popper's combiner produced:
  ```prolog
  zendo(A) :- piece(A, B), inv1(B), contact(C, B).
  inv1(A) :- upright(A), contact(A, B), red(A).   % A: piece
  inv1(A) :- red(B), piece(A, B), rhs(B).         % A: state  <-- TYPE CLASH!
  inv1(A) :- lhs(A), contact(A, B), red(A).       % A: piece
  ```
  Clause 2 binds `A` as a `state` while clauses 1 & 3 bind `A` as a `piece`. A Phase 2 symbolic type propagator can **automatically flag** such cross-clause type inconsistencies as non-nameable artifacts!
- **Overfit hybrid artifact (`artifact_overfit_kinship_sparse`):** With sparse negative examples, Popper invented `"child-of-mother OR paternal-grandchild"` and called it with disconnected existential variables:
  ```prolog
  inv1(A, B) :- mother(B, A).
  inv1(A, B) :- father(B, C), father(C, A).
  descendant(A, B) :- inv1(C, B), inv1(A, D).
  ```
  Any naming system that relies heavily on the target predicate name (`descendant`) without checking logical faithfulness will hallucinate `child_parent/2` here; Tier 2 round-trip reconstruction will immediately catch the hallucination.
- **Popper MaxSAT combiner dead/orphan `inv1` quirk:** In initial exploratory runs under sparse negative constraints, Popper's combiner occasionally emitted either an unused `inv1` definition or a call to an omitted `inv1` when merging separate partial hypotheses (filtered out of the clean dataset while retained in our runner checks).

#### Finding 3: Scrambled body literal order and asymmetric join topologies hurt raw readability (RQ1)
Even when an invented concept is clean, Popper frequently emits body literals out of causal/chain order:
```prolog
% kinship_great_grandparent
great_grandparent(A, B) :- inv1(B, C), inv1(D, A), inv1(C, D).

% robot_double_diagonal
inv1(A, B) :- move_up(C, B), move_right(A, C).

% robot_two_horiz_steps (joins on first arg C rather than chaining A->C->B)
two_horiz(A, B) :- inv1(C, B), inv1(C, A).
```
Tracing `A, B, C, D` across reversed arguments *and* scrambled literal order imposes heavy working-memory load—making **joint variable + predicate naming** (e.g., `Grandparent, Grandchild, Parent, GreatGrandparent` and `StartState, MidState, EndState`) especially valuable for both comprehension and bug detection.

#### Finding 4: `enable_pi` + `direction(...)` and `unique_type(...)` interactions in Popper 5.0
Inspecting `third_party/Popper/popper/lp/alan-old.pl` revealed two practical ILP engineering constraints:
- Popper's ASP encoding propagates `type(...)` bidirectionally into `inv_k` clauses, **but** its `direction(...)` inheritance rules for `inv_k` are commented out, so `direction(...)` must be omitted during PI search (while still being preserved in Benchmark A and used by our naming module).
- `unique_type(T)` enforces exactly one variable of type `T` in *every* clause—including invented clauses—so dropping `unique_type(train)` / `unique_type(state)` is required to let Popper invent car-level or piece-level unary predicates.

#### Finding 5: Concrete Design Specs for Phase 2's Symbolic Type/Role Propagator
The Phase 1 audit directly specifies five capabilities needed in Phase 2 (`src/predicate_naming/symbolic_namer.py`):
1. **Bidirectional unification type propagation** from `bias.pl` `type(...)` declarations across body literals, head arguments, and call sites—with explicit **cross-clause type-clash detection** (flags `builtin_zendo1_pi_split`).
2. **Argument-order-aware role extraction** from background predicate names and argument positions (e.g., `mother(Parent, Child)`, `direct_role(User, Role)`, `sold(Sender, Receiver, Item)`) so reversed `inv1(A, B) :- direct_role(B, A)` deterministically produces `(Role, User)` -> `role_user/2` rather than `user_role/2`.
3. **Join-variable role-conflict resolution** when a shared variable occupies opposing roles across literals (e.g., `MidPerson` / `Intermediate` when `C` is both `Child` in `parent(A, C)` and `Parent` in `parent(C, B)`).
4. **Prolog structural heuristics:** singleton detection (`_`), list cons pluralization (`[Elem|Elems]`, `[Head|Tail]`), and accumulator/state threading (`Acc`/`NextAcc`, `State`/`NextState`).
5. **Compositional `role1_role2` naming + canonicalization flag** for invented predicates, paired with the Tier 1 (sub-token F1 + argument-swap stress test) and Tier 2 (round-trip faithfulness) evaluation harness.
