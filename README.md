# Automatic Predicate & Variable Naming in Predicate Invention

*Can machines not only discover new logical concepts from data, but give them honest, human-understandable names—and know when a "discovered concept" isn't a real concept at all?*

> **Manuscript & Drop-In Tool:** Read the full compiled draft paper ([paper/predicate_naming_paper.pdf](paper/predicate_naming_paper.pdf) | [LaTeX source](paper/predicate_naming_paper.tex)), try the zero-dependency **`predicate-name`** CLI ([Quickstart](#drop-in-cli--python-api-predicate-name)), or take/share the live Phase 4 human evaluation quiz ([study/](study/README.md)).

---

## The Problem (For a Lay Reader)

Most modern AI (like deep neural networks) works like a black box: it learns millions of numbers that make good predictions, but it can't easily explain *why*.

There is an older, complementary branch of AI called **Inductive Logic Programming (ILP)**—exemplified by systems like [Popper](https://github.com/logic-and-learning-lab/Popper) and Metagol—that learns explicit, human-readable **logic rules** (written in Prolog) directly from examples. Better yet, when the background vocabulary is missing an important stepping-stone idea, ILP can perform **Predicate Invention**: automatically inventing brand-new intermediate concepts to simplify its rules.

**Here is the catch:** the computer has no idea what to *call* the concepts it invents, or what to call the placeholders (variables) inside its rules.

For example, in our Phase 1 experiments, we gave Popper examples of items changing hands twice via `sold(Seller, Buyer, Item)` and `gifted(Giver, Receiver, Item)`. Popper invented the missing concept of "an ownership transfer" on its own—and printed this:

```prolog
inv1(A, B, C) :- gifted(B, A, C).
inv1(A, B, C) :- sold(B, A, C).
transferred_twice(A, B, C) :- inv1(D, A, C), inv1(B, D, C).
```

This program is **100% logically correct**, yet painful for a human to read, verify, or debug:
1. The invented concept is just called `inv1`.
2. Every variable is an anonymous letter (`A, B, C, D`).
3. **Subtle trap:** Look closely at `inv1(A, B, C) :- sold(B, A, C)`—Popper silently **flipped the first two arguments backwards**! Position 1 is the *receiver* and Position 2 is the *sender*.

Now compare that to a well-named version of the exact same logic:

```prolog
receiver_sender_item(Receiver, Sender, Item) :- gifted(Sender, Receiver, Item).
receiver_sender_item(Receiver, Sender, Item) :- sold(Sender, Receiver, Item).
transferred_twice(OriginalSender, FinalReceiver, Item) :-
    receiver_sender_item(MiddlePerson, OriginalSender, Item),
    receiver_sender_item(FinalReceiver, MiddlePerson, Item).
```

Suddenly, any reader can see what the rule means in two seconds—and immediately notice if two arguments were accidentally swapped.

If machine-learned logic isn't genuinely readable by humans, we lose the main reason to use symbolic AI in the first place: **transparency, bug-spotting, reuse, and scientific discovery.**

---

## Our Thoughts & Working Ideas So Far

As we dug into the literature ([docs/literature_notes.md](docs/literature_notes.md)) and ran our first real Popper experiments ([docs/phase1_audit.md](docs/phase1_audit.md)), four core ideas have shaped how we think about this problem:

### 1. Name the *variables* and the *predicates* together
Almost all existing work focuses only on renaming `inv1` while leaving variables as `A, B, C, D`. In an untyped, positional language like Prolog, variable names carry huge cognitive weight: they tell you *what type of thing* sits in each slot and help your brain track which variables join together across scrambled clauses. Naming variables and predicates **jointly**—much like decompilers (`JSNice`, `DIRTY`) jointly infer variable names and types—should help both readability and bug detection.

### 2. Name relations by their *argument roles*, not one-way verbs
In Prolog, predicates are **relations**, not one-way functions. A verb name like `sell(A, B, C)` or a single noun like `parent(A, B)` hides which argument goes first. Following relational Prolog conventions (e.g., Markus Triska's *The Power of Prolog*), naming a predicate by its ordered argument roles—`seller_buyer_item(Seller, Buyer, Item)`, `ancestor_descendant(Ancestor, Descendant)`, or `child_parent(Child, Parent)`—makes argument order self-documenting. (And higher-order lambdas like SWI-Prolog's `library(yall)` let callers reorder arguments on the fly without inventing duplicate predicates.)

**Why this matters even more than we expected:** In our Phase 1 audit of real Popper outputs, **75% (12 of 16)** of Popper's directional invented predicates came out with **reversed argument order** relative to the background rules (`inv1(A, B) :- mother(B, A)` instead of `mother(A, B)`, `inv1(A, B) :- direct_role(B, A)` instead of `direct_role(A, B)`). Because Popper's search treats `(A, B)` and `(B, A)` as equally cheap, a verb/noun label like `parent/2` or `user_role/2` silently misleads the reader three-quarters of the time.

### 3. Wait—haven't LLMs already "solved" naming?
For familiar, human-written Python or textbook Prolog, LLMs are already very good at guessing names by statistical pattern-matching over billions of lines of code. **Real ILP predicate invention breaks that pattern-matching in systematic ways:**
- **Prior override on reversed arguments:** Seeing `grandparent` alongside `mother`/`father` makes an LLM strongly predict `parent/2`—even when the actual rule is reversed (`child_parent/2`).
- **Confident hallucination on artifacts:** LLMs hate saying *"this isn't a real concept."* When ILP invents a quirky compression shortcut or overfit rule, an unconstrained LLM tends to invent a fluent, plausible-sounding label that misrepresents what the logic actually computes.
- **Unfamiliar compositional concepts:** When a rule captures a domain-specific combination with no ready-made English word (e.g., `roof_closed(Car) ; short(Car)`), naming becomes a cognitive trade-off between **simplicity and informativeness** (Kemp & Regier, 2012), not dictionary lookup.

Pure symbolic logic alone can't invent English words like `"parent"` from `"mother or father"`, while unconstrained LLMs can't be trusted to stay logically faithful. Our thesis is **neuro-symbolic**: use **exact symbolic analysis** for types, argument direction, join graphs, and artifact detection, and constrain LLMs inside those formal guardrails.

### 4. The deeper connection: Domain Ontologies & Barry Smith's critique
Naming invented predicates isn't just "code tidying"—it is **data-driven ontology creation**. Almost every predicate Popper invented in Phase 1 maps directly onto a standard formal ontology construct (OWL 2 / Description Logic):
- `mother ; father` → **Super-property** (`rdfs:subPropertyOf`)
- `inv1(A, B) :- direct_role(B, A)` → **Inverse property** (`owl:inverseOf`)
- `edge(A, B) ; edge(B, A)` → **Symmetric closure** (`owl:SymmetricProperty`)
- `item_in(Order, Item), high_value(Item)` → **Defined existential class** (`Order ⊓ ∃item_in.HighValue`)
- `sold ; gifted` → **Reified n-ary event** (`OwnershipTransfer`)

This connects directly to philosopher and ontologist **Barry Smith** (*Building Ontologies with Basic Formal Ontology*; Landgrebe & Smith, *Why Machines Will Never Rule the World*). Smith argues that LLMs process *words*, not formal *reality*—so left to themselves they violate strict type disjointness, blur rigid entity types (`Person`) with relational roles (`Seller`, `Buyer`), and fabricate names for arbitrary groupings that aren't genuine universals (such as `short-or-closed-roof car`).

Remarkably, our Phase 1 runs caught Popper producing **exact textbook examples** of these ontological failures—including a real Zendo1 output where `inv1(A)` mixed two disjoint types (`piece` and `state`) across clauses, and a sparse-kinship overfit fusing `mother` with `paternal_grandfather`. Our benchmark lets us **empirically test** where statistical LLMs commit these errors and how much formal symbolic/ontological guardrails prevent them.

---

## Research Questions

1. **RQ1 (Joint vs. Predicate-Only Naming):** Does jointly naming **clause variables and invented predicates** outperform renaming predicates in isolation?
2. **RQ2 (Information Signals):** What is the relative value of (a) **intension** (the defining rules), (b) **type/role metadata** (`bias.pl` `type(...)` declarations), (c) **pragmatic call-site context**, and (d) **extension** (sampled ground tuples)?
3. **RQ3 (Naming Styles & Directionality):** How do **relational role-compound names** (`child_parent/2`, `receiver_sender_item/3`) compare against **concise lexical/verb names** (`parent/2`, `transfer/3`) on directionality, human comprehension, and bug detection?
4. **RQ4 (Ontological Nameability & Hallucination):** How often do ILP-invented predicates correspond to coherent, nameable concepts vs. syntactic/ontological artifacts—and can formal guardrails detect artifacts rather than hallucinating names for them?

---

## Progress So Far

### Phase 1 — Exploratory Corpus & Audit (Complete)
Full details and tables are in [docs/phase1_audit.md](docs/phase1_audit.md).

- **Benchmark A (`benchmarks/anonymized_gold/`):** **60** SWI-Prolog-verified human-written Prolog programs across **11 domains** (kinship, graphs, relational DBs, lists, strings, numbers, games, trains, Zendo, biomedical, knowledge graphs), containing **64** helper predicates, **440** gold clause-variable labels (including 15 singletons `_`), dual relational + lexical gold names, verified extensional ground tuples, and **31** SWI-Prolog-verified argument-swap variants.
- **Benchmark B (`benchmarks/popper_pi/`):** **35** Popper 5.0 tasks run across **8 domains**, yielding **26** active clean predicate-invention programs (100% precision & recall) and **27** real Popper-invented predicates, all manually audited and annotated with extensional ground tuples.
- **Key Phase 1 observations:**
  - **75%** of directional Popper inventions came out argument-reversed relative to background predicates.
  - Real artifacts emerged naturally: a **type-clashing disjunct** (`piece` vs. `state`) on built-in `zendo1`, a **spurious overfit hybrid** on sparse kinship negatives, a **borderline non-universal disjunction** (`roof_closed ; short`), and scrambled body literal chains.

### Phase 2 — Symbolic Meta-Level & Ontological Baseline + Tier 1–2 Harness (Complete)
Full metrics and examples are in [docs/phase2_symbolic_baseline.md](docs/phase2_symbolic_baseline.md).

- **Symbolic Meta-Level & Ontological Analyzer (`meta_analyzer.py`):** Bidirectional `bias.pl` type propagation, OWL 2 RL constructor classification, exact `owl:inverseOf` reversal detection (with `library(yall)` canonicalization adapters), deductive consequence checks, and BFO-inspired artifact flagging.
- **Zero-LLM Symbolic Namer (`symbolic_namer.py`):** Jointly names clause variables and invented predicates using inversion-aware directional roles, singleton `_` recovery, list pluralization (`Elem`/`Elems`), and morphological generalization—achieving **60/60 (100%)** SWI-Prolog semantic preservation.
- **Phase 2 Headline Results (Zero LLM):**
  - **Benchmark A (60 programs, 440 variable slots, 31 swaps):** Jumps from `0.000` → **`0.542` predicate F1**, `0.021` → **`0.501` variable F1**, **`0.938` singleton `_` F1**, and **`100%` directional flip & head-variable swap** on the Argument-Swap Stress Test (`raw_ilp`: `0%`).
  - **Benchmark B (26 real Popper PI programs, 27 invented predicates):** **`1.00 F1`** on both ontological artifact detection (`2/2` caught, `0` false positives across Benchmarks A & B) and directional reversal detection (`12/12` caught, `0` FP).
- **Tier 1 & Tier 2 Evaluation Harness (`eval_harness.py`):** Automated sub-token F1, Argument-Swap Stress Test, and isolated SWI-Prolog **Round-Trip Reconstruction Faithfulness** evaluator (automatically diagnosing over-specification, under-specification, and reversed argument direction).

### Phase 3 — LLM & Neuro-Symbolic Naming Pipelines, Ablations, & Blind Round-Trip Faithfulness (Complete)
Full tables, ablations, error taxonomy, and side-by-side examples are in [docs/phase3_llm_ablations.md](docs/phase3_llm_ablations.md).

- **Pipelines (`llm_clients.py`, `llm_namer.py`, `roundtrip.py`, `logical_english.py`):** Zero-extra-dependency disk-cached clients for local Ollama and Gemini API, 7 experimental conditions (`predicate_only`, `joint_lexical`, `joint_relational`, `neuro_symbolic_guarded`, plus 3 RQ2 signal ablations), isolated SWI-Prolog Tier 2 Blind Round-Trip evaluation, and a deterministic **Logical English gloss compiler** inspired by Kowalski's Logical English and [`gocam-sd`](https://github.com/samwalrus/gocam-sd).
- **Neuro-Symbolic Guardrails (`neuro_symbolic_guarded`):** Combines Feitelson's 3-step naming scaffold with three structural Phase 2 proofs: (1) **BFO Ontological Abstention** on type-clashing/overfit artifacts, (2) a **Functorial `owl:inverseOf` Direction Guardrail** (*Canonicalize reversed `inv_k` → Name in forward order → Reflect predicate & head variables back*), and (3) a **BFO Variable-Type Disjointness Guardrail** blocking LLM variable names that collide with another declared `bias.pl` type (e.g., naming an `order` variable `Customer`).
- **Phase 3 Headline Results (`qwen2.5-coder:7b` & `qwen2.5-coder:14b`, unified `14b` blind Tier 2 judge, 0 errors across 1,861 live calls, 100% SWI-Prolog equivalence):**
  - **RQ1 (Joint vs. Predicate-Only):** Leaving variables as `A, B` (`predicate_only`, Gentili et al. 2025 baseline) degrades Bench A Tier 2 round-trip F1 *below raw `inv1(A, B)`* at 7B (`0.538` vs `0.584`) and drives real Popper-PI Bench B direction errors to **`55.6%`** at 14B. Joint variable naming immediately raises Bench A round-trip F1 by **+0.18 to +0.24** (`0.538 → 0.775` at 7B; `0.703 → 0.880` at 14B).
  - **RQ2 (Signal Ablations):** Adding `bias.pl` types boosts 7B predicate F1 (`0.287 → 0.374`) and doubles variable F1 (`0.131 → 0.266`). Adding caller clauses boosts variable F1 further (`0.417`) but causes caller-name leakage into unguarded 7B predicate names (`0.308`), which our symbolic guardrails eliminate (**`0.548`** PredBestF1 / **`0.431`** VarF1 — outperforming unguarded 14B `predicate_only` and `joint_lexical`).
  - **RQ3 (Directionality & Kemp–Regier Frontier):** Pure LLMs fail the Argument-Swap Stress Test (`0/48` on 7B; `0/17` on real Popper-PI at 14B). Our Functorial `owl:inverseOf` + BFO guardrails lift `14b neuro_symbolic_guarded` to **`0.502` RelF1**, **`0.525` VarF1** (#1 overall), **`0.933` singleton `_` F1** (vs `0.000` for all pure-LLM 14B modes), **`82.4%` strict / `100%` coherent Bench B swaps** (`100%` head-var swaps), and **`60.0%` exact Bench B Tier 2 reconstruction** (`0.613` F1). Meanwhile, zero-LLM `symbolic_relational` hits **`0.827` F1 / `80.0%` exact Bench B round-trip** via higher-complexity compositional names, quantifying Kemp & Regier's complexity–informativeness Pareto frontier.
  - **Key → Deterministic Logical English Gloss (`logical_english.py`):** Treating the concise neuro-symbolic name as a *key* paired with a zero-LLM, zero-ontology Logical English gloss compiled from the shared Prolog AST breaks through the Kemp–Regier trade-off—achieving **`1.000` F1 / `100.0%` exact match (25/25) and `0.0%` direction errors (0/17)** on real Popper-PI Benchmark B while keeping **100% (2/2) honest BFO artifact abstention**, and upgrading smoothly to fluent domain prose when backed by a micro-ontology (such as RO/GO in [`gocam-sd`](https://github.com/samwalrus/gocam-sd)).
  - **RQ4 (Artifact Hallucination):** Every pure-LLM mode at 7B and 14B hallucinated names on Popper's Zendo1 type-clash and sparse kinship artifacts (`is_red_contact_piece`, `is_valid_piece`, `parent_child`), whereas `neuro_symbolic_guarded` achieved **100% (2/2) honest abstention** with **0 false positives**.

### Phase 4 — Human Behavioral Study (`study/`, Ready to Deploy)
Full deployment, Google Sheets setup, sample-size power guide, and recruitment blurbs are in [study/README.md](study/README.md).

- **Self-contained static web quiz (`study/index.html`, `app.js`, `style.css`, `study_data.{json,js}`):** Zero-backend, works offline (`file://`) or hosted on GitHub Pages, with balanced **4×4 Latin-square counterbalancing** (`?group=1..4` for balanced classroom rollout), reaction-time & confidence logging, clickable **Logical English gloss** inspection telemetry, JSON/CSV export, optional 1-click Google Sheets submission, and an instant personal answer-key debrief.
- **SWI-Prolog-verified real Popper-PI tasks (`scripts/build_phase4_study.py`):**
  1. **Query Prediction (4 trials):** Real reversed Popper-PI programs (`db_access_control`, `db_vendor_supply_double_pi`, `db_trade_chain_ternary`, `artifact_flat_rule_split_graph`) across `raw_ilp`, `predicate_only`, `neuro_symbolic`, and `neuro_symbolic_le`.
  2. **Subtle Bug Spotting (4 trials):** Surgical argument-swap / broken-join bugs (3 buggy + 1 clean control) where misleading `predicate_only` names mask bugs that relational `arg1_arg2` names and LE glosses immediately expose.
  3. **Ontological Artifact Triage (3 trials):** Counterbalanced comparison of unguarded LLM names vs. BFO-guarded names + LE warnings on Popper's real Zendo1 type-clash and sparse kinship hybrid plus a coherent control.
  4. **Blind 4-Way Style Preference (2 trials):** Shuffled side-by-side ranking of `raw_ilp`, `predicate_only`, zero-LLM `symbolic_relational`, and `neuro_symbolic_le`.
- **Statistical Response Analyzer (`scripts/analyze_phase4_study.py`):** Zero-dependency analyzer computing Latin-square balance, per-condition accuracy, median reaction times, gloss open rates, artifact rejection rates, novice-vs-expert breakdowns, and exact two-sided paired McNemar & Sign tests.

### Paper & Drop-In CLI (`paper/` & `predicate-name`)

- **Publication Manuscript ([paper/predicate_naming_paper.pdf](paper/predicate_naming_paper.pdf)):** 14-page LaTeX manuscript (`paper/predicate_naming_paper.tex`, `paper/references.bib`, and reproducible TikZ/pgfplots figures generated from the Phase 2–3 JSON outputs via `scripts/build_paper_figures.py`) covering the dual benchmarks, `predicate-name` architecture, RQ1–RQ4 results, Kemp–Regier Pareto frontier, Key → Logical English gloss evaluation, and Phase 4 study protocol.
- **Drop-In `predicate-name` CLI & Python API (`src/predicate_naming/cli.py`, `api.py`):** Zero-dependency tool for Popper, Metagol, and SWI-Prolog users supporting offline zero-LLM (`--mode symbolic`) and local/cloud neuro-symbolic (`--mode neuro-symbolic`) renaming, BFO artifact abstention, `library(yall)` adapters, and deterministic Logical English glosses (with optional micro-ontology JSON templates).

---

## Drop-In CLI & Python API (`predicate-name`)

Install editable (`pip install -e .` or `uv pip install -e .`) and run directly on any Popper / Metagol / Prolog program containing `inv1`, `inv2`, ... (or pipe via stdin `-`):

```bash
# 1. Zero-LLM offline renaming + deterministic Logical English glosses
predicate-name examples/popper_access_control.pl \
  --bias examples/popper_access_control_bias.pl --yall

# 2. Neuro-symbolic guarded renaming via local Ollama + micro-ontology glosses
predicate-name examples/popper_access_control.pl \
  --bias examples/popper_access_control_bias.pl \
  --mode neuro-symbolic --provider ollama --model qwen2.5-coder:14b \
  --templates examples/micro_ontology_templates.json \
  --format markdown

# 3. Machine-readable JSON output (or stdin piping with '-')
cat examples/popper_access_control.pl | predicate-name - --format json
```

Or use the Python API directly inside an ILP post-processor:

```python
from predicate_naming import rename_prolog_program

result = rename_prolog_program(
    program_code=open("examples/popper_access_control.pl").read(),
    bias_code=open("examples/popper_access_control_bias.pl").read(),
    mode="symbolic",  # or "neuro-symbolic" with provider="ollama" | "gemini"
)
print(result.to_prolog_with_comments(include_gloss=True, include_yall=True))
```

---

## Repository Layout

```text
predicate_naming/
├── README.md                       # Project overview, CLI quickstart, and roadmap
├── pyproject.toml                  # Python package & `predicate-name` console entry point
├── docs/
│   ├── literature_notes.md         # ILP, cognitive science, Prolog, BFO, & Inoue MLA notes
│   ├── phase1_audit.md             # Phase 1 corpus stats & empirical audit of Popper PI
│   ├── phase2_symbolic_baseline.md # Phase 2 symbolic baseline & Tier 1-2 results
│   └── phase3_llm_ablations.md     # Phase 3 7B/14B LLM, ablation, & Tier 2 round-trip report
├── paper/
│   ├── predicate_naming_paper.pdf  # Compiled 14-page manuscript
│   ├── predicate_naming_paper.tex  # LaTeX manuscript source
│   ├── references.bib              # Verified BibTeX bibliography
│   └── figures/                    # Reproducible TikZ/pgfplots vector figures
├── examples/
│   ├── popper_access_control.pl        # Real reversed Popper-PI example program
│   ├── popper_access_control_bias.pl   # Matching Popper bias.pl declarations
│   └── micro_ontology_templates.json   # Optional micro-ontology Logical English templates
├── src/predicate_naming/
│   ├── api.py                      # Public `rename_prolog_program` & `NamingResult` API
│   ├── cli.py                      # `predicate-name` CLI entry point
│   ├── __main__.py                 # `python -m predicate_naming` runner
│   ├── prolog.py                   # Prolog AST parser, anonymizer, swapper, SWI-Prolog runner
│   ├── schema.py                   # Unified BenchmarkItem / InventedPredicateRecord schema
│   ├── popper_runner.py            # Isolated subprocess runner for Popper
│   ├── meta_analyzer.py            # Symbolic meta-level, OWL 2 RL, & artifact analyzer
│   ├── symbolic_namer.py           # Zero-LLM joint variable + predicate namer
│   ├── eval_harness.py             # Tier 1 & Tier 2 SWI-Prolog round-trip evaluation harness
│   ├── llm_clients.py              # Disk-cached Gemini & Ollama REST clients + mock client
│   ├── llm_namer.py                # 7 LLM/neuro-symbolic presets + Functorial & BFO guardrails
│   ├── logical_english.py          # Deterministic Key -> Logical English gloss compiler
│   ├── roundtrip.py                # Tier 2 blind LLM reconstruction & SWI-Prolog verifier
│   └── gold_specs_part{1,2}.py     # 60 curated, executable gold Prolog programs
├── benchmarks/
│   ├── anonymized_gold/            # Benchmark A (dataset.json + 60 gold .pl programs)
│   └── popper_pi/                  # Benchmark B (dataset.json, run_summary.json, task suites)
├── results/
│   ├── phase2_symbolic_report.json # Machine-readable Phase 2 benchmark results
│   ├── phase3_ollama_qwen2.5-coder_7b.json  # Phase 3 7B + RQ2 ablations + 14B blind Tier 2
│   ├── phase3_ollama_qwen2.5-coder_14b.json # Phase 3 14B main modes + 14B blind Tier 2
│   └── phase3_key_plus_le_bench_b.json      # Phase 3 Key + Zero-Ontology LE Gloss Tier 2 results
├── scripts/
│   ├── build_anonymized_gold.py    # Builds & SWI-Prolog-verifies Benchmark A
│   ├── generate_popper_pi_tasks.py
│   ├── collect_popper_pi.py        # Runs Popper across tasks & samples extensions
│   ├── annotate_phase1_audit.py    # Applies audit taxonomy & computes corpus statistics
│   ├── run_phase2_eval.py          # Runs Phase 2 baselines & SWI-Prolog equivalence checks
│   ├── run_phase3_eval.py          # Runs Phase 3 Gemini/Ollama suites & Tier 2 round-trip
│   ├── eval_key_plus_le.py         # Runs Benchmark B Tier 2 for Short Key + LE Gloss
│   ├── analyze_phase3_results.py   # Reproduces all Phase 3 diagnostic & qualitative tables
│   ├── build_phase4_study.py       # Generates & SWI-Prolog-verifies Phase 4 study bundle
│   ├── analyze_phase4_study.py     # Statistical analyzer for Phase 4 human responses
│   └── build_paper_figures.py      # Generates paper/figures/*.tex from Phase 2-3 JSONs
├── study/                          # Phase 4 static web study (index.html, app.js, README.md)
├── tests/                          # Unit, CLI/API, & benchmark integrity tests (Phases 1-4)
└── third_party/                    # Local Popper / Metagol checkouts (gitignored)
```

---

## Development & Reproducibility Quickstart

Requires Python 3.12+ and [SWI-Prolog](https://www.swi-prolog.org/) (`swipl`). Compiling the paper requires LaTeX (`latexmk` / TeX Live / MacTeX).

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python pytest ruff -e .

# Run full unit, CLI/API, and benchmark integrity test suite
.venv/bin/pytest -v

# Regenerate vector figures and recompile the LaTeX manuscript
.venv/bin/python scripts/build_paper_figures.py
cd paper && latexmk -pdf -interaction=nonstopmode predicate_naming_paper.tex && latexmk -c

# Rebuild & SWI-Prolog-verify Benchmark A (anonymized_gold)
.venv/bin/python scripts/build_anonymized_gold.py

# Re-run Benchmark B (requires Popper dependencies: clingo, janus-swi, ortools, etc.)
.venv/bin/python scripts/generate_popper_pi_tasks.py
.venv/bin/python scripts/collect_popper_pi.py
```
