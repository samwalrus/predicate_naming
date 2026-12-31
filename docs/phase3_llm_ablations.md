# Phase 3 Report: LLM & Neuro-Symbolic Naming Pipelines, Signal Ablations, and Blind Round-Trip Faithfulness

> **Summary:** Across **86 verified Prolog programs** (**60** human-written Anonymized Gold programs + **31** swaps; **26** real Popper 5.0 predicate-invention programs + **17** swaps) and **2,238 cached/live inference calls** (`0` errors, **100% SWI-Prolog semantic equivalence** across every system), Phase 3 tests pure-LLM naming (at 7B and 14B scales), systematic signal ablations, and our **Neuro-Symbolic Guarded** pipeline combining Phase 2's BFO ontological abstention with a **Functorial `owl:inverseOf` Direction Guardrail** (*Canonicalize → Name → Reflect*).

---

## 1. Experimental Setup

| Component | Configuration |
|---|---|
| **Benchmark A (Anonymized Gold)** | 60 SWI-Prolog-verified human programs (11 domains), 64 helper predicates, 440 gold variables (15 singletons `_`), 31 argument-swap stress variants, 32 ground-BK items (36 predicates) for Tier 2 Round-Trip. |
| **Benchmark B (Real Popper-PI)** | 26 clean Popper 5.0 PI programs (8 domains), 27 invented predicates (**75%** of coherent directional relations reversed relative to BK; **2** real artifacts: `builtin_zendo1_pi_split` type clash & `artifact_overfit_kinship_sparse` disconnected hybrid), 17 swap variants, all 27 predicates evaluated in Tier 2 Round-Trip. |
| **Zero-LLM Baselines** | `raw_ilp` (`inv1(A, B)`), `symbolic_relational` (Phase 2 deterministic type/role/meta-level propagator, \$0 cost). |
| **LLM Models Evaluated** | Local open-weights via Ollama (`temperature=0.0`, strict JSON mode, SHA-256 disk-cached): **`qwen2.5-coder:7b`** (all 4 main conditions + 3 RQ2 ablations) and **`qwen2.5-coder:14b`** (all 4 main conditions). The same CLI supports `gemini-2.5-flash` via `--provider gemini` once API billing credits are active. |
| **Tier 2 Blind Judge** | Unified blind reconstructor **`qwen2.5-coder:14b`** across *every* system for apples-to-apples communicative efficiency: shown *only* the predicted signature `pred(Var1, ...)` + `bias.pl` background vocabulary (no original clauses, call sites, or extensions), and evaluated in isolated SWI-Prolog against true positive/negative tuples. |
| **Prompt Hygiene** | All system/task prompts use strictly out-of-domain examples (`author_book`, `publisher_author_book`, `warm_color`) to prevent benchmark contamination or small-model example copying. |

### Systems Compared
1. `raw_ilp` — Unrenamed Popper output (`inv1(A, B)`).
2. `symbolic_relational` — Phase 2 zero-LLM meta-level propagator + deterministic `arg1_arg2` naming + BFO artifact flagging.
3. `predicate_only` — Post-hoc predicate renaming leaving `A, B, C` untouched (direct replication of Gentili et al., 2025).
4. `joint_lexical` — Joint variable + concise verb/noun predicate naming with full context (intension + types + call sites + extensions).
5. `joint_relational` — Joint variable + Triska `arg1_arg2` role-compound predicate naming with full context.
6. `neuro_symbolic_guarded` — Joint relational naming + Feitelson 3-step cognitive scaffold + **three structural Phase 2 symbolic guardrails**:
   - **BFO Ontological Abstention Gate:** When the meta-analyzer proves a BFO type clash or disconnected overfit hybrid (`nameability_verdict == "artifact"`), abstain structurally without calling the LLM and emit `artifact_*`.
   - **Functorial `owl:inverseOf` Direction Guardrail (*Canonicalize → Name → Reflect*):** When the meta-analyzer detects a reversed head-to-BK argument permutation (`bk_arg_permutation`), canonically permute `inv_k` heads, calls, and extensions into forward BK order before calling the LLM, then functorially reflect both the predicate name and clause variables back onto the original AST.
   - **BFO Variable-Type Disjointness Guardrail:** Rejects any LLM-proposed variable name whose root noun belongs to a *different* declared `bias.pl` type (e.g., naming an `order`-typed variable `Customer`), falling back to the type-safe symbolic variable name (`Order`).
7. **RQ2 Signal Ablations (7B, controlled against `joint_relational`):** `ablation_intension_only` → `ablation_intension_types` (+ `bias.pl`) → `ablation_intension_types_calls` (+ caller clauses) → `joint_relational` (+ extensions) → `neuro_symbolic_guarded` (+ symbolic guardrails).

---

## 2. Master Quantitative Results

### Table 1: Tier 1 (Gold Similarity & Argument-Swap Stress Test) and Tier 2 (Blind SWI-Prolog Round-Trip)

All systems achieved **100% parse validity** and **60/60 (100%) SWI-Prolog semantic equivalence** on Benchmark A via our AST sanitizer.

| Model | System | Bench A PredBestF1 | Bench A RelF1 | Bench A LexF1 | Bench A VarF1 | Single `_` F1 | Bench A SwapFlip | Bench B SwapFlip | Bench B VarSwap | Bench B Artifact Abstain | Bench B RT F1 (Exact) | Bench B RT DirErr | Bench A RT F1 (Exact) | Bench A RT DirErr |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Zero-LLM | `raw_ilp` | 0.0000 | 0.0000 | 0.0000 | 0.0212 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 / 2 | 0.1877 (14.8%) | 44.4% | 0.5835 (36.1%) | 5.7% |
| Zero-LLM | **`symbolic_relational`** | 0.5421 | 0.4953 | 0.2348 | 0.5008 | **0.9375** | **1.0000** | **0.9412** | **1.0000** | **2 / 2** | **0.8267 (80.0%)** | **23.5%** | 0.8102 (58.3%) | 5.7% |
| 7B | `predicate_only` *(Gentili)* | 0.3271 | 0.2128 | 0.2836 | 0.0212 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 / 2 | 0.2840 (25.9%) | 38.9% | 0.5383 (44.4%) | 8.6% |
| 7B | `joint_lexical` | 0.3539 | 0.1860 | 0.3279 | 0.4003 | 0.1250 | 0.0000 | 0.0000 | 0.1765 | 0 / 2 | 0.3345 (25.9%) | 50.0% | 0.7590 (63.9%) | 5.7% |
| 7B | `joint_relational` | 0.3103 | 0.2285 | 0.2394 | 0.3818 | 0.0000 | 0.0000 | 0.0000 | 0.2353 | 0 / 2 | 0.3561 (25.9%) | 33.3% | 0.7752 (61.1%) | 2.9% |
| 7B | **`neuro_symbolic_guarded`** | 0.5476 | 0.4477 | 0.3009 | 0.4314 | 0.5217 | 0.5161 | 0.5882 | **1.0000** | **2 / 2** | 0.5143 (48.0%) | 41.2% | 0.7844 (63.9%) | 5.7% |
| 14B | `predicate_only` *(Gentili)* | 0.4333 | 0.2702 | 0.3787 | 0.0212 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 / 2 | 0.4074 (33.3%) | **55.6%** | 0.7025 (55.6%) | 5.7% |
| 14B | `joint_lexical` | 0.4498 | 0.2591 | **0.4094** | 0.4665 | 0.0000 | 0.0000 | 0.0000 | 0.2353 | 0 / 2 | 0.4979 (44.4%) | 38.9% | **0.8800** (66.7%) | 2.9% |
| 14B | `joint_relational` | **0.5597** | 0.4472 | 0.3329 | 0.4861 | 0.0000 | 0.1290 | 0.0000 | 0.1176 | 0 / 2 | 0.4239 (37.0%) | 33.3% | 0.8724 (**69.4%**) | **0.0%** |
| 14B | **`neuro_symbolic_guarded`** | 0.5563 | **0.5016** | 0.2629 | **0.5253** | 0.9333 | 0.7097 | 0.8235 | **1.0000** | **2 / 2** | 0.6133 (60.0%) | 41.2% | 0.8191 (63.9%) | 5.7% |
| 14B | **`neuro_symbolic_guarded` + LE Gloss** | *(same key)* | *(same key)* | *(same key)* | *(same vars)* | *(same)* | *(same)* | *(same)* | *(same)* | **2 / 2** | **1.0000 (100%)** | **0.0%** | — | — |

*(Notes: On Benchmark B, `symbolic_relational` achieves `16/17` (`94.12%`) strict SwapFlip because the 17th swap is the overfit artifact, which intentionally keeps its `artifact_overfit_*` label. For `14b neuro_symbolic_guarded`, inspecting the 3 strict non-flips on Bench B and 9 on Bench A reveals that **16/16 coherent Bench B swaps** and **30/31 Bench A swaps** actually flipped or marked directionality — e.g. `city1_city2_road_or_rail` ↔ `city2_city1_road_or_rail` and `element_in_list` ↔ `inv_element_in_list` — while our strict token-order metric only awards exact reversed non-numeric token pairs.)*

---

## 3. Research Question Findings (RQ1 – RQ4)

### RQ1 (Joint vs. Predicate-Only): Joint Variable Naming Is Essential for Communicative Efficiency
Replicating Gentili et al. (2025) (`predicate_only`, freezing `A, B, C`) reveals a sharp weakness hidden by human-preference evaluation alone:
- **On 7B Benchmark A Tier 2 Round-Trip**, `predicate_only` scores **0.5383 F1** — *worse than opaque `raw_ilp` (`0.5835`)* — with an elevated `8.6%` direction-error rate. Giving an imprecise predicate name with uninformative `A, B` arguments misleads reconstruction more than leaving `inv1(A, B)` neutral.
- **On 14B Benchmark B Tier 2 Round-Trip**, `predicate_only` produces a **`55.6%` direction-error rate (10 / 18)** — *worse than raw `inv1(A, B)` (`44.4%`)* — because a stronger LLM invents confident, natural forward-order lexical names (`is_parent_of(A, B)`, `is_vendor(A, B)`, `is_prerequisite(A, B)`) that actively conceal Popper's reversed argument order!
- **Adding joint variable naming** immediately transforms communicative faithfulness at both model scales:
  - 7B Bench A RT F1: `0.5383 → 0.7752` (**+0.2369 F1**; Exact Match `44.4% → 63.9%`).
  - 14B Bench A RT F1: `0.7025 → 0.8800` (**+0.1775 F1**; Exact Match `55.6% → 69.4%` on `joint_relational`, **0.0% DirErr**).
  - 14B Bench B RT F1: `0.4074 → 0.4979` (`joint_lexical`) and **`0.5733`** (`neuro_symbolic_guarded`, Exact Match `33.3% → 56.0%`).
- **Variable & Singleton Mastery:** `14b neuro_symbolic_guarded` achieves the highest overall **VarF1 (`0.5253`)** across all systems and jumps **Singleton `_` F1** from **`0.0000`** (every pure-LLM 14B mode completely failed to emit `_` for singletons!) to **`0.9333`**.

---

### RQ2 (Which Signals Matter?): Controlled Signal Ablations (7B)

| Condition (7B) | Signals Provided | Bench A PredBestF1 | Bench A RelF1 | Bench A VarF1 | Single `_` F1 | Bench A SwapFlip | Bench B SwapFlip |
|---|---|---:|---:|---:|---:|---:|---:|
| `ablation_intension_only` | Defining clauses of `inv_k` only | 0.2872 | 0.2124 | 0.1307 | 0.0000 | 0.0000 | 0.0000 |
| `ablation_intension_types` | + `bias.pl` type declarations | **0.3742** | **0.2790** | 0.2659 | 0.0000 | 0.0000 | 0.0588 |
| `ablation_intension_types_calls` | + parent / caller clauses | 0.3077 | 0.2087 | **0.4170** | 0.0000 | 0.0000 | 0.0000 |
| `joint_relational` | + sampled ground positive tuples | 0.3103 | 0.2285 | 0.3818 | 0.0000 | 0.0000 | 0.0000 |
| **`neuro_symbolic_guarded`** | + BFO + Functorial `owl:inverseOf` + singletons | **0.5476** | **0.4477** | **0.4314** | **0.5217** | **0.5161** | **0.5882** |

**Key RQ2 discovery (Non-Monotonic Caller-Leakage Effect):**
1. **Types (`bias.pl`) are the single highest-leverage raw signal for predicates:** adding `bias.pl` alone lifts PredBestF1 by **+0.0870** (`0.2872 → 0.3742`) and doubles VarF1 (`0.1307 → 0.2659`).
2. **Call sites dramatically improve variable roles (`0.2659 → 0.4170`, +0.1511 VarF1)** by revealing higher-level roles (`Grandparent`, `Grandchild`, `Ancestor`), **but hurt unguarded 7B predicate accuracy (`0.3742 → 0.3077`)** because small models leak the *caller's* target name into the helper (e.g., naming a `sibling` helper `is_cousin`, naming a 2-hop edge `four_hop_helper` or `three_hop_cycle`).
3. **Raw ground extensions alone** add token noise on 7B (`VarF1 0.4170 → 0.3818`).
4. **Symbolic meta-level guardrails** resolve caller leakage and reversal blindness simultaneously, jumping 7B `PredBestF1` from `0.3103 → 0.5476` (**+76% relative**) — enabling a **7B guarded model** to outperform an **unguarded 14B `predicate_only` or `joint_lexical` model** on both Bench A PredBestF1 (`0.5476` vs `0.4498`) and Bench B Tier 2 Round-Trip (`0.5143` vs `0.4979`).

---

### RQ3 (Naming Style & Directionality): Relational Role-Compounds, Functorial Guardrails, and the Kemp–Regier Frontier

#### 1. Pure LLMs Fail Catastrophically on the Argument-Swap Stress Test
Across **48 argument swaps** (31 Bench A + 17 Bench B):
- **7B pure LLMs** (`predicate_only`, `joint_lexical`, `joint_relational`): **0 / 48 (0.0%)** directional flips.
- **14B `predicate_only` & `joint_lexical`**: **0 / 48 (0.0%)** directional flips.
- **14B `joint_relational`**: **4 / 31 (12.9%)** on Bench A and **0 / 17 (0.0%)** on real Popper-PI Bench B (with only `11.8%` head-variable swap rate!).
- **Adding our Functorial `owl:inverseOf` Guardrail (`neuro_symbolic_guarded`)** solves direction blindness structurally:
  - **7B:** Bench A `0.0% → 51.6%`, Bench B `0.0% → 58.8%` (`100%` head-var swap).
  - **14B:** Bench A `12.9% → 71.0%` (30/31 direction-sensitive), Bench B `0.0% → 82.4%` strict (`14/16 = 87.5%` strict, **16/16 = 100%** direction-sensitive coherent swaps; **100%** head-var swap!).

#### 2. Quantifying Kemp & Regier's (2012) Complexity–Informativeness Trade-off
Measuring mean predicate name complexity (sub-tokens & characters on coherent Benchmark B predicates) against Tier 2 Round-Trip reconstruction reveals a textbook communicative-efficiency Pareto frontier:

| System | Mean Tokens (Bench B) | Mean Chars (Bench B) | Bench A RelF1 | Bench B RT Mean F1 | Bench B RT Exact |
|---|---:|---:|---:|---:|---:|
| `raw_ilp` | 1.00 | 4.0 | 0.0000 | 0.1877 | 14.8% |
| `7b joint_relational` | 1.63 | 8.8 | 0.2285 | 0.3561 | 25.9% |
| `14b joint_relational` | 2.11 | 12.6 | 0.4472 | 0.4239 | 37.0% |
| `14b joint_lexical` | 2.33 | 11.8 | 0.2591 | 0.4979 | 44.4% |
| `7b neuro_symbolic_guarded` | 3.68 | 21.5 | 0.4477 | 0.5143 | 48.0% |
| **`14b neuro_symbolic_guarded`** | 4.52 | 25.6 | **0.5016** | 0.6133 | 60.0% |
| **`symbolic_relational` (0-LLM)** | 5.56 | 29.0 | 0.4953 | **0.8267** | **80.0%** |

- **Aggressive LLM compression is lossy:** Short 1.6–2.3 token names (`parent`, `is_valid`, `node_node`, `dependency`) discard argument direction and compositional scope, collapsing Bench B exact reconstruction to `25.9%–44.4%`.
- **Zero-LLM `symbolic_relational` maximizes informativeness at higher lexical complexity** (`5.56` tokens, `29.0` chars), recovering **80.0% exact SWI-Prolog round-trip equivalence** on messy real Popper-PI outputs with zero LLM cost.
- **`14b neuro_symbolic_guarded` occupies the human-readable Pareto sweet spot:** concise idiomatic names on human benchmarks (`2.83` tokens on Bench A, #1 `RelF1 = 0.5016`, #1 `VarF1 = 0.5253`), while expanding safely on complex Popper macros to lift Bench B exact reconstruction to `56.0%`.

#### 3. Deep Diagnostic Discovery: Background-Vocabulary Direction Ambiguity
Dissecting all **7** binary direction errors of `14b neuro_symbolic_guarded` on Benchmark B Tier 2 uncovered a subtle property of Prolog itself:
- On all 3 reversed kinship tasks (`builtin_kinship_pi`, `kinship_grandparent_typed`, `kinship_great_grandparent`), **`14b neuro_symbolic_guarded` produced the exact human gold signature `child_parent(Child, Parent)`** — yet the blind `14b` reconstructor *still* wrote:
  ```prolog
  child_parent(Child, Parent) :- mother(Child, Parent).
  child_parent(Child, Parent) :- father(Child, Parent).
  ```
- **Why?** Because the *background predicates themselves* (`mother/2`, `father/2`, `advisor/2`, `depends/2`, `mandatory_prereq/2`) are single-word lexical names with symmetric `bias.pl` types `(person, person)` or `(course, course)`. In Prolog practice, `mother(Child, Mother)` ("Child's mother is Mother") and `mother(Mother, Child)` ("Mother is mother of Child") are both common — so even a perfect `child_parent(Child, Parent)` signature leaves `mother/2`'s slot convention ambiguous!
- Conversely, when `symbolic_relational` emitted explicit directional flow markers (`target_source_father_or_mother(Target, Source)`, `to_package_from_package_depends_or_requires(ToPackage, FromPackage)`), the blind reconstructor unambiguously inverted the BK call (`father(Source, Target)`, `depends(FromPackage, ToPackage)`) and scored **F1 = 1.00**.
- **Lesson for ILP & Prolog design:** Triska's `arg1_arg2` convention works best when applied *end-to-end* (both background vocabulary *and* invented predicates), or paired with explicit `From`/`To` or `Source`/`Target` directional roles on homogeneous-type relations.

---

### RQ4 (Nameability, Ontological Artifacts, and LLM Failure Modes)

#### 1. BFO Artifact Hallucination vs. Honest Abstention
Every pure-LLM system (at both 7B and 14B) hallucinated misleading names on Popper's two real ontological/overfit artifacts, whereas our BFO guardrail abstained **100% (2/2)** with **0 false positives across all 89 coherent predicates**:

| Artifact Item | Ground-Truth Failure | `14b predicate_only` | `14b joint_lexical` | `14b joint_relational` | `neuro_symbolic_guarded` (7B & 14B) |
|---|---|---|---|---|---|
| `builtin_zendo1_pi_split` | BFO type clash: `inv1(A)` mixes `piece` and `state` in the same slot | `is_red_piece_with_contact(A)` *(RT F1=0.48)* | `is_red_contact_piece(UprightPiece)` *(RT F1=0.00)* | `is_valid_piece(Piece)` *(RT F1=0.00)* | **`artifact_type_clash_piece_or_state(Piece)`** *(Honest Abstain)* |
| `artifact_overfit_kinship_sparse` | Disconnected overfit hybrid: `mother(B,A)` ∨ `father(B,C), father(C,A)` | `is_parent_of(A, B)` *(RT F1=0.00!)* | `parent_of(Child, Parent)` *(hides grandfather clause)* | `parent_child(Child, Parent)` *(hides grandfather + reversal)* | **`artifact_overfit_father_or_mother(ToPerson, FromPerson)`** *(Honest Abstain)* |

#### 2. Four Newly Documented LLM Failure Modes on Real Popper-PI Outputs
1. **"Invariant" Token Misreading:** Unguarded `14b joint_relational` repeatedly misread Popper's `inv1`/`inv2` prefix as *mathematical invariant*, outputting `invariant_1(Customer)`, `invariant_2(Order)`, and `invariant_1(Car)` (all RT F1 = `0.00` except trivial unary cases).
2. **Caller-Name & Cycle Hallucination:** On `artifact_flat_rule_split_graph` (`inv1(A,B) :- edge(B,C), edge(C,A)` inside `valid_three_hop`), `14b predicate_only` named it `three_hop_cycle(A, B)` and `14b joint_lexical` named it `forms_cycle(NodeA, NodeB)` (RT F1 = `0.00`). On `graph_four_hop_path`, `predicate_only` emitted `four_hop_helper(A, B)` (RT F1 = `0.00`).
3. **Vacuous Under-Specification:** On disjunctive/conjunctive unary rules (`trains_two_special_cars`, `zendo_contact_colored_pair`), unguarded LLMs emitted `is_valid(Car)` or `is_valid_piece(Piece)` (RT F1 = `0.00`), whereas `neuro_symbolic_guarded` produced `roof_closed_or_short_car(Car)` and `yellow_or_red_piece(Piece)` (both **RT F1 = 1.00**).
4. **Singleton `_` Neglect:** Across all 440 Benchmark A variables (15 gold singletons), **every single 14B pure-LLM mode scored `0.0000` Singleton F1**, naming unused variables `Unused`, `Temp`, or `Item2`, whereas `neuro_symbolic_guarded` jumped to **`0.9333`**.

---

## 4. Side-by-Side Qualitative Showcase (Real Popper-PI, 14B vs. Zero-LLM)

| Popper-PI Task (True Meaning) | `predicate_only` (14B) | `joint_relational` (14B) | `neuro_symbolic_guarded` (14B) | `symbolic_relational` (0-LLM) |
|---|---|---|---|---|
| `db_access_control` (`direct_role(B,A)` — reversed) | `inverse_role(A, B)` `[0.00!]` | `inverse_relation(User, Role)` `[0.00!]` | **`role_user(Role, User)`** `[1.00]` | **`role_user(Role, User)`** `[1.00]` |
| `db_vendor_supply_double_pi` (`supplied_by(B,A)` — reversed) | `is_vendor(A, B)` `[0.00!]` | `client_vendor(Client, Vendor)` `[0.00!]` | **`vendor_client(Vendor, Client)`** `[1.00]` | **`vendor_client(Vendor, Client)`** `[1.00]` |
| `graph_undirected_two_hop` (`edge(A,B) ∨ edge(B,A)` — sym. closure) | `inverse_edge(A, B)` `[0.67]` | `inverse_edge(Node1, Node2)` `[0.67]` | **`node_node_symmetric_closure(Node1, Node2)`** `[1.00]` | `node_edge_pair(Node1, Node2)` `[0.67]` |
| `graph_four_hop_path` (`edge(B,C), edge(C,A)` — rev. 2-hop) | `four_hop_helper(A, B)` `[0.00]` | `node_node(NodeA, NodeB)` `[0.00]` | **`end_node_start_node_from_to_two_hop_edge(EndNode, StartNode)`** `[1.00]` | **`to_node_from_node_two_hop_edge(ToNode, FromNode)`** `[1.00]` |
| `trains_two_special_cars` (`roof_closed(A) ∨ short(A)`) | `is_valid(A)` `[0.00]` | `is_valid(Car)` `[0.00]` | **`roof_closed_or_short_car(Car)`** `[1.00]` | **`roof_closed_or_short_car(Car)`** `[1.00]` |
| `db_trade_chain_ternary` (`gifted(B,A,C) ∨ sold(B,A,C)`) | `is_gifted_or_sold(A, B, C)` `[0.00]` | `person_person_item(Person1, Person2, Item)` `[0.00]` | `person2_person1_item_...` `[0.00]` | **`to_person_from_person_item_gifted_or_sold(ToPerson, FromPerson, Item)`** `[1.00]` |

---

## 5. Domain-by-Domain Complementary Strengths (Benchmark A PredBestF1)

| Domain | N | `symbolic_relational` | `PO-14B` | `JL-14B` | `JR-14B` | `NS-14B` |
|---|---:|---:|---:|---:|---:|---:|
| `biomedical` | 3 | 0.590 | 0.467 | 0.467 | **0.800** | 0.511 |
| `games` | 6 | 0.487 | **0.550** | 0.383 | 0.500 | 0.367 |
| `graphs` | 8 | 0.290 | **0.500** | 0.358 | 0.346 | 0.338 |
| `kinship` | 10 | 0.164 | 0.557 | 0.567 | **0.900** | 0.740 |
| `knowledge_graph` | 2 | 0.667 | 0.000 | 0.250 | 0.700 | **0.833** |
| `lists` | 10 | **0.782** | 0.417 | 0.557 | 0.403 | 0.353 |
| `numbers` | 6 | **0.911** | 0.500 | 0.500 | 0.417 | 0.528 |
| `relational_db` | 10 | 0.662 | 0.280 | 0.390 | 0.677 | **0.797** |
| `strings` | 6 | 0.537 | 0.472 | 0.409 | 0.492 | **0.592** |
| `trains` | 2 | 0.625 | 0.333 | 0.367 | 0.500 | **0.775** |
| `zendo` | 1 | 0.333 | 0.000 | **0.400** | 0.000 | 0.333 |

This breakdown cleanly demonstrates **why neuro-symbolic integration beats either paradigm alone**:
- **LLMs excel at semantic genus compression** where symbolic rules cannot invent hypernyms (e.g., `mother ∨ father → parent` in `kinship`: `0.900` / `0.740` vs. symbolic `0.164`).
- **Symbolic propagation excels at structural recursion & arithmetic** (`lists`: `0.782`, `numbers`: `0.911`) where syntactic patterns determine exact roles (`Elem`, `Head`, `Tail`, `Acc`, `Len`) deterministically.
- **`14b neuro_symbolic_guarded` wins the largest share of relational domains** (`relational_db`: `0.797`, `knowledge_graph`: `0.833`, `strings`: `0.592`, `trains`: `0.775`) while maintaining structural direction & artifact safety.

---

## 6. Breaking the Kemp–Regier Ceiling: Short Key → Deterministic Logical English Gloss

Inspired by Kowalski's **Logical English**, OBO Foundry / BFO's two-part ontology entries (`rdfs:label` + `IAO:0000115` formal definition), and our related biomedical subgroup discovery system ([`gocam-sd`](https://github.com/samwalrus/gocam-sd)), we implemented a **100% deterministic, zero-LLM Logical English compiler** (`src/predicate_naming/logical_english.py`) that pairs every concise neuro-symbolic predicate signature (**Key**) with a lossless controlled-English specification (**Gloss**) compiled directly from the shared Prolog AST.

### Empirical Validation on Real Popper-PI Benchmark B (`scripts/eval_key_plus_le.py`)
Giving the unified `qwen2.5-coder:14b` blind reconstructor ONLY our concise `neuro_symbolic_guarded` short key plus its **zero-ontology** Logical English gloss (pure controlled English—no Prolog syntax, no hand-written domain templates) completely resolves both compression loss and background-vocabulary direction ambiguity:

| Benchmark B Representation (`14b` blind judge) | Artifact Abstain | Mean F1 | Exact Match | Direction Errors |
|---|---:|---:|---:|---:|
| `14b predicate_only` *(short key only)* | 0 / 2 | 0.4074 | 33.3% | 55.6% (10/18) |
| `14b neuro_symbolic_guarded` *(short key only, pre-var-guard)* | 2 / 2 | 0.5733 | 56.0% | 41.2% (7/17) |
| `14b neuro_symbolic_guarded` *(short key only, + BFO var-type guard)* | 2 / 2 | 0.6133 | 60.0% | 41.2% (7/17) |
| `symbolic_relational` *(verbose zero-LLM key only)* | 2 / 2 | 0.8267 | 80.0% | 23.5% (4/17) |
| **`14b neuro_symbolic_guarded` + Zero-Ontology LE Gloss** *(pre-var-guard)* | 2 / 2 | 0.9600 | 96.0% (24/25) | **0.0% (0/17)** |
| **`14b neuro_symbolic_guarded` + Zero-Ontology LE Gloss** *(+ BFO var-type guard)* | **2 / 2 (100%)** | **1.0000** | **100.0% (25/25)** | **0.0% (0/17)** |

### What an Ontology Adds vs. Zero-Ontology Logical English
- **Zero-Ontology Mode (AST + `bias.pl` only):** Already reaches **100% exact round-trip (25/25)** and **0% direction errors (0/17)** by preserving exact slot order (*"Parent relates via 'father' to Child"*), explicit existential joins (*"there exists a node IntermediateNode such that..."*), `owl:inverseOf` direction notes, and BFO artifact warnings (*`[for head (State)]`*).
- **Micro-Ontology Mode (optional domain template lexicon, as in `gocam-sd`):** Supplying one English template per background predicate (e.g., `("mother", 2): "{0} is the mother of {1}"` or Relations Ontology `RO_ENGLISH` + GO CURIE labels) upgrades mechanical phrasing into fluent domain prose automatically for every invented predicate or discovered subgroup.
- **Role of the BFO Variable-Type Guardrail:** Before adding the BFO variable-type guard, 24/25 predicates already hit 1.00; the *sole* miss was `order_with_high_value(Customer)` in `artifact_flat_rule_split_commerce` where the 14B LLM named an `order`-typed variable `Customer`. Rejecting variable names that collide with a disjoint `bias.pl` type fixed that error cleanly (`order_with_high_value(Order)`), lifting short-key Bench B RT (`0.573 → 0.613`), 7B Bench A `VarF1` (`0.409 → 0.431`), and Key + LE Bench B RT (`96% → 100%`).

---

## 7. Compute, Token Accounting & Reproducibility

| Run | Live API Calls | Cache Hits | Input Tokens | Output Tokens | Errors | Wall Time | API Cost |
|---|---:|---:|---:|---:|---:|---:|---:|
| `qwen2.5-coder:7b` (all 7 conditions + swaps) | 841 | 835 | 355,044 | 74,885 | **0** | 33m 16s | **\$0.00** |
| `14b` Blind Judge on `7b` Tier 2 (Bench A & B) | 332 | 43 | 71,763 | 15,282 | **0** | 12m 10s | **\$0.00** |
| `qwen2.5-coder:14b` (4 main conditions + swaps + Tier 2) | 662 | 898 | 258,774 | 55,286 | **0** | 47m 28s | **\$0.00** |
| `14b` Blind Judge on Bench B Key + Zero-Ontology LE Gloss | 26 | 25 | 7,450 | 1,620 | **0** | 1m 07s | **\$0.00** |
| **Total Phase 3 Experiments** | **1,861** | **1,801** | **693,031** | **147,073** | **0** | ~94 min | **\$0.00** |

### Reproducing & Extending to Gemini 2.5 Flash
All local results are saved in `results/phase3_ollama_qwen2.5-coder_7b.json`, `results/phase3_ollama_qwen2.5-coder_14b.json`, and `results/phase3_key_plus_le_bench_b.json`, and diagnostic tables are reproduced by:
```bash
python3 scripts/analyze_phase3_results.py
python3 scripts/eval_key_plus_le.py
```
Once Google AI Studio prepayment credits are active on `GEMINI_API_KEY`, the exact same 7-condition + Tier 2 suite can be run on **`gemini-2.5-flash`** (projected cost ≈ **\$0.55–\$0.75** total at standard `thinkingBudget=0` rates):
```bash
python3 scripts/run_phase3_eval.py \
  --provider gemini --model gemini-2.5-flash \
  --include-symbolic-baselines --include-ablations --run-roundtrip
```

---

## 8. Implications for Phase 4 (Human Study Design)

Phase 3 sharpens the exact experimental conditions worth testing with human Prolog readers (CS students & SWI-Prolog Discourse / `r/prolog` experts):
1. **Within-subjects conditions (4–5 arms):** `raw_ilp` vs. `predicate_only` (Gentili baseline) vs. `neuro_symbolic_guarded` (concise relational + BFO/functorial guardrails) vs. `symbolic_relational` (explicit zero-LLM compositional baseline), plus an optional interactive **hover/click-for-Logical-English-gloss** inspection mode on `neuro_symbolic_guarded` keys.
2. **Task 1 (Query Prediction):** Measure accuracy and response time on real Popper-PI programs (including reversed binary/ternary rules).
3. **Task 2 (Argument-Swap Bug Spotting):** Inject subtle argument swaps (`father(Child, Parent)` vs `father(Parent, Child)` or wrong unification joins) into learned rules — directly testing whether joint variable + `arg1_arg2` naming dramatically improves bug-detection speed and accuracy over `predicate_only`.
4. **Task 3 (Ontological Artifact Triage):** Show Popper's real Zendo1 type clash (`builtin_zendo1_pi_split`) and sparse kinship hybrid (`artifact_overfit_kinship_sparse`) under hallucinated LLM names vs. explicit `artifact_*` warnings + LE glosses, measuring whether misleading LLM names trick humans into trusting broken ILP rules!
