# Phase 4: Human Behavioral Study (Prolog Predicate & Variable Naming)

A self-contained, zero-dependency static web study (~8–10 minutes) designed for both **university CS students** (novices) and **Prolog community forums** (SWI-Prolog Discourse, `r/prolog`, LP mailing lists).

Every task uses **real Popper 5.0 predicate-invention outputs** from Benchmark B (`benchmarks/popper_pi/dataset.json`) and cached `qwen2.5-coder:14b` outputs, with every query-prediction option and injected bug verified directly in isolated SWI-Prolog (`scripts/build_phase4_study.py`).

---

## Study Structure (Balanced 4×4 Latin Square)

Participants are assigned to one of 4 counterbalanced Latin-square groups (automatically at random, or deterministically via `?group=1` … `?group=4`):

1. **Background (4 questions):** Experience level (student/novice → expert/researcher), years of Prolog, recruitment source, and familiarity with relational `arg1_arg2` naming.
2. **Part 1 — Query Prediction (4 trials, 1 per condition):** Predict which ground query succeeds across `raw_ilp`, `predicate_only`, `neuro_symbolic`, and `neuro_symbolic_le` (with clickable deterministic Logical English gloss). Logs accuracy, reaction time (ms), confidence (1–5), and gloss inspection count/duration.
3. **Part 2 — Subtle Bug Spotting (4 trials, 1 per condition):** Locate subtle argument-swap or join-variable bugs (3 real buggy programs + 1 clean control) against a 1-sentence specification.
4. **Part 3 — Ontological Artifact Triage (3 trials):** Counterbalanced comparison of **unguarded LLM names** (`is_red_piece_with_contact`, `parent_child`) vs. **BFO-guarded names + LE warnings** (`artifact_type_clash_piece_or_state`, `artifact_overfit_father_or_mother`) on Popper's two real artifacts plus one coherent control.
5. **Part 4 — Blind Style Preference (2 trials):** Shuffled, blinded 4-way side-by-side comparison (`raw_ilp`, `predicate_only`, zero-LLM `symbolic_relational`, `neuro_symbolic_le`) for readability and bug-safety, plus optional qualitative feedback.

---

## Recommended Sample Size

Because Parts 1 & 2 use a **within-subjects 4×4 Latin square** (every participant serves as their own control across all four conditions):

- **Minimum pilot / workshop target:** **$N = 20\text{–}24$** (5–6 per group; detects large effects $d \ge 0.65$ at 80% power).
- **Strong journal / conference paper target:** **$N = 32\text{–}48$** (8–12 per group; $\ge 80\%$ power for medium-to-large effects $d \approx 0.45\text{–}0.55$—2–3× larger than Gentili et al.'s $N = 14$ human evaluation).
- **Novice vs. Expert comparison (ideal):** **$N \approx 32$ CS students** (8 per group via `?group=1..4`) **+ $N \approx 16\text{–}24$ Prolog forum experts** = **$N = 48\text{–}56$ total**.

---

## Preview & Deployment

### Local Preview (Zero Server Needed)
Open `study/index.html` directly in any browser (works offline via `study_data.js`), or run:
```bash
python3 -m http.server 8000 --directory study
# Visit http://localhost:8000/?group=1
```

### Hosting on GitHub Pages
Enable GitHub Pages on this repository (or copy `study/` into a `docs/` folder / Netlify Drop). For balanced university classes, distribute the four URLs evenly across rows/seating groups:
- `.../study/?group=1`
- `.../study/?group=2`
- `.../study/?group=3`
- `.../study/?group=4`

### Automatic Online Collection via Google Sheets (2-Minute Setup)
Out of the box, participants can download an anonymous `.json` / `.csv` file (or click **Copy JSON**). To enable **automatic background upload** straight into a private Google Sheet (with concurrency locking, duplicate protection, live summary columns, and zero participant login):

1. Open [sheets.new](https://sheets.new) to create a private Google Sheet (e.g., *"Prolog Naming Study Responses"*).
2. Click **Extensions → Apps Script**, delete any placeholder code, and paste the full contents of [`study/google_apps_script.gs`](google_apps_script.gs).
3. Click **Save**, then **Deploy → New deployment → Web app**:
   - **Execute as:** *Me*
   - **Who has access:** *Anyone*
4. Authorize when prompted and copy the **Web App URL** (ends with `/exec`).
5. Paste that URL into `SUBMIT_ENDPOINT` inside [`study/config.js`](config.js) (or share it with your assistant to wire up and run an automated end-to-end health & write test!).

Once `SUBMIT_ENDPOINT` is set, the study automatically saves each participant's anonymous response as soon as they finish (with a **Retry Submit** button and **Download JSON** backup). Your Sheet automatically gets clean readable columns (`submitted_at_utc`, `participant_id`, `latin_group`, `experience_level`, `years_prolog`, `recruitment_source`, `qp_score`, `bug_score`, `artifact_score`, `final_comment`, `payload_json`).

---

## Analyzing Collected Responses

In Google Sheets, click **File → Download → Comma Separated Values (.csv)** (e.g. `study/responses/sheets_export.csv`), or place individual `.json` files inside `study/responses/`, and run:
```bash
# Directly from a Google Sheets CSV export:
python3 scripts/analyze_phase4_study.py --input study/responses/sheets_export.csv --out results/phase4_human_study.json

# Or from a directory of downloaded .json files:
python3 scripts/analyze_phase4_study.py --input study/responses --out results/phase4_human_study.json
```
This prints per-condition accuracy, median reaction times, Logical English gloss usage rates, artifact rejection rates (unguarded vs. BFO-guarded), blind preference shares, novice-vs-expert breakdowns, and exact two-sided paired McNemar / Sign-test $p$-values.

---

## Ready-to-Post Recruitment Blurb (SWI-Prolog Discourse / `r/prolog`)

> **Short 8–10 min Prolog comprehension puzzle study (ILP predicate & variable naming)**
>
> We're researching how to automatically name invented helper predicates (`inv1`, `inv2`) and clause variables produced by Inductive Logic Programming systems like Popper—comparing raw outputs, LLM predicate-only renaming, Triska-style relational naming (`child_parent/2`), and deterministic Logical English glosses.
>
> The interactive study takes ~8–10 minutes (4 short query predictions, 4 bug-spotting puzzles, 3 concept-quality checks, and 2 style comparisons), requires no login or personal data, and gives you your score plus full explanations of every puzzle at the end!
>
> Link: `<hosted URL>` — feedback on Prolog naming idioms is especially welcome in the comment box at the end!
