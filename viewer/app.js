/*
 * Deadline Coach - to-do app UI.
 * All model logic lives in model-engine.js (TaskModel.scoreTask). This file only handles screens and storage,
 * so swapping the model = loading a different model-pack.json; nothing here changes.
 */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const TM = window.TaskModel;
  const STORE_TASKS = "deadlineCoach.tasks.v1";
  const STORE_PACK = "deadlineCoach.pack.v1";
  const MAX_LEAD = 30;

  let pack = window.DEFAULT_MODEL_PACK;
  let packSource = "default";
  let tasks = [];
  let tab = "open";
  let previewLead = null; // slider-selected lead when no due date typed

  // ---------------------------------------------------------------- storage (never required to work)
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); return true; } catch (e) { return false; } },
    del(k) { try { localStorage.removeItem(k); } catch (e) { /* ignore */ } },
  };
  const saveTasks = () => store.set(STORE_TASKS, JSON.stringify(tasks));

  // ---------------------------------------------------------------- helpers
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const pct = (p) => `${Math.round(p * 100)}%`;
  const bandClass = (b) => `band-${String(b).replace(/\s+/g, "-")}`;
  const todayStr = () => $("today").value;
  const addDays = (iso, n) => TM.fmtDay(TM.toDay(iso) + n);
  const diffDays = (a, b) => TM.toDay(b) - TM.toDay(a);
  const niceDate = (iso) => new Date(TM.toDay(iso) * 86400000).toLocaleDateString(undefined, { timeZone: "UTC", day: "numeric", month: "short", year: "numeric" });
  const uid = () => Math.random().toString(36).slice(2, 10);

  // ---------------------------------------------------------------- model pack handling
  function applyPack(p, source) {
    if (!p || !p.delay_model || !p.deadline || !p.inputs) throw new Error("This file is not a model pack (missing delay_model / deadline / inputs).");
    TM.scoreTask(p, { name: "Check", priority: p.inputs.priorities[0], repeated_task: "None", created: "2026-01-01", due_date: "2026-01-10" });
    const test = TM.selfTest(p);
    pack = p;
    packSource = source;
    $("modelName").textContent = p.name || "Unnamed model";
    const m = p.test_metrics || {};
    $("modelMeta").textContent = `Version ${p.version || "?"} · ${source === "default" ? "built-in" : "loaded from file"}` +
      (m.roc_auc ? ` · test AUC ${m.roc_auc}, catches ${pct(m.recall)} of delays` : "");
    const st = $("selfTest");
    if (!test.total) { st.className = "chip"; st.textContent = "No test cases in pack"; }
    else if (test.passed) { st.className = "chip good"; st.textContent = `✓ Matches Python on ${test.total}/${test.total} checks`; }
    else { st.className = "chip bad"; st.textContent = `✗ ${test.failed} of ${test.total} checks differ from Python`; }
    st.title = "Self-test: the browser engine re-computes the test cases exported from Python and compares answers.";
    fillSelects();
    renderAll();
    return test;
  }

  function fillSelects() {
    const keepP = $("fPriority").value || "Medium";
    const keepR = $("fRepeat").value || "None";
    $("fPriority").innerHTML = pack.inputs.priorities.map((p) => `<option${p === keepP ? " selected" : ""}>${esc(p)}</option>`).join("");
    $("fRepeat").innerHTML = pack.inputs.repeats.map((r) => `<option value="${esc(r)}"${r === keepR ? " selected" : ""}>${r === "None" ? "Does not repeat" : esc(r)}</option>`).join("");
    const ideas = Object.keys(pack.similar_tasks?.by_type || {}).map((k) => k.replace("|", " "));
    $("nameIdeas").innerHTML = ideas.map((n) => `<option value="${esc(n)}">`).join("");
  }

  function banner(msg, isError) {
    const b = $("banner");
    if (!msg) { b.hidden = true; return; }
    b.hidden = false;
    b.className = `banner${isError ? " error" : ""}`;
    b.textContent = msg;
  }

  // ---------------------------------------------------------------- scoring a stored task
  function scoreStored(t) {
    const last = t.shifts.length ? t.shifts[t.shifts.length - 1] : null;
    return TM.scoreTask(pack, {
      name: t.name, priority: t.priority, repeated_task: t.repeat, created: t.created, due_date: t.due,
      shifted_due_date: last ? last.to : null, shift_reason: last ? last.reason : null, shift_count: t.shifts.length,
    });
  }
  const finalDeadline = (t) => (t.shifts.length ? t.shifts[t.shifts.length - 1].to : t.due);

  // ---------------------------------------------------------------- risk vs deadline chart (inline SVG)
  function chartSVG(priority, repeat, marks) {
    const W = 400, H = 190, L = 36, R = 10, T = 10, B = 26;
    const curve = TM.riskCurve(pack, priority, repeat, 1, MAX_LEAD);
    const x = (d) => L + ((d - 1) / (MAX_LEAD - 1)) * (W - L - R);
    const y = (p) => T + (1 - p) * (H - T - B);
    const [lo, hi] = pack.settings.observed_lead_days;
    let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Delay risk by deadline length">`;
    s += `<rect class="band" x="${x(lo)}" y="${T}" width="${x(hi) - x(lo)}" height="${H - T - B}"><title>Deadlines seen in the data (${lo}-${hi} days)</title></rect>`;
    for (const g of [0, 0.25, 0.5, 0.75, 1]) {
      s += `<line class="grid" x1="${L}" x2="${W - R}" y1="${y(g)}" y2="${y(g)}"/><text class="axis-text" x="${L - 6}" y="${y(g) + 3}" text-anchor="end">${g * 100}%</text>`;
    }
    for (const d of [1, 5, 10, 15, 20, 25, 30]) s += `<text class="axis-text" x="${x(d)}" y="${H - 12}" text-anchor="middle">${d}d</text>`;
    s += `<polyline class="curve" points="${curve.map((c) => `${x(c.lead).toFixed(1)},${y(c.risk).toFixed(1)}`).join(" ")}"/>`;
    for (const m of marks) {
      if (m.days === null || m.days === undefined || m.days < 1 || m.days > MAX_LEAD) continue;
      const r = curve[m.days - 1].risk;
      s += `<line x1="${x(m.days)}" x2="${x(m.days)}" y1="${T}" y2="${H - B}" stroke="${m.color}" stroke-width="2" stroke-dasharray="${m.dash || ""}"/>`;
      s += `<circle cx="${x(m.days)}" cy="${y(r)}" r="5" fill="${m.color}" stroke="var(--surface)" stroke-width="2"><title>${esc(m.label)}: ${m.days} days, ${pct(r)} risk</title></circle>`;
    }
    return s + "</svg>";
  }

  // ---------------------------------------------------------------- live preview for the new-task form
  function formTask() {
    return { name: $("fName").value.trim(), priority: $("fPriority").value, repeat: $("fRepeat").value, due: $("fDue").value || null };
  }

  function renderPreview() {
    const f = formTask();
    const created = todayStr();
    const due = f.due;
    $("formError").hidden = true;
    let r;
    try {
      r = TM.scoreTask(pack, { name: f.name, priority: f.priority, repeated_task: f.repeat, created, due_date: due });
    } catch (e) {
      $("preview").innerHTML = `<div class="card error">${esc(e.message)}</div>`;
      return;
    }
    const rb = r.suggestion_rule_b;
    const sliderLead = due ? diffDays(created, due) : (previewLead || r.suggestion.suggested_days);
    const sliderRisk = sliderLead >= 1 ? TM.delayRisk(pack, f.priority, f.repeat, sliderLead) : null;

    let h = "";
    // 1. Risk
    if (r.your_due_date) {
      const d = r.your_due_date;
      h += `<div class="card"><h3>Delay risk with your due date</h3>
        <div class="risk-hero"><span class="risk-num">${pct(d.delay_risk.probability)}</span>
        <span class="chip ${bandClass(d.delay_risk.band)}">${esc(d.delay_risk.band)} risk</span>
        <span class="muted">${d.lead_days} days from today</span></div>
        <p class="small" style="margin:6px 0 0">${esc(d.recommendation)}${d.recommended_lead_days !== d.lead_days ? ` → ${niceDate(d.recommended_deadline)}` : ""}.
        <span class="muted">Based on ${esc(d.based_on)}.</span></p></div>`;
    } else {
      h += `<div class="card"><h3>Delay risk</h3><p class="muted" style="margin:0">Pick a due date, or use one of the suggestions below, to see the risk.</p></div>`;
    }
    // 2. Suggestions
    h += `<div class="rules">
      <div class="card rule"><h3><span class="key" style="background:var(--chart-a)"></span>Rule A · typical duration</h3>
        <div class="days">${r.suggestion.suggested_days} days</div>
        <div class="small muted">${niceDate(r.suggestion.suggested_deadline)} · likely done in ${r.suggestion.likely_days} days</div>
        <div class="small">Risk if set: <span class="chip ${bandClass(r.risk_at_suggested_deadline.band)}">${pct(r.risk_at_suggested_deadline.probability)}</span></div>
        <button class="btn btn-small" type="button" data-use="${r.suggestion.suggested_deadline}" style="margin-top:8px">Use this date</button></div>
      <div class="card rule"><h3><span class="key" style="background:var(--chart-b)"></span>Rule B · deadline people meet</h3>
        <div class="days">${rb.days === null ? "None" : `≤ ${rb.days} days`}</div>
        <div class="small muted">${rb.days === null ? `No deadline keeps risk ≤ ${pct(pack.settings.risk_target_rule_b)}` : `Longest deadline with risk ≤ ${pct(pack.settings.risk_target_rule_b)}`}</div>
        ${rb.days === null ? "" : `<button class="btn btn-small" type="button" data-use="${rb.deadline}" style="margin-top:8px">Use this date</button>`}</div>
    </div>`;
    const conflict = r.notes.find((n) => n.startsWith("Conflict"));
    if (conflict) h += `<div class="callout small"><strong>The two rules disagree.</strong> ${esc(conflict.replace(/^Conflict:\s*/, ""))}</div>`;

    // 3. What-if chart + slider
    h += `<div class="card chart"><h3>What if the deadline were…</h3>
      ${chartSVG(f.priority, f.repeat, [
        { days: sliderLead, color: "var(--chart-you)", label: due ? "Your due date" : "Slider" },
        { days: r.suggestion.suggested_days, color: "var(--chart-a)", label: "Rule A" },
        { days: rb.days, color: "var(--chart-b)", label: "Rule B", dash: "4 3" },
      ])}
      <div class="legend"><span><i style="background:var(--chart-a)"></i>Rule A</span><span><i style="background:var(--chart-b)"></i>Rule B</span>
        <span><i style="background:var(--chart-you)"></i>${due ? "Your due date" : "Slider"}</span><span><i style="background:var(--surface-2);height:10px"></i>Deadlines seen in data</span></div>
      <div class="slider-row"><input id="whatIf" type="range" min="1" max="${MAX_LEAD}" value="${Math.min(Math.max(sliderLead || 1, 1), MAX_LEAD)}" aria-label="Deadline in days">
        <span id="whatIfLabel" class="small"><strong>${sliderLead} days</strong> → ${sliderRisk ? `${pct(sliderRisk.probability)} risk` : "–"}</span></div>
      <p class="small muted" style="margin:4px 0 0">Drag to set the due date. The curve shows the model's risk for each possible deadline.</p></div>`;

    // 4. Similar tasks
    const sim = r.similar_past_tasks.filter((s) => s.n > 0);
    if (sim.length) {
      h += `<div class="card"><h3>Similar past tasks (context only)</h3><ul class="similar">` +
        sim.map((s) => `<li class="small"><strong>${esc(s.match)}</strong>: ${s.n} tasks, median ${s.median_days} days (given ${s.median_lead_days}), ${pct(s.delay_rate)} late</li>`).join("") +
        `</ul></div>`;
    }
    // 5. Other notes
    const other = r.notes.filter((n) => !n.startsWith("Conflict") && !n.startsWith("No due date"));
    if (other.length) h += `<div class="card"><h3>Notes</h3><ul class="notes small">${other.map((n) => `<li>${esc(n)}</li>`).join("")}</ul></div>`;

    $("preview").innerHTML = h;
    $("preview").querySelectorAll("[data-use]").forEach((b) => b.addEventListener("click", () => { $("fDue").value = b.dataset.use; renderPreview(); }));
    // While dragging: update the label only. On release: set the due date and redraw everything.
    $("whatIf").addEventListener("input", (e) => {
      const n = +e.target.value;
      $("whatIfLabel").innerHTML = `<strong>${n} days</strong> → ${pct(TM.delayRisk(pack, f.priority, f.repeat, n).probability)} risk`;
    });
    $("whatIf").addEventListener("change", (e) => {
      const n = +e.target.value;
      $("fDue").value = addDays(created, n);
      previewLead = n;
      renderPreview();
      const s = $("whatIf"); if (s) s.focus();
    });
  }

  // ---------------------------------------------------------------- task list
  function renderTasks() {
    const today = todayStr();
    const open = tasks.filter((t) => !t.completed);
    const done = tasks.filter((t) => t.completed);
    let flagged = 0, scoredOpen = [];
    for (const t of open) {
      try { const s = scoreStored(t); scoredOpen.push([t, s]); if (currentRisk(s).flagged) flagged++; } catch (e) { scoredOpen.push([t, null]); }
    }
    const right = done.filter((t) => t.outcome && t.outcome.prediction_correct).length;
    $("stats").innerHTML = [
      [open.length, "Open"], [flagged, "Flagged at risk"], [done.length, "Completed"],
      [done.length ? `${right}/${done.length}` : "–", "Predictions right"],
    ].map(([v, l]) => `<div class="stat"><b>${v}</b><span>${l}</span></div>`).join("");

    const list = tab === "open" ? scoredOpen : done.map((t) => [t, null]);
    if (!list.length) {
      $("taskList").innerHTML = `<div class="empty">${tab === "open" ? "No open tasks. Add one, or click “Add sample tasks”." : "No completed tasks yet. Complete one to compare prediction vs outcome."}</div>`;
      return;
    }
    $("taskList").innerHTML = list.map(([t, s]) => (t.completed ? doneCard(t) : openCard(t, s, today))).join("");
    $("taskList").querySelectorAll("[data-act]").forEach((b) => b.addEventListener("click", onTaskAction));
  }

  function currentRisk(s) {
    if (s.after_shift) return { probability: s.after_shift.delay_probability, band: s.after_shift.band, flagged: s.after_shift.delay_probability >= pack.shift_model.threshold };
    return s.your_due_date.delay_risk;
  }

  function openCard(t, s, today) {
    const deadline = finalDeadline(t);
    const left = diffDays(today, deadline);
    const leftTxt = left < 0 ? `<span class="overdue">${-left} day(s) overdue</span>` : left === 0 ? "<strong>due today</strong>" : `${left} day(s) left`;
    let riskTxt = `<span class="chip">model error</span>`;
    if (s) {
      const cr = currentRisk(s);
      riskTxt = `<span class="chip ${bandClass(cr.band)}" title="${s.after_shift ? "Shift-aware model" : "Creation-time model"}">${pct(cr.probability)} · ${esc(cr.band)}</span>`;
      if (s.after_shift) riskTxt += ` <span class="small muted">(was ${pct(s.your_due_date.delay_risk.probability)} before shift)</span>`;
    }
    const shifts = t.shifts.length ? ` · moved ${t.shifts.length}× (orig. ${niceDate(t.due)})` : "";
    return `<article class="task">
      <div class="task-top"><div class="task-name">${esc(t.name)}</div>${riskTxt}</div>
      <div class="task-meta"><span class="chip">${esc(t.priority)}</span><span class="chip">${t.repeat === "None" ? "One-off" : esc(t.repeat)}</span>
        <span>Due ${niceDate(deadline)}${shifts}</span><span>· ${leftTxt}</span></div>
      <div class="task-actions">
        <button class="btn btn-small" data-act="complete" data-id="${t.id}" type="button">✓ Complete</button>
        <button class="btn btn-small" data-act="shift" data-id="${t.id}" type="button">Move deadline</button>
        <button class="btn btn-small btn-ghost danger" data-act="delete" data-id="${t.id}" type="button">Delete</button>
      </div>
      <div id="form-${t.id}"></div>
    </article>`;
  }

  function doneCard(t) {
    const o = t.outcome;
    const status = o.late_days > 0 ? `<span class="chip bad">Late by ${o.late_days} day(s)</span>` : o.late_days === 0 ? `<span class="chip good">On time</span>` : `<span class="chip good">Early by ${-o.late_days} day(s)</span>`;
    return `<article class="task">
      <div class="task-top"><div class="task-name">${esc(t.name)}</div>${status}</div>
      <div class="task-meta"><span class="chip">${esc(t.priority)}</span><span class="chip">${t.repeat === "None" ? "One-off" : esc(t.repeat)}</span>
        <span>Done ${niceDate(t.completed)} · took ${o.duration_days} day(s)</span></div>
      <div class="small">Predicted at creation: <strong>${pct(o.risk_at_creation)}</strong> risk (${o.flagged_at_creation ? "flagged" : "not flagged"}) →
        ${o.prediction_correct ? "<span class=\"chip good\">prediction right</span>" : "<span class=\"chip bad\">prediction wrong</span>"}
        ${t.shifts.length ? `<span class="muted"> · vs original date: ${o.late_vs_original > 0 ? `${o.late_vs_original} day(s) late` : "on time"}</span>` : ""}</div>
      <div class="task-actions"><button class="btn btn-small btn-ghost" data-act="reopen" data-id="${t.id}" type="button">Reopen</button>
        <button class="btn btn-small btn-ghost danger" data-act="delete" data-id="${t.id}" type="button">Delete</button></div>
    </article>`;
  }

  function onTaskAction(e) {
    const { act, id } = e.currentTarget.dataset;
    const t = tasks.find((x) => x.id === id);
    if (!t) return;
    const slot = $(`form-${id}`);
    if (act === "delete") { tasks = tasks.filter((x) => x.id !== id); saveTasks(); renderTasks(); return; }
    if (act === "reopen") { t.completed = null; t.outcome = null; saveTasks(); renderTasks(); return; }
    if (act === "shift") {
      const minDate = addDays(finalDeadline(t), 1);
      slot.innerHTML = `<div class="inline-form">New deadline <input type="date" id="sd-${id}" min="${minDate}" value="${addDays(finalDeadline(t), 3)}">
        <select id="sr-${id}">${pack.inputs.shift_reasons.map((r) => `<option>${esc(r)}</option>`).join("")}</select>
        <button class="btn btn-small btn-primary" type="button" id="sok-${id}">Move</button><span class="small error" id="serr-${id}"></span></div>`;
      $(`sok-${id}`).addEventListener("click", () => {
        const to = $(`sd-${id}`).value;
        if (!to || diffDays(finalDeadline(t), to) <= 0) { $(`serr-${id}`).textContent = "Pick a date after the current deadline."; return; }
        t.shifts.push({ to, reason: $(`sr-${id}`).value, on: todayStr() });
        saveTasks(); renderTasks();
      });
      return;
    }
    if (act === "complete") {
      slot.innerHTML = `<div class="inline-form">Completed on <input type="date" id="cd-${id}" min="${t.created}" value="${todayStr() < t.created ? t.created : todayStr()}">
        <button class="btn btn-small btn-primary" type="button" id="cok-${id}">Save</button></div>`;
      $(`cok-${id}`).addEventListener("click", () => {
        const doneOn = $(`cd-${id}`).value;
        if (!doneOn || diffDays(t.created, doneOn) < 0) return;
        const late = diffDays(finalDeadline(t), doneOn);
        const delayed = late > 0;
        t.completed = doneOn;
        t.outcome = {
          late_days: late, late_vs_original: diffDays(t.due, doneOn), duration_days: Math.max(diffDays(t.created, doneOn), 1),
          risk_at_creation: t.snapshot.risk, flagged_at_creation: t.snapshot.flagged,
          prediction_correct: t.snapshot.flagged === delayed, model_version: t.snapshot.model_version,
        };
        saveTasks(); renderTasks();
      });
    }
  }

  // ---------------------------------------------------------------- add task
  function addTask(f, created) {
    if (!f.name) throw new Error("Give the task a name.");
    if (!f.due) throw new Error("Pick a due date (or click “Use this date” on a suggestion).");
    const s = TM.scoreTask(pack, { name: f.name, priority: f.priority, repeated_task: f.repeat, created, due_date: f.due });
    tasks.unshift({
      id: uid(), name: f.name, priority: f.priority, repeat: f.repeat, created, due: f.due, shifts: [], completed: null, outcome: null,
      snapshot: { risk: s.your_due_date.delay_risk.probability, flagged: s.your_due_date.delay_risk.flagged,
        rule_a_days: s.suggestion.suggested_days, rule_b_days: s.suggestion_rule_b.days, model_version: pack.version },
    });
    saveTasks();
  }

  function exportCsv() {
    const cols = ["name", "priority", "repeat", "created", "original_due", "final_deadline", "shift_count", "completed",
      "risk_at_creation", "flagged_at_creation", "rule_a_days", "rule_b_days", "late_days", "prediction_correct", "model_version"];
    const rows = tasks.map((t) => [t.name, t.priority, t.repeat, t.created, t.due, finalDeadline(t), t.shifts.length, t.completed || "",
      t.snapshot.risk.toFixed(4), t.snapshot.flagged, t.snapshot.rule_a_days, t.snapshot.rule_b_days ?? "",
      t.outcome ? t.outcome.late_days : "", t.outcome ? t.outcome.prediction_correct : "", t.snapshot.model_version]);
    const csv = [cols, ...rows].map((r) => r.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(",")).join("\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
    a.download = "deadline-coach-tasks.csv";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  function addSamples() {
    const t0 = todayStr();
    const samples = [
      ["Deploy Dashboard UI", "Low", "None", 14], ["Review Security Patch", "Urgent", "Weekly", 4],
      ["Migrate Billing Pipeline", "Medium", "None", 10], ["Audit Quarterly Audit Report", "High", "Monthly", 9],
      ["Optimize Database Indexing", "Medium", "Daily", 5],
    ];
    for (const [name, priority, repeat, lead] of samples) addTask({ name, priority, repeat, due: addDays(t0, lead) }, t0);
    renderTasks();
  }

  function renderAll() { renderPreview(); renderTasks(); }

  // ---------------------------------------------------------------- wire up
  function init() {
    $("today").value = TM.fmtDay(Math.floor(Date.now() / 86400000));
    try { tasks = JSON.parse(store.get(STORE_TASKS) || "[]"); } catch (e) { tasks = []; }

    let loaded = false;
    const saved = store.get(STORE_PACK);
    if (saved) {
      try { applyPack(JSON.parse(saved), "file"); loaded = true; } catch (e) { store.del(STORE_PACK); }
    }
    if (!loaded) applyPack(pack, "default");

    $("taskForm").addEventListener("submit", (e) => {
      e.preventDefault();
      try {
        addTask(formTask(), todayStr());
        $("fName").value = ""; $("fDue").value = ""; previewLead = null;
        tab = "open"; document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b.dataset.tab === "open"));
        renderAll();
      } catch (err) { $("formError").textContent = err.message; $("formError").hidden = false; }
    });
    ["fName", "fPriority", "fRepeat", "fDue"].forEach((id) => $(id).addEventListener("input", () => { if (id !== "fDue") previewLead = null; renderPreview(); }));
    $("today").addEventListener("change", renderAll);
    document.querySelectorAll(".tab").forEach((b) => b.addEventListener("click", () => {
      tab = b.dataset.tab; document.querySelectorAll(".tab").forEach((x) => x.classList.toggle("active", x === b)); renderTasks();
    }));
    $("packFile").addEventListener("change", async (e) => {
      const file = e.target.files[0];
      e.target.value = "";
      if (!file) return;
      try {
        const text = await file.text();
        const test = applyPack(JSON.parse(text), "file");
        store.set(STORE_PACK, text);
        banner(test.passed || !test.total ? `Loaded “${file.name}”. All tasks are now scored with this model.`
          : `Loaded “${file.name}”, but ${test.failed} self-test checks differ from Python. Results may be wrong.`, !(test.passed || !test.total));
      } catch (err) { banner(`Could not load “${file.name}”: ${err.message}`, true); }
    });
    $("resetPack").addEventListener("click", () => { store.del(STORE_PACK); applyPack(window.DEFAULT_MODEL_PACK, "default"); banner("Switched back to the built-in model."); });
    $("exportCsv").addEventListener("click", exportCsv);
    $("loadSamples").addEventListener("click", addSamples);
    $("clearAll").addEventListener("click", () => { if (confirm("Delete all tasks?")) { tasks = []; saveTasks(); renderTasks(); } });
  }

  init();
})();
