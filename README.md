# Automatic Predicate & Variable Naming in Predicate Invention

Research workspace investigating **automatic naming of invented predicates and clause variables** in Inductive Logic Programming (ILP), grounded in relational Prolog conventions, type/role structure, and cognitive science theories of human naming.

## Core Thesis & Research Questions

Traditional ILP systems (e.g., Popper, Metagol, Aleph) output learned Horn clauses with opaque invented predicate symbols (`inv1/2`, `p1/2`) and alpha-equivalent positional variables (`A, B, C, D`). In untyped, positional languages like Prolog, variable names and relational predicate names carry both **implicit type/role documentation** and **join-tracking cues**.

This project investigates four research questions:

1. **RQ1 (Joint vs. Predicate-Only Naming):** Does jointly naming **clause variables and invented predicates** (leveraging type/role propagation) outperform renaming predicates in isolation?
2. **RQ2 (Information Signals):** What is the relative value of:
   - **Intension** (the defining clause(s) of `inv_k`),
   - **Type/role metadata** (e.g., Popper's `bias.pl` `type(...)` declarations),
   - **Pragmatic / call-site context** (parent clauses and sibling predicates), and
   - **Extension** (sampled positive/negative ground tuples)?
3. **RQ3 (Naming Styles & Relational Conventions):** How do **relational role-compound names** (`ancestor_descendant/2`, `seller_buyer_item/3`, following Markus Triska's relational Prolog style) compare against **concise lexical/verb names** (`ancestor/2`, `sell/3`) on directionality, human comprehension, and bug detection?
4. **RQ4 (Nameability & Hallucination):** How often do ILP-invented predicates correspond to coherent, nameable human concepts vs. syntactic compression artifacts—and how often do LLMs hallucinate overly specific constraints?

---

## Repository Structure

```text
predicate_naming/
├── README.md                  # Research plan and quickstart
├── pyproject.toml             # Python package configuration
├── docs/
│   └── literature_notes.md    # Literature review (ILP, PL/SE, cognitive science)
├── src/
│   └── predicate_naming/      # Symbolic role propagation, LLM pipelines, evaluators
├── benchmarks/
│   ├── anonymized_gold/       # Human-written Prolog with stripped helper & var names
│   └── popper_pi/             # Real Popper predicate-invention outputs
├── scripts/                   # Benchmark runners and analysis scripts
├── study/                     # Phase 4 web questionnaire (CS students + Prolog forums)
├── tests/                     # Unit tests
└── third_party/               # Local copies of Popper and Metagol
```

---

## Systems & Baselines

1. **Raw ILP (`inv1(A, B)`):** Unmodified Popper output.
2. **Symbolic Type/Role Propagation (Zero-LLM):** Propagates `bias.pl` types and background predicate argument roles across unifications; applies Prolog heuristics (list pluralization `X`/`Xs`, singletons `_`, role-conflict tie-breaking); names `inv_k` via head role composition (`role1_role2/2`).
3. **Predicate-Only LLM Renaming:** Post-hoc predicate renaming baseline (cf. Gentili et al., 2025) leaving variables as `A, B, C`.
4. **Joint Variable + Predicate Naming:** Resolves clause variable roles first (seeded by symbolic propagation), then names `inv_k` using named variables, call-site context, and sampled groundings—comparing Feitelson's 3-step cognitive scaffold against unconstrained prompting and optional lambda/argument-order canonicalization.

---

## 4-Tier Evaluation Plan

Because human programmers only exact-match each other on identifier names ~6.9% of the time (Feitelson et al., 2022), evaluation relies on a 4-tier ladder rather than exact string match alone:

1. **Tier 1 — Lexical/Semantic Similarity & Argument-Swap Stress Test:** Sub-token F1, embedding similarity, and flipping `(A, B) -> (B, A)` in asymmetric predicates to verify directionality.
2. **Tier 2 — Round-Trip Faithfulness & Reuse (Automated Communicative Efficiency):** Give a separate blind LLM *only* the predicted signature and background vocabulary; measure logical equivalence / F1 of reconstructed clauses (catches hallucinated constraints, under-specification, and reversed arguments), plus LILO-style downstream reuse.
3. **Tier 3 — Human Behavioral Study (`study/`):** Within-subjects web quiz targeting both **CS students** (novices) and **Prolog community forums** (experts, e.g., SWI-Prolog Discourse / r/prolog), measuring:
   - Query prediction accuracy & time (Muggleton et al., 2018),
   - **Bug-spotting accuracy & speed** on subtle argument-swap and join-variable bugs,
   - Blind A/B naming-style preference.
4. **Tier 4 — Diagnostic Error Taxonomy:** Stratified audit of faithfulness, unification role-conflict resolution, and predicate nameability on real Popper outputs.

---

## Phased Roadmap

- **Phase 1:** Collect Benchmark A (`anonymized_gold`) and Benchmark B (`popper_pi`) across diverse ILP domains; audit raw Popper-invented predicates.
- **Phase 2:** Implement the zero-LLM symbolic type/role propagator and Tier 1–2 automated evaluation harness.
- **Phase 3:** Implement joint variable+predicate naming pipelines and run signal/style ablations.
- **Phase 4:** Build and deploy the static web study (`study/`) for CS students and Prolog forum users, then analyze novice vs. expert outcomes.
