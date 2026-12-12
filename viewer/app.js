/*
 * Deadline Coach - to-do app UI.
 * All model logic lives in model-engine.js (TaskModel.advise). This file only handles screens and storage,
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
    TM.checkPack(p); // rejects any pack that is not format 2, before anything changes
    if (!p.delay_model || !p.plan_for || !p.inputs || !p.messages) throw new Error("This file is not a model pack (missing delay_model / plan_for / inputs / messages).");
    const test = TM.selfTest(p);
    pack = p;
    packSource = source;
    $("modelName").textContent = p.name || "Unnamed model";
    const m = p.test_metrics || {};
    $("modelMeta").textContent = `Version ${p.version || "?"} · ${source === "default" ? "built-in" : "loaded from file"}` +
      (m.roc_auc ? ` · test AUC ${m.roc_auc}, catches ${pct(m.recall)} of late tasks` : "");
    const st = $("selfTest");
    if (!test.total) { st.className = "chip"; st.textContent = "No test cases in pack"; }
    else if (test.passed) { st.className = "chip good"; st.textContent = `✓ Matches Python on ${test.total}/${test.total} checks`; }
    else { st.className = "chip bad"; st.textContent = `✗ ${test.failed} of ${test.total} checks differ from Python`; }
    st.title = "Self-test: the browser engine re-computes the test cases exported from Python and compares answers.";
    fillSelects();
    rescoreAll();
    renderAll();
    return test;
  }

  function fillSelects() {
    const keepP = $("fPriority").value || "Medium";
    const keepR = $("fRepeat").value || "None";
    $("fPriority").innerHTML = pack.inputs.priorities.map((p) => `<option${p === keepP ? " selected" : ""}>${esc(p)}</option>`).join("");
    $("fRepeat").innerHTML = pack.inputs.repeats.map((r) => `<option value="${esc(r)}"${r === keepR ? " selected" : ""}>${r === "None" ? "Does not repeat" : esc(r)}</option>`).join("");
  }

  function banner(msg, isError) {
    const b = $("banner");
    if (!msg) { b.hidden = true; return; }
    b.hidden = false;
    b.className = `banner${isError ? " error" : ""}`;
    b.textContent = msg;
  }

  // ---------------------------------------------------------------- advice for a task
  const adviseFor = (priority, repeat, created, due) => TM.advise(pack, { priority, repeated_task: repeat, created, due_date: due });
  // Dates are shown only for a flagged in-range task whose plan-for date is after the due date (the A-04 message).
  const showsDates = (a, due) => a.flagged && !a.extrapolated && a.plan_for !== null && TM.toDay(a.plan_for) > TM.toDay(due);

  function snapshotOf(a) {
    return { risk: a.risk, flagged: a.flagged, outside_data: a.extrapolated, plan_for: a.plan_for, model_version: pack.version, pack_format: 2 };
  }

  // Every stored task is re-scored with the current pack at its creation and original due dates.
  function rescoreAll() {
    for (const t of tasks) {
      try { t.snapshot = snapshotOf(adviseFor(t.priority, t.repeat, t.created, t.due)); } catch (e) { /* keep what is stored */ }
      if (!t.snapshot) t.snapshot = { risk: 0, flagged: false, outside_data: true, plan_for: null, model_version: pack.version, pack_format: 2 };
    }
    saveTasks();
  }
  const finalDeadline = (t) => (t.shifts.length ? t.shifts[t.shifts.length - 1].to : t.due);
  const lateVsOriginal = (t) => diffDays(t.due, t.completed); // judged against the ORIGINAL due date
  const predictionRight = (t) => t.snapshot.flagged === (lateVsOriginal(t) > 0);

  // ---------------------------------------------------------------- risk vs deadline chart (inline SVG)
  function chartSVG(priority, repeat, markLead) {
    const W = 400, H = 190, L = 36, R = 10, T = 10, B = 26;
    const curve = TM.riskCurve(pack, priority, repeat, 1, MAX_LEAD);
    const x = (d) => L + ((d - 1) / (MAX_LEAD - 1)) * (W - L - R);
    const y = (p) => T + (1 - p) * (H - T - B);
    const [lo, hi] = pack.settings.observed_lead_days;
    let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Risk of missing your date, by deadline length">`;
    s += `<rect class="band" x="${x(lo)}" y="${T}" width="${x(hi) - x(lo)}" height="${H - T - B}"><title>Deadlines seen in the data (${lo}-${hi} days)</title></rect>`;
    for (const g of [0, 0.25, 0.5, 0.75, 1]) {
      s += `<line class="grid" x1="${L}" x2="${W - R}" y1="${y(g)}" y2="${y(g)}"/><text class="axis-text" x="${L - 6}" y="${y(g) + 3}" text-anchor="end">${g * 100}%</text>`;
    }
    for (const d of [1, 5, 10, 15, 20, 25, 30]) s += `<text class="axis-text" x="${x(d)}" y="${H - 12}" text-anchor="middle">${d}d</text>`;
    s += `<polyline class="curve" points="${curve.map((c) => `${x(c.lead).toFixed(1)},${y(c.risk).toFixed(1)}`).join(" ")}"/>`;
    if (markLead >= 1 && markLead <= MAX_LEAD) {
      const inRange = markLead >= lo && markLead <= hi;
      const r = curve[markLead - 1].risk;
      s += `<line x1="${x(markLead)}" x2="${x(markLead)}" y1="${T}" y2="${H - B}" stroke="var(--chart-you)" stroke-width="2"/>`;
      s += `<circle cx="${x(markLead)}" cy="${y(r)}" r="5" fill="var(--chart-you)" stroke="var(--surface)" stroke-width="2"><title>${markLead} days: ${inRange ? pct(r) + " risk" : "outside the data"}</title></circle>`;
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
    $("formError").hidden = true;
    let a = null;
    if (f.due) {
      try { a = adviseFor(f.priority, f.repeat, created, f.due); } catch (e) {
        $("preview").innerHTML = `<div class="card error">${esc(e.message.replace(/^A-00:\s*/, ""))}</div>`;
        return;
      }
    }
    const sliderLead = a ? a.lead_days : (previewLead || 10);
    const [lo, hi] = pack.settings.observed_lead_days;
    const sliderTxt = (n) => (n >= lo && n <= hi ? `${pct(TM.riskCurve(pack, f.priority, f.repeat, n, n)[0].risk)} risk` : "outside the data");

    let h = "";
    if (a) {
      h += `<div class="card callout-card"><p class="advice">${esc(a.message)}</p>`;
      if (a.extrapolated) {
        h += `<p class="small muted" style="margin:6px 0 0">${a.lead_days} days from today. No risk percentage is shown for deadlines outside ${lo}-${hi} days.</p>`;
      } else {
        h += `<div class="risk-hero"><span class="risk-num">${pct(a.risk)}</span>
          <span class="chip ${bandClass(a.band)}">${esc(a.band)} risk</span>
          <span class="muted">chance of missing your date · ${a.lead_days} days from today</span></div>`;
      }
      if (showsDates(a, f.due)) {
        h += `<dl class="dates"><dt>Likely finish</dt><dd>${niceDate(a.likely_finish)}</dd><dt>Plan for</dt><dd>${niceDate(a.plan_for)}</dd></dl>
          <p class="small muted" style="margin:0">How similar past tasks went, not a new deadline. Keep working to your own date.</p>`;
      }
      if (!a.extrapolated) h += `<p class="small muted" style="margin:6px 0 0">Based on ${a.similar_n} similar past task(s).</p>`;
      h += `<p class="small muted" style="margin:6px 0 0">${esc(a.note)}</p></div>`;
    } else {
      h += `<div class="card"><h3>Will you finish by your date?</h3><p class="muted" style="margin:0">Pick a due date to see the advice, or drag the slider below to try deadline lengths.</p></div>`;
    }

    h += `<div class="card chart"><h3>What if the deadline were…</h3>
      ${chartSVG(f.priority, f.repeat, sliderLead)}
      <div class="legend"><span><i style="background:var(--chart-you)"></i>${a ? "Your due date" : "Slider"}</span><span><i style="background:var(--surface-2);height:10px"></i>Deadlines seen in data (${lo}-${hi} days)</span></div>
      <div class="slider-row"><input id="whatIf" type="range" min="1" max="${MAX_LEAD}" value="${Math.min(Math.max(sliderLead, 1), MAX_LEAD)}" aria-label="Deadline in days">
        <span id="whatIfLabel" class="small"><strong>${sliderLead} days</strong> → ${sliderTxt(sliderLead)}</span></div>
      <p class="small muted" style="margin:4px 0 0">Drag to set the due date. The curve shows the risk of missing each possible date.</p></div>`;

    $("preview").innerHTML = h;
    // While dragging: update the label only. On release: set the due date and redraw everything.
    $("whatIf").addEventListener("input", (e) => {
      const n = +e.target.value;
      $("whatIfLabel").innerHTML = `<strong>${n} days</strong> → ${sliderTxt(n)}`;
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
    const flagged = open.filter((t) => t.snapshot.flagged && !t.snapshot.outside_data).length;
    const right = done.filter(predictionRight).length;
    $("stats").innerHTML = [
      [open.length, "Open"], [flagged, "Flagged at risk"], [done.length, "Completed"],
      [done.length ? `${right}/${done.length}` : "–", "Predictions right"],
    ].map(([v, l]) => `<div class="stat"><b>${v}</b><span>${l}</span></div>`).join("");

    const list = tab === "open" ? open : done;
    if (!list.length) {
      $("taskList").innerHTML = `<div class="empty">${tab === "open" ? "No open tasks. Add one, or click “Add sample tasks”." : "No completed tasks yet. Complete one to compare prediction vs outcome."}</div>`;
      return;
    }
    $("taskList").innerHTML = list.map((t) => (t.completed ? doneCard(t) : openCard(t, today))).join("");
    $("taskList").querySelectorAll("[data-act]").forEach((b) => b.addEventListener("click", onTaskAction));
  }

  function openCard(t, today) {
    const deadline = finalDeadline(t);
    const left = diffDays(today, deadline);
    const leftTxt = left < 0 ? `<span class="overdue">${-left} day(s) overdue</span>` : left === 0 ? "<strong>due today</strong>" : `${left} day(s) left`;
    const sn = t.snapshot;
    const riskTxt = sn.outside_data
      ? `<span class="chip" title="This deadline is outside anything in the data, so the estimate cannot be trusted.">outside the data</span>`
      : `<span class="chip ${bandClass(TM.riskBand(pack, sn.risk))}">${pct(sn.risk)} · ${esc(TM.riskBand(pack, sn.risk))}</span>`;
    const planTxt = showsDates({ flagged: sn.flagged, extrapolated: sn.outside_data, plan_for: sn.plan_for }, t.due)
      ? `<div class="small">Plan for <strong>${niceDate(sn.plan_for)}</strong> <span class="muted">(80% of similar tasks were done by then). Keep working to your own date.</span></div>` : "";
    const moved = t.shifts.length ? ` · <span class="chip bad">original date missed</span> original ${niceDate(t.due)}, moved ${t.shifts.length}×` : "";
    return `<article class="task">
      <div class="task-top"><div class="task-name">${esc(t.name)}</div>${riskTxt}</div>
      <div class="task-meta"><span class="chip">${esc(t.priority)}</span><span class="chip">${t.repeat === "None" ? "One-off" : esc(t.repeat)}</span>
        <span>Due ${niceDate(deadline)}${moved}</span><span>· ${leftTxt}</span></div>
      ${planTxt}
      <div class="task-actions">
        <button class="btn btn-small" data-act="complete" data-id="${t.id}" type="button">✓ Complete</button>
        <button class="btn btn-small" data-act="shift" data-id="${t.id}" type="button">Move deadline</button>
        <button class="btn btn-small btn-ghost danger" data-act="delete" data-id="${t.id}" type="button">Delete</button>
      </div>
      <div id="form-${t.id}"></div>
    </article>`;
  }

  function doneCard(t) {
    const late = lateVsOriginal(t);
    const status = late > 0 ? `<span class="chip bad">Missed original date by ${late} day(s)</span>` : late === 0 ? `<span class="chip good">On time</span>` : `<span class="chip good">Early by ${-late} day(s)</span>`;
    const sn = t.snapshot;
    const predicted = sn.outside_data ? "outside the data" : `${pct(sn.risk)} risk`;
    return `<article class="task">
      <div class="task-top"><div class="task-name">${esc(t.name)}</div>${status}</div>
      <div class="task-meta"><span class="chip">${esc(t.priority)}</span><span class="chip">${t.repeat === "None" ? "One-off" : esc(t.repeat)}</span>
        <span>Done ${niceDate(t.completed)} · took ${Math.max(diffDays(t.created, t.completed), 1)} day(s) · original due ${niceDate(t.due)}</span></div>
      <div class="small">Predicted at creation: <strong>${predicted}</strong> (${sn.flagged ? "flagged" : "not flagged"}) →
        ${predictionRight(t) ? "<span class=\"chip good\">prediction right</span>" : "<span class=\"chip bad\">prediction wrong</span>"}</div>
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
        <button class="btn btn-small btn-primary" type="button" id="sok-${id}">Move</button><span class="small error" id="serr-${id}"></span></div>
        <p class="small muted" style="margin:4px 0 0">The risk is not re-scored. The original date counts as missed.</p>`;
      $(`sok-${id}`).addEventListener("click", () => {
        const to = $(`sd-${id}`).value;
        if (!to || diffDays(finalDeadline(t), to) <= 0) { $(`serr-${id}`).textContent = "Pick a date after the current deadline."; return; }
        t.shifts.push({ to, on: todayStr() });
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
        t.completed = doneOn;
        t.outcome = { late_vs_original: diffDays(t.due, doneOn), duration_days: Math.max(diffDays(t.created, doneOn), 1) };
        saveTasks(); renderTasks();
      });
    }
  }

  // ---------------------------------------------------------------- add task
  function addTask(f, created) {
    if (!f.name) throw new Error("Give the task a name.");
    if (!f.due) throw new Error("Pick a due date.");
    let a;
    try { a = adviseFor(f.priority, f.repeat, created, f.due); } catch (e) { throw new Error(e.message.replace(/^A-00:\s*/, "")); }
    tasks.unshift({ id: uid(), name: f.name, priority: f.priority, repeat: f.repeat, created, due: f.due, shifts: [], completed: null, outcome: null, snapshot: snapshotOf(a) });
    saveTasks();
  }

  function exportCsv() {
    const cols = ["name", "priority", "repeat", "created", "original_due", "moved_to", "completed", "risk_at_creation", "flagged_at_creation",
      "outside_data", "plan_for", "missed_original_date", "prediction_correct", "model_version"];
    const rows = tasks.map((t) => [t.name, t.priority, t.repeat, t.created, t.due, t.shifts.length ? finalDeadline(t) : "", t.completed || "",
      t.snapshot.outside_data ? "" : t.snapshot.risk.toFixed(4), t.snapshot.flagged, t.snapshot.outside_data, t.snapshot.plan_for || "",
      t.completed ? lateVsOriginal(t) > 0 : "", t.completed ? predictionRight(t) : "", t.snapshot.model_version]);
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
      ["Optimize Database Indexing", "Medium", "Daily", 5], ["Fix Login Page", "High", "None", 2],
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
    let notice = "";
    const saved = store.get(STORE_PACK);
    if (saved) {
      try { applyPack(JSON.parse(saved), "file"); loaded = true; } catch (e) {
        store.del(STORE_PACK);
        notice = /format/.test(e.message) ? "A saved model pack in an old format was dropped; the built-in model is in use." : "A saved model pack could not be read and was dropped; the built-in model is in use.";
      }
    }
    if (!loaded) applyPack(pack, "default");
    if (notice) banner(notice);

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
