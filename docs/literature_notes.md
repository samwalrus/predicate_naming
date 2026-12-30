# Literature Notes: Automatic Predicate & Variable Naming

## 1. Predicate Invention & Naming in ILP

* **Muggleton (1987) — DUCE**; **Muggleton & Buntine (1988) — CIGOL**: Classical inverse-resolution systems that introduce anonymous predicates to compress clauses and query a **human oracle** to validate and name them.
* **Stahl (1993, ECML; 1996, *Advances in ILP*)**: Taxonomies of predicate invention as bias shift; discusses argument determination and interactive oracle naming.
* **Muggleton, Schmid, Zeller, Tamaddoni-Nezhad, & Besold (2018, *Machine Learning*)** — *"Ultra-strong machine learning: comprehensibility of programs learned with ILP"* (building on Schmid et al., 2016/2017): Compares meaningful ("public") vs. anonymous ("private", e.g., `p1/2`) predicate namespaces. Demonstrates that meaningful names improve human comprehension and that **human naming time** serves as a quantitative cognitive proxy for program comprehensibility.
* **Gentili, Ribeiro, Riguzzi, & Inoue (2025)** — *"Predicate Renaming via Large Language Models"* ([arXiv:2510.25517](https://arxiv.org/abs/2510.25517)): Directly addresses post-hoc automatic renaming of unnamed/placeholder predicates in learned ILP rules using LLMs.
* **Yu, Huang, Hsu, Ku, & Kang (2026)** — *"ADVENT: LLM-Driven Automatic Predicate Invention for ILP"* ([arXiv:2607.01585](https://arxiv.org/abs/2607.01585)): Pairs LLM abductive generation with Prolog deductive verification so invented predicates are generated *with* meaningful names and definitions jointly.

## 2. Adjacent ML / PL / SE Literature

* **Ellis et al. (2021) — DreamCoder**: Wake-sleep library learning that discovers anonymous lambda abstractions via program compression.
* **Grand et al. (2024, ICLR) — LILO**: Combines LLM synthesis, *Stitch* compression, and **AutoDoc** (LLM naming + docstrings for invented abstractions). Ablations show that removing semantic names causes major downstream performance drops (>30 points on REGEX) because agents stop effectively reusing unnamed abstractions.
* **Raychev, Vechev, & Krause (2015, POPL) — JSNice**: Jointly predicts variable names and types for minified JavaScript via Conditional Random Fields over dependency graphs—structurally analogous to Horn-clause unification graphs.
* **Chen, Lacomis, Schwartz, Le Goues, Neubig, & Vasilescu (2022, USENIX Security) — DIRTY**: Transformer-based joint prediction of variable names and types from stripped/decompiled C code; shows joint name+type prediction improves both.
* **Allamanis et al.; Alon et al. (code2seq)**: Neural method-name prediction from ASTs and call sites.

## 3. How Humans Name Things (Cognitive Science, Linguistics, & SE)

* **Rosch et al. (1976) — Basic-Level Categories & Prototypes**: Humans preferentially name concepts at the *basic level* (maximizing within-category similarity and between-category distinctiveness per unit of cognitive effort).
* **Kemp & Regier (2012, *Science*) — Kinship & Communicative Efficiency** (plus **Gibson et al., 2019**; **Zaslavsky et al., 2018**): Cross-linguistic kinship systems (relational predicates!) lie near an optimal Pareto frontier trading off **simplicity (compressibility)** and **informativeness**.
* **Frank & Goodman (2012) — Rational Speech Act (RSA)** & **Gricean Pragmatics**: Naming is contrastive and context-dependent; speakers choose labels that distinguish referents from relevant distractors while minimizing utterance cost.
* **Gentner & Kurtz (2005) — Relational Categories**: Relational categories (*parent*, *bridge*, *catalyst*) are defined by external roles and structural alignment rather than intrinsic perceptual features.
* **Langacker (Cognitive Grammar)** & **Fillmore (Frame Semantics / FrameNet)**: Relational naming encodes **construal / perspective** (trajector vs. landmark) over underlying semantic frames and thematic roles (e.g., `{Seller, Buyer, Goods}` realized as `buy` vs. `sell`).
* **Guarino & Welty (OntoClean)**: Formal ontology distinction between **rigid sortals** (base types like `Person`) and **anti-rigid relational roles** (`Seller`, `Ancestor`).
* **Clark & Wilkes-Gibbs (1986)**; **Brennan & Clark (1996, *Conceptual Pacts*)**; **Hawkins et al. (2020)**: Novel concept naming is an iterative collaborative compression process from verbose compositional descriptions to short conventions.
* **McCarthy, Hawkins, Wang, Holdaway, & Fan (2021)** — *"Learning to Communicate about Shared Procedural Abstractions"*: Human pairs in block-tower tasks spontaneously chunk repeated sub-procedures and invent shorthand names for them.
* **Feitelson, Mizrahi, Noy, Ben Shabat, Eliyahu, & Sheffer (2022, *IEEE TSE*)** — *"How Developers Choose Names"*: Empirical study ($N = 334$) finding very low exact-match generation consensus (**6.9% median**) despite high comprehension agreement; proposes a 3-step cognitive naming model (select concepts → choose words → assemble) that improved judge-rated name quality 2:1.

## 4. Prolog Relational Naming & Higher-Order Reordering

* **Markus Triska (*The Power of Prolog*)** & **Richard O'Keefe (*The Craft of Prolog*)**: Relational naming convention using underscore-separated argument roles (`list_length/2`, `parent_child/2`, `ancestor_descendant/2`) to avoid procedural verb directionality and document argument order; pluralization (`X`/`Xs`), state threading (`S0, S1, S`), and `_` for singletons.
* **SWI-Prolog `library(yall)` / `library(lambda)`**: Higher-order lambda expressions (`[Buyer, Seller, Item] >> seller_buyer_item(Seller, Buyer, Item)`) decouple a predicate's canonical relational signature from argument ordering at call sites.

## 5. Formal Ontology, BFO, & Limits of Automated Ontology Creation

* **Arp, Smith, & Spear (2015, MIT Press)** — *Building Ontologies with Basic Formal Ontology*: Establishes **Basic Formal Ontology (BFO, ISO/IEC 21838-2)** and **Ontological Realism**—ontologies represent mind-independent reality rather than mere linguistic usage. Enforces strict upper-level disjointness (**continuants** vs. **occurrents**, **rigid bearers** vs. **dependent roles** such as `Seller`/`Buyer`), requires Aristotelian **genus + differentia** definitions, and rejects arbitrary disjunctive groupings (e.g., `short_or_roof_closed_car`) as genuine universals—providing a formal theoretical basis for **RQ4 (nameability vs. compression artifacts)**.
* **Landgrebe & Smith (2022, Routledge)** — *Why Machines Will Never Rule the World: Artificial Intelligence without Fear*: Argues that biological intelligence operates in open-ended, non-ergodic complex dynamic systems beyond exhaustive mathematical capture, whereas statistical AI / LLMs execute syntactic pattern matching over training distributions without grounded semantics—and warns against benchmark contamination and Goodhart's Law when evaluating AI understanding.
* **Smith & NCOR (BFO + LLM Ontology Engineering Studies)** (see also Barry Smith's [YouTube lectures](https://www.youtube.com/@BarrySmithOntology/videos)): Documents systematic failure modes of unconstrained LLM ontology creation—confusing lexical co-occurrence with formal ontological subsumption, violating upper-level disjointness constraints, generating fluent but logically circular definitions, hallucinating axioms, and producing fragmented bottom-up "hairball" taxonomies. Concludes that LLMs should operate only as assistants inside **formal symbolic guardrails** (disjointness checks, formal logic verification) with human-in-the-loop curation.
* **OWL 2 RL / Description Logic Correspondence to ILP Predicate Invention**: Horn-clause predicate invention maps directly onto standard ontology constructors—`rdfs:subClassOf` / `rdfs:subPropertyOf` unions, `owl:inverseOf` (mirroring Popper's frequent argument reversals), `owl:SymmetricProperty`, `owl:propertyChainAxiom`, existential/intersection defined classes (`C ≡ ∃R.D`, `C ≡ A ⊓ B`), and reified n-ary events—while `bias.pl` `type(...)` declarations act as `rdfs:domain`/`rdfs:range` axioms whose violations expose ontologically incoherent artifacts (e.g., `piece` vs. `state` clashes).
