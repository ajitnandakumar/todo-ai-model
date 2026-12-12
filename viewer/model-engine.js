/*
 * Task model engine - runs an exported "model pack" (format 2) in the browser (or Node for tests).
 *
 * The app calls:  TaskModel.advise(pack, task)  and  TaskModel.riskCurve(pack, priority, repeat, from, to)
 * The pack (model-pack.json) holds the delay-model FORMULA, the plan-for table, the message texts and test cases.
 *
 * Mirrors sandbox/EXP-003-spike-finish-date/src/advise.py (rules A-00 to A-05); selfTest() proves both give the same answers.
 * The engine does no percentile maths: P50 / P80 come from the pack as whole days.
 */
(function (root) {
  "use strict";

  const DAY_MS = 86400000;
  const PACK_FORMAT = 2;

  // ---------------------------------------------------------------- dates (UTC, whole days)
  function toDay(d) {
    if (d === null || d === undefined || d === "") return null;
    if (typeof d === "number") return d;
    const s = d instanceof Date ? d.toISOString().slice(0, 10) : String(d);
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s);
    if (!m) throw new Error(`Unrecognised date '${s}' (use YYYY-MM-DD)`);
    return Date.UTC(+m[1], +m[2] - 1, +m[3]) / DAY_MS;
  }
  const fmtDay = (day) => new Date(day * DAY_MS).toISOString().slice(0, 10);

  function checkPack(pack) {
    if (!pack || pack.pack_format !== PACK_FORMAT) {
      throw new Error(`This model pack is format ${pack && pack.pack_format}, but this viewer needs format ${PACK_FORMAT}. ` +
        "Re-export it with viewer/tools/export_pack.py.");
    }
  }

  // ---------------------------------------------------------------- features
  // Every input the delay model may ask for. A model needing anything else fails loudly in evaluate().
  function buildFeatures(pack, priority, repeat, lead) {
    const level = pack.inputs.priority_level[priority];
    return {
      "Priority": priority,
      "Repeated Task": repeat,
      "allocated_lead_days": lead,
      "lead_sq": lead * lead,
      "lead_x_priority": lead * level,
    };
  }

  // ---------------------------------------------------------------- model evaluation
  function evaluate(model, f) {
    switch (model.type) {
      case "logistic": {
        let z = model.intercept;
        for (const c of model.categorical) {
          if (!(c.feature in f)) throw new Error(`Model needs input '${c.feature}', which the app does not provide`);
          const i = c.categories.indexOf(f[c.feature]);
          if (i >= 0) z += c.weights[i]; // unseen category contributes 0 (as in training)
        }
        for (const n of model.numeric) {
          if (!(n.feature in f)) throw new Error(`Model needs input '${n.feature}', which the app does not provide`);
          const v = f[n.feature] === null || Number.isNaN(f[n.feature]) ? n.fill_if_missing : f[n.feature];
          z += ((v - n.mean) / n.scale) * n.weight;
        }
        return 1 / (1 + Math.exp(-z));
      }
      default:
        throw new Error(`Unsupported model type '${model.type}'. Add it to evaluate() in model-engine.js.`);
    }
  }

  function riskAt(pack, priority, repeat, lead) {
    return evaluate(pack.delay_model, buildFeatures(pack, priority, repeat, lead));
  }

  // Viewer-only label (advise() has none). Flagged = High or Very high.
  function riskBand(pack, p) {
    const b = pack.settings.risk_bands;
    if (p < b.low_below) return "Low";
    if (p < pack.delay_model.threshold) return "Medium";
    if (p < b.very_high_from) return "High";
    return "Very high";
  }

  function riskCurve(pack, priority, repeat, fromLead, toLead) {
    checkPack(pack);
    const out = [];
    for (let L = fromLead; L <= toLead; L++) out.push({ lead: L, risk: riskAt(pack, priority, repeat, L) });
    return out;
  }

  // ---------------------------------------------------------------- main entry point (mirrors advise())
  function advise(pack, task) {
    checkPack(pack);
    const priority = task.priority;
    const repeat = task.repeated_task;
    if (!pack.inputs.priorities.includes(priority)) throw new Error(`A-00: unknown priority '${priority}'`);
    if (!pack.inputs.repeats.includes(repeat)) throw new Error(`A-00: unknown recurrence '${repeat}'`);
    const created = toDay(task.created);
    const due = toDay(task.due_date);
    if (created === null || due === null) throw new Error("A-00: creation date and due date are both needed");
    const lead = due - created;
    if (lead <= 0) throw new Error("A-00: the due date must be after the creation date");

    const risk = riskAt(pack, priority, repeat, lead);
    const flagged = risk >= pack.delay_model.threshold;
    const [lo, hi] = pack.settings.observed_lead_days;
    const inRange = lo <= lead && lead <= hi;
    const msg = pack.messages;
    const out = {
      risk, flagged, lead_days: lead, band: riskBand(pack, risk), likely_finish: null, plan_for: null,
      fallback_level: 0, similar_n: 0, extrapolated: !inRange, note: msg.note, message: null,
    };
    if (!inRange) { out.message = msg.out_of_range; return out; } // A-02

    const pl = pack.plan_for[priority][repeat][String(lead)];
    out.fallback_level = pl.level;
    out.similar_n = pl.n;
    if (pl.p80 !== null && pl.p80 !== undefined) {
      out.likely_finish = fmtDay(created + pl.p50);
      out.plan_for = fmtDay(created + pl.p80);
    }
    if (!flagged) out.message = msg.ok; // A-03
    else if (out.plan_for !== null && created + pl.p80 > due) out.message = msg.miss_plan.replace("{plan_for}", out.plan_for); // A-04
    else out.message = msg.miss_high;
    return out;
  }

  // ---------------------------------------------------------------- self-test against Python answers
  function selfTest(pack) {
    checkPack(pack);
    const created = pack.settings.test_created;
    const failures = [];
    const cases = pack.test_cases || [];
    for (const c of cases) {
      const task = { priority: c.priority, repeated_task: c.repeated_task, created, due_date: fmtDay(toDay(created) + c.lead_days) };
      const e = c.expected;
      let r;
      try { r = advise(pack, task); } catch (err) {
        if (!e.error) failures.push({ case: c, error: err.message });
        continue;
      }
      if (e.error) { failures.push({ case: c, field: "error", expected: "an error", got: "an answer" }); continue; }
      for (const k of Object.keys(e)) {
        const ok = k === "risk" ? Math.abs(e[k] - r[k]) < 1e-9 : e[k] === r[k];
        if (!ok) failures.push({ case: c, field: k, expected: e[k], got: r[k] });
      }
    }
    const failedCases = new Set(failures.map((f) => f.case)).size;
    return { total: cases.length, failed: failedCases, passed: failures.length === 0, failures };
  }

  const api = { advise, riskCurve, riskBand, selfTest, evaluate, toDay, fmtDay, checkPack };
  root.TaskModel = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
