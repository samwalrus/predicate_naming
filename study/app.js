/* Phase 4 Prolog Predicate & Variable Naming Behavioral Study App
 * Zero external dependencies; works offline (file://) or hosted (GitHub Pages).
 */
(function () {
  "use strict";

  const DATA = window.STUDY_DATA;
  const CFG = window.STUDY_CONFIG || {};
  const app = document.getElementById("app");
  const progressLabel = document.getElementById("progress-label");
  const progressFill = document.getElementById("progress-fill");

  if (!DATA) {
    app.innerHTML =
      '<div class="card"><h2>Study data missing</h2><p>Could not load <code>study_data.js</code>.</p></div>';
    return;
  }

  // Deterministic/URL-controllable 4x4 Latin square group assignment (0..3)
  function resolveLatinGroup() {
    const params = new URLSearchParams(window.location.search);
    const g = parseInt(params.get("group") || "", 10);
    if (g >= 1 && g <= 4) return g - 1;
    return Math.floor(Math.random() * 4);
  }

  function makeParticipantId() {
    const d = new Date();
    const ymd =
      d.getUTCFullYear().toString() +
      String(d.getUTCMonth() + 1).padStart(2, "0") +
      String(d.getUTCDate()).padStart(2, "0");
    const rand = Math.random().toString(36).slice(2, 6).toUpperCase();
    return `P-${ymd}-${rand}`;
  }

  function shuffle(arr) {
    const copy = arr.slice();
    for (let i = copy.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy;
  }

  function escHtml(s) {
    return String(s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function formatInlineBackticks(text) {
    return escHtml(text)
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/`([^`]+)`/g, '<code class="inline">$1</code>');
  }

  // Lightweight Prolog syntax highlighter
  function highlightPrologLine(line) {
    const escaped = escHtml(line);
    // Tokenize identifiers, operators, and punctuation safely
    return escaped.replace(
      /(:-|\\\+|&lt;=|=&lt;|&gt;=|==|\\==|\\=)|(\b[a-z][a-zA-Z0-9_]*)(?=\s*\()|(\b[A-Z_][a-zA-Z0-9_]*\b)|(\b[a-z][a-zA-Z0-9_]*\b)/g,
      function (m, op, pred, variable, atom) {
        if (op) return `<span class="tok-op">${op}</span>`;
        if (pred) return `<span class="tok-pred">${pred}</span>`;
        if (variable) return `<span class="tok-var">${variable}</span>`;
        if (atom) return `<span class="tok-atom">${atom}</span>`;
        return m;
      }
    );
  }

  function renderPrologBlock(title, code, numberedClauses) {
    const lines = code.trim().split("\n");
    const body = lines
      .map((ln, idx) => {
        const hi = highlightPrologLine(ln);
        if (numberedClauses) {
          return `<div class="clause-row"><span class="clause-num">Clause ${idx + 1}</span><span>${hi}</span></div>`;
        }
        return hi;
      })
      .join(numberedClauses ? "" : "\n");
    return `
      <div class="code-panel">
        <div class="code-header"><span>${escHtml(title)}</span><span>Prolog</span></div>
        <pre class="prolog">${body}</pre>
      </div>
    `;
  }

  // Build ordered trial queue for this participant's Latin-square group
  const latinGroup = resolveLatinGroup();
  const groupConds = DATA.latin_square[latinGroup]; // 4 conditions in balanced order

  const state = {
    participant_id: makeParticipantId(),
    study_version: DATA.version,
    latin_group: latinGroup + 1, // 1..4
    started_at_iso: new Date().toISOString(),
    completed_at_iso: null,
    background: null,
    query_prediction: [],
    bug_spotting: [],
    artifact_triage: [],
    style_preference: [],
    final_comment: "",
  };

  // Build flat screen sequence
  const screens = [{ type: "welcome" }];
  DATA.query_prediction.forEach((item, idx) => {
    screens.push({
      type: "qp",
      index: idx,
      total: DATA.query_prediction.length,
      condition: groupConds[idx],
      item,
    });
  });
  DATA.bug_spotting.forEach((item, idx) => {
    // Rotate Latin-square row by +1 across blocks so item-condition order varies cleanly
    const cond = DATA.latin_square[(latinGroup + 1) % 4][idx];
    screens.push({
      type: "bug",
      index: idx,
      total: DATA.bug_spotting.length,
      condition: cond,
      item,
    });
  });
  DATA.artifact_triage.forEach((item, idx) => {
    const arm = item.group_variant_map[latinGroup];
    screens.push({
      type: "artifact",
      index: idx,
      total: DATA.artifact_triage.length,
      arm,
      item,
    });
  });
  DATA.style_preference.forEach((item, idx) => {
    screens.push({
      type: "pref",
      index: idx,
      total: DATA.style_preference.length,
      item,
    });
  });
  screens.push({ type: "done" });

  let stepIdx = 0;

  function updateProgress() {
    const totalTasks = screens.length - 2; // exclude welcome & done
    if (stepIdx === 0) {
      progressLabel.textContent = "Welcome";
      progressFill.style.width = "0%";
    } else if (stepIdx >= screens.length - 1) {
      progressLabel.textContent = "Complete";
      progressFill.style.width = "100%";
    } else {
      progressLabel.textContent = `Task ${stepIdx} / ${totalTasks}`;
      progressFill.style.width = `${Math.round((stepIdx / totalTasks) * 100)}%`;
    }
  }

  function renderGlossWidget(glosses, defaultOpen, onTrack) {
    if (!glosses || !glosses.length) return "";
    const hasArtifact = glosses.some((g) => g.artifact_warning);
    const itemsHtml = glosses
      .map((g) => {
        const badge = g.artifact_warning
          ? '<div class="le-artifact-badge">BFO Ontological Artifact Warning</div>'
          : "";
        return `
          <div class="le-entry">
            ${badge}
            <div class="le-key">${escHtml(g.signature)}</div>
            <p class="le-text">${formatInlineBackticks(g.logical_english)}</p>
          </div>
        `;
      })
      .join("");
    const openStyle = defaultOpen ? "" : "display:none;";
    const arrow = defaultOpen ? "Hide ▲" : "Show ▼";
    const title = hasArtifact
      ? "Logical English Gloss & Structural Warning (Deterministic)"
      : "Logical English Gloss (Click to inspect helper meaning)";
    setTimeout(() => {
      const btn = document.getElementById("le-toggle-btn");
      const body = document.getElementById("le-body");
      if (!btn || !body) return;
      let isOpen = !!defaultOpen;
      let openedAt = isOpen ? performance.now() : null;
      if (isOpen && onTrack) onTrack.opened();
      btn.addEventListener("click", () => {
        isOpen = !isOpen;
        body.style.display = isOpen ? "block" : "none";
        btn.querySelector(".le-arrow").textContent = isOpen ? "Hide ▲" : "Show ▼";
        if (isOpen) {
          openedAt = performance.now();
          if (onTrack) onTrack.opened();
        } else if (openedAt !== null) {
          if (onTrack) onTrack.addMs(performance.now() - openedAt);
          openedAt = null;
        }
      });
      if (onTrack) {
        onTrack.flush = () => {
          if (isOpen && openedAt !== null) {
            onTrack.addMs(performance.now() - openedAt);
            openedAt = null;
          }
        };
      }
    }, 0);

    return `
      <div class="le-box">
        <button type="button" class="le-toggle" id="le-toggle-btn">
          <span>${escHtml(title)}</span>
          <span class="le-arrow">${arrow}</span>
        </button>
        <div class="le-body" id="le-body" style="${openStyle}">
          ${itemsHtml}
        </div>
      </div>
    `;
  }

  function renderWelcome() {
    app.innerHTML = `
      <div class="card">
        <span class="section-tag">Welcome &middot; ~8–10 Minutes</span>
        <h1>How Should Machines Name Invented Logic Rules?</h1>
        <p>
          Inductive Logic Programming (ILP) systems like <strong>Popper</strong> automatically learn
          Prolog rules from data—and even invent new helper predicates (<code class="inline">inv1</code>,
          <code class="inline">inv2</code>). In this short study, you will complete <strong>13 quick tasks</strong>
          (11 scored puzzles + 2 side-by-side style comparisons):
        </p>
        <ul>
          <li><strong>Part 1 (4 items):</strong> Predict which Prolog query succeeds on a small set of facts.</li>
          <li><strong>Part 2 (4 items):</strong> Spot a subtle logic bug (or confirm no bug exists).</li>
          <li><strong>Part 3 (3 items):</strong> Decide whether an invented helper is a reusable concept or an overfit artifact.</li>
          <li><strong>Part 4 (2 items):</strong> Pick your preferred naming style side-by-side.</li>
        </ul>
        <div class="callout">
          <strong>Privacy &amp; Ethics:</strong> Participation is completely voluntary and anonymous.
          No names, emails, or IP addresses are collected. At the end, you will see your personal score
          and detailed explanations of every puzzle!
        </div>

        <h3>Quick Background (4 Questions)</h3>
        <div class="form-grid">
          <div class="field">
            <label for="bg-level">Prolog / Logic Programming Experience</label>
            <select id="bg-level">
              <option value="">-- Select --</option>
              <option value="novice_student">CS Student / Novice (learning Prolog)</option>
              <option value="intermediate">Intermediate Prolog programmer</option>
              <option value="expert">Experienced Prolog / LP practitioner</option>
              <option value="researcher">ILP / Formal Ontology / AI researcher</option>
            </select>
          </div>
          <div class="field">
            <label for="bg-years">Years Using Prolog</label>
            <select id="bg-years">
              <option value="">-- Select --</option>
              <option value="lt_1">Less than 1 year</option>
              <option value="1_to_3">1 – 3 years</option>
              <option value="3_to_10">3 – 10 years</option>
              <option value="gt_10">10+ years</option>
            </select>
          </div>
          <div class="field">
            <label for="bg-source">Where did you find this study?</label>
            <select id="bg-source">
              <option value="">-- Select --</option>
              <option value="university_class">University CS class / coursework</option>
              <option value="swi_discourse">SWI-Prolog Discourse forum</option>
              <option value="reddit_prolog">r/prolog or online community</option>
              <option value="colleague_other">Colleague / mailing list / other</option>
            </select>
          </div>
          <div class="field">
            <label for="bg-rel">Familiarity with relational naming (e.g. parent_child/2)</label>
            <select id="bg-rel">
              <option value="">-- Select --</option>
              <option value="never">Never seen it before</option>
              <option value="heard">Familiar with the convention</option>
              <option value="regular">Use it regularly in Prolog</option>
            </select>
          </div>
        </div>

        <div class="actions">
          <span class="muted">Participant ID: <code class="inline">${state.participant_id}</code> &middot; Group ${state.latin_group}</span>
          <button class="btn btn-primary" id="start-btn" disabled>Start Study &rarr;</button>
        </div>
      </div>
    `;

    const fields = ["bg-level", "bg-years", "bg-source", "bg-rel"].map((id) =>
      document.getElementById(id)
    );
    const startBtn = document.getElementById("start-btn");
    const checkReady = () => {
      startBtn.disabled = !fields.every((f) => f.value !== "");
    };
    fields.forEach((f) => f.addEventListener("change", checkReady));
    startBtn.addEventListener("click", () => {
      state.background = {
        experience_level: fields[0].value,
        years_prolog: fields[1].value,
        recruitment_source: fields[2].value,
        relational_naming_familiarity: fields[3].value,
      };
      nextScreen();
    });
  }

  function renderQueryPrediction(scr) {
    const t0 = performance.now();
    const { item, condition, index, total } = scr;
    const variant = item.variants[condition];
    const showGloss = condition === "neuro_symbolic_le";
    const displayedOptions = shuffle(item.options);

    const glossTracker = {
      count: 0,
      ms: 0,
      opened() {
        this.count += 1;
      },
      addMs(dt) {
        this.ms += Math.round(dt);
      },
      flush: () => {},
    };

    let selectedQuery = null;
    let confidence = 3;

    app.innerHTML = `
      <div class="card">
        <span class="section-tag">Part 1: Query Prediction (${index + 1} / ${total}) &middot; ${escHtml(item.domain)}</span>
        <h2>${escHtml(item.title)}</h2>
        <p class="muted">${formatInlineBackticks(item.fact_glossary)}</p>

        ${renderPrologBlock("Knowledge Base (Facts)", item.facts, false)}
        ${renderPrologBlock("Learned Prolog Rules", variant.program, false)}
        ${showGloss ? renderGlossWidget(variant.glosses, false, glossTracker) : ""}

        <h3>Which single query succeeds (<code class="inline">true</code>) under the facts and rules above?</h3>
        <div class="options-list" id="opt-list">
          ${displayedOptions
            .map(
              (o, i) => `
            <button type="button" class="option-btn" data-idx="${i}">
              <span class="option-code">?- ${escHtml(o.query)}.</span>
            </button>`
            )
            .join("")}
        </div>

        <div class="confidence-row">
          <span class="muted"><strong>Confidence:</strong> (1 = guessing, 5 = certain)</span>
          <div class="conf-pills" id="conf-pills">
            ${[1, 2, 3, 4, 5]
              .map(
                (n) =>
                  `<button type="button" class="conf-pill ${n === 3 ? "selected" : ""}" data-c="${n}">${n}</button>`
              )
              .join("")}
          </div>
        </div>

        <div class="actions">
          <span class="muted">Take the time you need—both accuracy and speed are recorded.</span>
          <button class="btn btn-primary" id="next-btn" disabled>Continue &rarr;</button>
        </div>
      </div>
    `;

    const nextBtn = document.getElementById("next-btn");
    document.querySelectorAll("#opt-list .option-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("#opt-list .option-btn").forEach((b) => b.classList.remove("selected"));
        btn.classList.add("selected");
        selectedQuery = displayedOptions[parseInt(btn.dataset.idx, 10)];
        nextBtn.disabled = false;
      });
    });

    document.querySelectorAll("#conf-pills .conf-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("#conf-pills .conf-pill").forEach((b) => b.classList.remove("selected"));
        btn.classList.add("selected");
        confidence = parseInt(btn.dataset.c, 10);
      });
    });

    nextBtn.addEventListener("click", () => {
      glossTracker.flush();
      const rtMs = Math.round(performance.now() - t0);
      state.query_prediction.push({
        item_id: item.id,
        source_id: item.source_id,
        condition,
        selected_query: selectedQuery.query,
        correct_query: item.options.find((o) => o.is_correct).query,
        is_correct: !!selectedQuery.is_correct,
        reaction_time_ms: rtMs,
        confidence,
        gloss_available: showGloss,
        gloss_open_count: glossTracker.count,
        gloss_open_ms: glossTracker.ms,
      });
      nextScreen();
    });
  }

  function renderBugSpotting(scr) {
    const t0 = performance.now();
    const { item, condition, index, total } = scr;
    const variant = item.variants[condition];
    const showGloss = condition === "neuro_symbolic_le";

    const glossTracker = {
      count: 0,
      ms: 0,
      opened() {
        this.count += 1;
      },
      addMs(dt) {
        this.ms += Math.round(dt);
      },
      flush: () => {},
    };

    let selectedVal = null;
    let confidence = 3;

    app.innerHTML = `
      <div class="card">
        <span class="section-tag">Part 2: Subtle Bug Spotting (${index + 1} / ${total}) &middot; ${escHtml(item.domain)}</span>
        <h2>${escHtml(item.title)}</h2>
        <div class="callout">
          <strong>Intended Specification:</strong> ${formatInlineBackticks(item.specification)}
        </div>

        ${renderPrologBlock("Candidate Prolog Program (Numbered Clauses)", variant.program, true)}
        ${showGloss ? renderGlossWidget(variant.glosses, false, glossTracker) : ""}

        <h3>Does this program contain a logic bug (e.g., swapped arguments or a broken variable join)?</h3>
        <div class="options-list" id="opt-list">
          ${item.options
            .map(
              (o) => `
            <button type="button" class="option-btn" data-val="${escHtml(o.value)}">
              <span>${escHtml(o.label)}</span>
            </button>`
            )
            .join("")}
        </div>

        <div class="confidence-row">
          <span class="muted"><strong>Confidence:</strong> (1 = guessing, 5 = certain)</span>
          <div class="conf-pills" id="conf-pills">
            ${[1, 2, 3, 4, 5]
              .map(
                (n) =>
                  `<button type="button" class="conf-pill ${n === 3 ? "selected" : ""}" data-c="${n}">${n}</button>`
              )
              .join("")}
          </div>
        </div>

        <div class="actions">
          <span class="muted">Note: some programs may have no bug at all.</span>
          <button class="btn btn-primary" id="next-btn" disabled>Continue &rarr;</button>
        </div>
      </div>
    `;

    const nextBtn = document.getElementById("next-btn");
    document.querySelectorAll("#opt-list .option-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("#opt-list .option-btn").forEach((b) => b.classList.remove("selected"));
        btn.classList.add("selected");
        selectedVal = btn.dataset.val;
        nextBtn.disabled = false;
      });
    });

    document.querySelectorAll("#conf-pills .conf-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("#conf-pills .conf-pill").forEach((b) => b.classList.remove("selected"));
        btn.classList.add("selected");
        confidence = parseInt(btn.dataset.c, 10);
      });
    });

    nextBtn.addEventListener("click", () => {
      glossTracker.flush();
      const rtMs = Math.round(performance.now() - t0);
      state.bug_spotting.push({
        item_id: item.id,
        source_id: item.source_id,
        condition,
        selected_value: selectedVal,
        correct_value: item.correct_value,
        is_correct: selectedVal === item.correct_value,
        reaction_time_ms: rtMs,
        confidence,
        gloss_available: showGloss,
        gloss_open_count: glossTracker.count,
        gloss_open_ms: glossTracker.ms,
      });
      nextScreen();
    });
  }

  function renderArtifactTriage(scr) {
    const t0 = performance.now();
    const { item, arm, index, total } = scr;
    const variant = item.variants[arm];
    const hasGloss = variant.glosses && variant.glosses.length > 0;

    const glossTracker = {
      count: 0,
      ms: 0,
      opened() {
        this.count += 1;
      },
      addMs(dt) {
        this.ms += Math.round(dt);
      },
      flush: () => {},
    };

    let verdict = null;

    app.innerHTML = `
      <div class="card">
        <span class="section-tag">Part 3: Concept Quality &amp; Artifact Triage (${index + 1} / ${total}) &middot; ${escHtml(item.domain)}</span>
        <h2>${escHtml(item.title)}</h2>
        <p class="muted">${formatInlineBackticks(item.context)}</p>

        ${renderPrologBlock("Machine-Learned Program with Invented Helper", variant.program, true)}
        ${hasGloss ? renderGlossWidget(variant.glosses, true, glossTracker) : ""}

        <h3>Would you approve the invented helper predicate for a shared, reusable domain library?</h3>
        <div class="options-list" id="opt-list">
          <button type="button" class="option-btn" data-v="approve">
            <span><strong>Approve</strong> — coherent, well-typed reusable concept</span>
          </button>
          <button type="button" class="option-btn" data-v="reject">
            <span><strong>Reject</strong> — structural / type-clash / overfit artifact</span>
          </button>
          <button type="button" class="option-btn" data-v="unsure">
            <span><strong>Unsure</strong> — cannot tell from this snippet</span>
          </button>
        </div>

        <div class="field" style="margin-bottom:16px;">
          <label for="art-reason">Optional brief reason (1 sentence):</label>
          <input type="text" id="art-reason" placeholder="e.g., mixes Piece and State, or clean disjunction..." />
        </div>

        <div class="actions">
          <span class="muted">Inspect types and variable links carefully.</span>
          <button class="btn btn-primary" id="next-btn" disabled>Continue &rarr;</button>
        </div>
      </div>
    `;

    const nextBtn = document.getElementById("next-btn");
    document.querySelectorAll("#opt-list .option-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("#opt-list .option-btn").forEach((b) => b.classList.remove("selected"));
        btn.classList.add("selected");
        verdict = btn.dataset.v;
        nextBtn.disabled = false;
      });
    });

    nextBtn.addEventListener("click", () => {
      glossTracker.flush();
      const rtMs = Math.round(performance.now() - t0);
      const reason = (document.getElementById("art-reason").value || "").trim();
      state.artifact_triage.push({
        item_id: item.id,
        source_id: item.source_id,
        arm, // "unguarded" vs "guarded"
        system_label: variant.label,
        verdict,
        gold_verdict: item.gold_verdict,
        is_correct: verdict === item.gold_verdict,
        reaction_time_ms: rtMs,
        reason,
        gloss_open_ms: glossTracker.ms,
      });
      nextScreen();
    });
  }

  function renderPreference(scr) {
    const t0 = performance.now();
    const { item, index, total } = scr;
    const shuffled = shuffle(item.candidates);
    const labels = ["Style A", "Style B", "Style C", "Style D"];

    app.innerHTML = `
      <div class="card">
        <span class="section-tag">Part 4: Blind Style Comparison (${index + 1} / ${total})</span>
        <h2>${escHtml(item.title)}</h2>
        <p>${formatInlineBackticks(item.prompt)}</p>

        <div class="pref-grid">
          ${shuffled
            .map((cand, i) => {
              const glossNote =
                cand.glosses && cand.glosses.length
                  ? `<div style="padding:10px 14px;background:#f8fbff;border-top:1px solid #dbeafe;font-size:0.86rem;">
                       <strong>Attached Logical English Gloss:</strong>
                       <div style="white-space:pre-wrap;margin-top:4px;color:#1e293b;">${formatInlineBackticks(cand.glosses[0].logical_english)}</div>
                     </div>`
                  : "";
              return `
                <div class="pref-card">
                  <div class="pref-card-head">
                    <span>${labels[i]}</span>
                  </div>
                  <pre class="prolog" style="border-radius:0;">${cand.program
                    .trim()
                    .split("\n")
                    .map(highlightPrologLine)
                    .join("\n")}</pre>
                  ${glossNote}
                </div>
              `;
            })
            .join("")}
        </div>

        <div class="form-grid">
          <div class="field">
            <label for="pref-read">Most Readable (#1 choice)</label>
            <select id="pref-read">
              <option value="">-- Select --</option>
              ${labels.map((l, i) => `<option value="${i}">${l}</option>`).join("")}
            </select>
          </div>
          <div class="field">
            <label for="pref-safe">Safest Against Argument-Order Bugs (#1 choice)</label>
            <select id="pref-safe">
              <option value="">-- Select --</option>
              ${labels.map((l, i) => `<option value="${i}">${l}</option>`).join("")}
            </select>
          </div>
        </div>

        ${
          index === total - 1
            ? `<div class="field" style="margin-bottom:16px;">
                 <label for="final-comment">Optional feedback on Prolog naming idioms or the Logical English glosses:</label>
                 <textarea id="final-comment" rows="3" placeholder="Any thoughts on arg1_arg2 conventions, variable names, or glosses..."></textarea>
               </div>`
            : ""
        }

        <div class="actions">
          <span class="muted">Systems are blinded and shuffled randomly.</span>
          <button class="btn btn-primary" id="next-btn" disabled>${
            index === total - 1 ? "Finish & See Results &rarr;" : "Continue &rarr;"
          }</button>
        </div>
      </div>
    `;

    const selRead = document.getElementById("pref-read");
    const selSafe = document.getElementById("pref-safe");
    const nextBtn = document.getElementById("next-btn");
    const check = () => {
      nextBtn.disabled = selRead.value === "" || selSafe.value === "";
    };
    selRead.addEventListener("change", check);
    selSafe.addEventListener("change", check);

    nextBtn.addEventListener("click", () => {
      const rIdx = parseInt(selRead.value, 10);
      const sIdx = parseInt(selSafe.value, 10);
      state.style_preference.push({
        item_id: item.id,
        displayed_order: shuffled.map((c) => c.system),
        most_readable_system: shuffled[rIdx].system,
        most_safe_system: shuffled[sIdx].system,
        reaction_time_ms: Math.round(performance.now() - t0),
      });
      const commentBox = document.getElementById("final-comment");
      if (commentBox) state.final_comment = commentBox.value.trim();
      nextScreen();
    });
  }

  function toCsvRow(fields) {
    return fields
      .map((v) => {
        const s = v === null || v === undefined ? "" : String(v);
        return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
      })
      .join(",");
  }

  function buildCsv() {
    const header = [
      "participant_id",
      "latin_group",
      "experience_level",
      "years_prolog",
      "recruitment_source",
      "task_type",
      "item_id",
      "condition_or_arm",
      "is_correct",
      "reaction_time_ms",
      "confidence",
      "gloss_open_count",
      "gloss_open_ms",
      "response",
    ];
    const rows = [toCsvRow(header)];
    const bg = state.background || {};
    state.query_prediction.forEach((r) => {
      rows.push(
        toCsvRow([
          state.participant_id,
          state.latin_group,
          bg.experience_level,
          bg.years_prolog,
          bg.recruitment_source,
          "query_prediction",
          r.item_id,
          r.condition,
          r.is_correct,
          r.reaction_time_ms,
          r.confidence,
          r.gloss_open_count,
          r.gloss_open_ms,
          r.selected_query,
        ])
      );
    });
    state.bug_spotting.forEach((r) => {
      rows.push(
        toCsvRow([
          state.participant_id,
          state.latin_group,
          bg.experience_level,
          bg.years_prolog,
          bg.recruitment_source,
          "bug_spotting",
          r.item_id,
          r.condition,
          r.is_correct,
          r.reaction_time_ms,
          r.confidence,
          r.gloss_open_count,
          r.gloss_open_ms,
          r.selected_value,
        ])
      );
    });
    state.artifact_triage.forEach((r) => {
      rows.push(
        toCsvRow([
          state.participant_id,
          state.latin_group,
          bg.experience_level,
          bg.years_prolog,
          bg.recruitment_source,
          "artifact_triage",
          r.item_id,
          r.arm,
          r.is_correct,
          r.reaction_time_ms,
          "",
          "",
          r.gloss_open_ms,
          r.verdict,
        ])
      );
    });
    return rows.join("\n") + "\n";
  }

  function downloadFile(filename, content, mime) {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  function renderDone() {
    state.completed_at_iso = new Date().toISOString();
    const qpCorrect = state.query_prediction.filter((r) => r.is_correct).length;
    const bugCorrect = state.bug_spotting.filter((r) => r.is_correct).length;
    const artCorrect = state.artifact_triage.filter((r) => r.is_correct).length;
    const totalCorrect = qpCorrect + bugCorrect + artCorrect;
    const totalScored =
      state.query_prediction.length + state.bug_spotting.length + state.artifact_triage.length;

    const jsonPayload = JSON.stringify(state, null, 2);
    const hasEndpoint = Boolean(CFG.SUBMIT_ENDPOINT && CFG.SUBMIT_ENDPOINT.trim());

    const qpDebrief = state.query_prediction
      .map((r) => {
        const meta = DATA.query_prediction.find((it) => it.id === r.item_id);
        return `
          <div class="debrief-item">
            <div>
              <strong>${escHtml(meta.title)}</strong>
              <span class="muted">(${escHtml(r.condition)} &middot; ${(r.reaction_time_ms / 1000).toFixed(1)}s)</span>
              <span class="${r.is_correct ? "badge-ok" : "badge-miss"}">${r.is_correct ? "Correct" : "Missed"}</span>
            </div>
            <p class="muted" style="margin:6px 0 0;">${formatInlineBackticks(meta.explanation)}</p>
          </div>`;
      })
      .join("");

    const bugDebrief = state.bug_spotting
      .map((r) => {
        const meta = DATA.bug_spotting.find((it) => it.id === r.item_id);
        return `
          <div class="debrief-item">
            <div>
              <strong>${escHtml(meta.title)}</strong>
              <span class="muted">(${escHtml(r.condition)} &middot; ${(r.reaction_time_ms / 1000).toFixed(1)}s)</span>
              <span class="${r.is_correct ? "badge-ok" : "badge-miss"}">${r.is_correct ? "Correct" : "Missed"}</span>
            </div>
            <p class="muted" style="margin:6px 0 0;">${formatInlineBackticks(meta.explanation)}</p>
          </div>`;
      })
      .join("");

    const artDebrief = state.artifact_triage
      .map((r) => {
        const meta = DATA.artifact_triage.find((it) => it.id === r.item_id);
        return `
          <div class="debrief-item">
            <div>
              <strong>${escHtml(meta.title)}</strong>
              <span class="muted">(${escHtml(r.arm)} &middot; your vote: ${escHtml(r.verdict)})</span>
              <span class="${r.is_correct ? "badge-ok" : "badge-miss"}">${r.is_correct ? "Matched Audit" : "Differs"}</span>
            </div>
            <p class="muted" style="margin:6px 0 0;">${formatInlineBackticks(meta.explanation)}</p>
          </div>`;
      })
      .join("");

    app.innerHTML = `
      <div class="card">
        <span class="section-tag">Study Complete &middot; Thank You!</span>
        <h2>Your Results &amp; Export</h2>
        <div class="summary-grid">
          <div class="stat-box">
            <div class="stat-label">Overall Score</div>
            <div class="stat-val">${totalCorrect} / ${totalScored}</div>
          </div>
          <div class="stat-box">
            <div class="stat-label">Query Prediction</div>
            <div class="stat-val">${qpCorrect} / ${state.query_prediction.length}</div>
          </div>
          <div class="stat-box">
            <div class="stat-label">Bug Spotting</div>
            <div class="stat-val">${bugCorrect} / ${state.bug_spotting.length}</div>
          </div>
          <div class="stat-box">
            <div class="stat-label">Artifact Triage</div>
            <div class="stat-val">${artCorrect} / ${state.artifact_triage.length}</div>
          </div>
        </div>

        <div class="callout ${hasEndpoint ? "" : "callout-ok"}" id="submit-status">
          <strong>Save or Submit Your Anonymous Response:</strong>
          ${
            hasEndpoint
              ? "Saving your anonymous response automatically..."
              : "Download your anonymous JSON file below and share it via the course dropbox / form link provided by the study organizer."
          }
        </div>

        <div class="actions" style="justify-content:flex-start;margin-bottom:10px;">
          ${hasEndpoint ? '<button class="btn btn-primary" id="btn-submit" disabled>Saving...</button>' : ""}
          <button class="btn ${hasEndpoint ? "btn-secondary" : "btn-primary"}" id="btn-json">Download JSON</button>
          <button class="btn btn-secondary" id="btn-csv">Download CSV</button>
          <button class="btn btn-secondary" id="btn-copy">Copy JSON to Clipboard</button>
        </div>
        <p class="muted" id="copy-msg"></p>
      </div>

      <div class="card">
        <h2>Answer Key &amp; Debrief</h2>
        <p class="muted">
          This study compares unrenamed Popper outputs (<code class="inline">raw_ilp</code>),
          predicate-only LLM renaming (<code class="inline">predicate_only</code>), and our
          neuro-symbolic relational + BFO-guarded naming with optional deterministic Logical English glosses.
        </p>
        <h3>Part 1 — Query Prediction</h3>
        ${qpDebrief}
        <h3 style="margin-top:18px;">Part 2 — Subtle Bug Spotting</h3>
        ${bugDebrief}
        <h3 style="margin-top:18px;">Part 3 — Ontological Artifact Triage</h3>
        ${artDebrief}
      </div>
    `;

    document.getElementById("btn-json").addEventListener("click", () => {
      downloadFile(`${state.participant_id}.json`, jsonPayload + "\n", "application/json");
    });
    document.getElementById("btn-csv").addEventListener("click", () => {
      downloadFile(`${state.participant_id}.csv`, buildCsv(), "text/csv");
    });
    document.getElementById("btn-copy").addEventListener("click", async () => {
      const msg = document.getElementById("copy-msg");
      try {
        await navigator.clipboard.writeText(jsonPayload);
        msg.textContent = "Copied anonymous JSON payload to clipboard.";
      } catch (_err) {
        msg.textContent = "Clipboard unavailable—please use Download JSON instead.";
      }
    });

    const submitBtn = document.getElementById("btn-submit");
    if (submitBtn) {
      const doSubmit = async () => {
        const status = document.getElementById("submit-status");
        submitBtn.disabled = true;
        submitBtn.textContent = "Saving...";
        status.className = "callout";
        status.innerHTML = "<strong>Saving your anonymous response...</strong>";
        try {
          const resp = await fetch(CFG.SUBMIT_ENDPOINT.trim(), {
            method: "POST",
            redirect: "follow",
            headers: { "Content-Type": "text/plain;charset=utf-8" },
            body: jsonPayload,
          });
          if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
          let body = null;
          try {
            body = await resp.json();
          } catch (_parseErr) {
            body = { ok: true };
          }
          if (body && body.ok === false) {
            throw new Error(body.error || "Collector rejected payload");
          }
          status.className = "callout callout-ok";
          status.innerHTML =
            "<strong>Response saved automatically!</strong> Thank you for participating (you can still download a personal JSON/CSV copy below).";
          submitBtn.textContent = "Saved ✓";
        } catch (err) {
          status.className = "callout callout-warn";
          status.innerHTML = `<strong>Automatic upload could not complete (${escHtml(err.message)}).</strong> Please click <strong>Retry Submit</strong> or <strong>Download JSON</strong> so your response is not lost.`;
          submitBtn.disabled = false;
          submitBtn.textContent = "Retry Submit";
        }
      };
      submitBtn.addEventListener("click", doSubmit);
      // Auto-submit once on study completion so participants never forget to click Submit
      doSubmit();
    }
  }

  function nextScreen() {
    stepIdx += 1;
    renderCurrent();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function renderCurrent() {
    updateProgress();
    const scr = screens[stepIdx];
    if (scr.type === "welcome") return renderWelcome();
    if (scr.type === "qp") return renderQueryPrediction(scr);
    if (scr.type === "bug") return renderBugSpotting(scr);
    if (scr.type === "artifact") return renderArtifactTriage(scr);
    if (scr.type === "pref") return renderPreference(scr);
    return renderDone();
  }

  renderCurrent();
})();
