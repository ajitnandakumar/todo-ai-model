/*
 * Task model engine - runs an exported "model pack" in the browser (or Node for tests).
 *
 * The app only ever calls:  TaskModel.scoreTask(pack, task)
 * The pack (model-pack.json) holds the model FORMULA (weights), the deadline tables and test cases.
 * This file knows how to evaluate each supported model type. To support a new model type
 * (e.g. decision trees), add one case to evaluate() - nothing else in the app changes.
 *
 * Mirrors sandbox/EXP-001-spike-delay-final-deadline/analysis/06_score_task.py; selfTest() proves both give the same answers.
 */
(function (root) {
  "use strict";

  const DAY_MS = 86400000;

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

  // ---------------------------------------------------------------- features
  // Every input a model may ask for. A model needing anything else fails loudly in evaluate().
  function buildFeatures(pack, t) {
    const lead = t.lead_days;
    const level = pack.inputs.priority_level[t.priority];
    const f = {
      "Priority": t.priority,
      "Repeated Task": t.repeated_task,
      "allocated_lead_days": lead,
      "lead_sq": lead * lead,
      "lead_x_priority": lead * level,
      "priority_level": level,
      "Shift Reason": "None", "is_shifted": 0, "shift_count": 0, "shift_days": 0,
      "shift_ratio": 0, "final_lead_days": lead,
    };
    if (t.shift_days) {
      Object.assign(f, {
        "Shift Reason": t.shift_reason, "is_shifted": 1, "shift_count": t.shift_count || 1,
        "shift_days": t.shift_days, "shift_ratio": t.shift_days / lead, "final_lead_days": lead + t.shift_days,
      });
    }
    return f;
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

  function riskBand(pack, p, threshold) {
    const b = pack.settings.risk_bands;
    if (p < b.low_below) return "Low";
    if (p < threshold) return "Medium";
    if (p < b.very_high_from) return "High";
    return "Very high";
  }

  function delayRisk(pack, priority, repeat, lead) {
    const m = pack.delay_model;
    const p = evaluate(m, buildFeatures(pack, { priority, repeated_task: repeat, lead_days: lead }));
    return { probability: p, band: riskBand(pack, p, m.threshold), flagged: p >= m.threshold, lead_days: lead };
  }

  function riskCurve(pack, priority, repeat, fromLead, toLead) {
    const out = [];
    for (let L = fromLead; L <= toLead; L++) out.push({ lead: L, risk: delayRisk(pack, priority, repeat, L).probability });
    return out;
  }

  // Rule B: longest lead (observed range) with risk <= target
  function ruleB(pack, priority, repeat) {
    const [lo, hi] = pack.settings.observed_lead_days;
    const target = pack.settings.risk_target_rule_b;
    let best = null;
    const curve = riskCurve(pack, priority, repeat, lo, hi);
    for (const pt of curve) if (pt.risk <= target) best = pt.lead;
    return { days: best, lowestRisk: curve[0].risk };
  }

  function parseName(name) {
    const m = /^(\S+)\s+(.+?)(?:\s+#\d+)?$/.exec((name || "").trim());
    return m ? { verb: m[1], component: m[2] } : null;
  }

  function similarTasks(pack, name, priority, repeat) {
    const n = parseName(name);
    if (!n) return [];
    const s = pack.similar_tasks;
    const one = s.by_type_priority_repeat[`${n.verb}|${n.component}|${priority}|${repeat}`];
    const all = s.by_type[`${n.verb}|${n.component}`];
    return [
      { match: `'${n.verb} ${n.component}' with same priority and recurrence`, ...(one || { n: 0 }) },
      { match: `'${n.verb} ${n.component}', any priority or recurrence`, ...(all || { n: 0 }) },
    ];
  }

  // ---------------------------------------------------------------- main entry point
  function scoreTask(pack, task) {
    const priority = task.priority;
    const repeat = [null, undefined, "", "No"].includes(task.repeated_task) ? "None" : task.repeated_task;
    if (!pack.inputs.priorities.includes(priority)) throw new Error(`priority must be one of ${pack.inputs.priorities}`);
    if (!pack.inputs.repeats.includes(repeat)) throw new Error(`repeated_task must be one of ${pack.inputs.repeats}`);
    const created = toDay(task.created);
    const due = toDay(task.due_date);
    const shifted = toDay(task.shifted_due_date);
    const [obsLo, obsHi] = pack.settings.observed_lead_days;
    const growth = pack.settings.duration_growth_per_extra_day;
    const notes = [];

    // Rule A - typical duration (P80 of past tasks of this priority x recurrence)
    const ra = (pack.deadline.rule_a[priority] || {})[repeat] || pack.deadline.rule_a_fallback;
    const result = {
      task: { name: task.name, priority, repeated_task: repeat, created: fmtDay(created), due_date: due === null ? null : fmtDay(due) },
      suggestion: {
        likely_days: ra.p50_days, likely_finish: fmtDay(created + ra.p50_days),
        suggested_days: ra.p80_days, suggested_deadline: fmtDay(created + ra.p80_days),
      },
    };

    // Rule B - longest deadline people actually tend to meet
    const rb = ruleB(pack, priority, repeat);
    result.suggestion_rule_b = { days: rb.days, deadline: rb.days === null ? null : fmtDay(created + rb.days) };
    if (rb.days === null) {
      notes.push(`Rule B: no deadline between ${obsLo} and ${obsHi} days keeps delay risk under ` +
        `${Math.round(pack.settings.risk_target_rule_b * 100)}% (lowest is ${Math.round(rb.lowestRisk * 100)}% at ${obsLo} days). ` +
        "Consider raising priority, splitting the task, or making it recurring.");
    }
    if (ra.p80_days > obsHi) {
      notes.push(`Rule A suggests ${ra.p80_days} days, longer than any deadline in the data (max ${obsHi}). ` +
        "A long deadline may itself stretch the task - consider splitting it.");
    }

    result.risk_at_suggested_deadline = delayRisk(pack, priority, repeat, ra.p80_days);
    if (result.risk_at_suggested_deadline.flagged) {
      const bTxt = rb.days !== null ? `Rule B suggests ${rb.days} days instead` : "Rule B finds no deadline that keeps the risk low";
      notes.push(`Conflict: Rule A (${ra.p80_days} days) covers 80% of past durations, but tasks GIVEN ${ra.p80_days} days ` +
        `usually overran them (risk ${Math.round(result.risk_at_suggested_deadline.probability * 100)}%). ${bTxt}. ` +
        `Longer deadlines went with longer durations (~${growth} days per extra day given), so a tighter deadline or ` +
        "splitting the task may work better than more time. (Correlation in probably synthetic data, not proven cause.)");
    }

    // The user's own due date
    if (due !== null) {
      const lead = due - created;
      if (lead < 1) throw new Error("Due date must be after the creation date");
      const risk = delayRisk(pack, priority, repeat, lead);
      const table = ((pack.deadline.due_check_p80[priority] || {})[repeat] || {});
      let safe, basedOn;
      if (String(lead) in table) {
        safe = table[String(lead)];
        basedOn = "past tasks with the same priority, recurrence and lead time";
      } else {
        safe = ra.p80_days;
        basedOn = "priority + recurrence only (no past task had this exact lead time)";
        notes.push(`A ${lead}-day deadline was never seen with this priority/recurrence; the check uses Rule A instead.`);
      }
      const recommended = Math.max(lead, safe);
      result.your_due_date = {
        lead_days: lead, delay_risk: risk, safe_finish_days: safe, based_on: basedOn,
        recommended_deadline: fmtDay(created + recommended), recommended_lead_days: recommended,
        recommendation: recommended === lead ? "Keep your due date"
          : `Move the deadline out by ${recommended - lead} day(s), or reduce the scope / raise priority`,
      };
      if (recommended > obsHi) notes.push(`Recommended ${recommended} days is beyond any deadline in the data (max ${obsHi}); untested.`);
      if (lead < obsLo || lead > obsHi) notes.push(`A ${lead}-day deadline is outside the range seen in the data (${obsLo}-${obsHi}); risk is an extrapolation.`);

      // Deadline was shifted -> shift-aware model
      if (shifted !== null) {
        if (!pack.inputs.shift_reasons.includes(task.shift_reason)) throw new Error(`shift reason must be one of ${pack.inputs.shift_reasons}`);
        const shiftDays = shifted - due;
        if (shiftDays <= 0) throw new Error("New deadline must be after the original due date");
        const f = buildFeatures(pack, { priority, repeated_task: repeat, lead_days: lead, shift_days: shiftDays,
          shift_reason: task.shift_reason, shift_count: task.shift_count || 1 });
        const pb = evaluate(pack.shift_model, f);
        result.after_shift = { new_deadline: fmtDay(shifted), shift_days: shiftDays, delay_probability: pb,
          band: riskBand(pack, pb, pack.shift_model.threshold), change_vs_before: pb - risk.probability };
      }
    } else {
      notes.push("No due date given: risk is shown for the suggested deadline only.");
    }

    result.similar_past_tasks = similarTasks(pack, task.name, priority, repeat);
    result.notes = notes;
    return result;
  }

  // ---------------------------------------------------------------- self-test against Python answers
  function selfTest(pack) {
    const created = "2026-01-01";
    const failures = [];
    const cases = pack.test_cases || [];
    for (const c of cases) {
      const dueDay = toDay(created) + c.lead_days;
      const task = { name: "Test Task", priority: c.priority, repeated_task: c.repeated_task, created, due_date: fmtDay(dueDay) };
      if (c.shift_days) Object.assign(task, { shifted_due_date: fmtDay(dueDay + c.shift_days), shift_reason: c.shift_reason, shift_count: c.shift_count });
      let r;
      try { r = scoreTask(pack, task); } catch (e) { failures.push({ case: c, error: e.message }); continue; }
      const e = c.expected;
      const got = {
        risk_a: r.your_due_date.delay_risk.probability, rule_a_p50_days: r.suggestion.likely_days,
        rule_a_p80_days: r.suggestion.suggested_days, rule_b_days: r.suggestion_rule_b.days,
        due_check_safe_days: r.your_due_date.safe_finish_days,
      };
      if (c.shift_days) got.risk_b = r.after_shift.delay_probability;
      for (const k of Object.keys(e)) {
        const ok = typeof e[k] === "number" && !Number.isInteger(e[k]) ? Math.abs(e[k] - got[k]) < 1e-9 : e[k] === got[k];
        if (!ok) failures.push({ case: c, field: k, expected: e[k], got: got[k] });
      }
    }
    const failedCases = new Set(failures.map((f) => f.case)).size;
    return { total: cases.length, failed: failedCases, passed: failures.length === 0, failures };
  }

  const api = { scoreTask, delayRisk, riskCurve, ruleB, selfTest, evaluate, toDay, fmtDay, parseName };
  root.TaskModel = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
