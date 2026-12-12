// Checks the JavaScript engine gives the same answers as Python's advise() (EXP-003).
// Usage (from the repo root):  node viewer/tests/run-tests.js [path/to/model-pack.json]
const fs = require("fs");
const path = require("path");
const TaskModel = require("../model-engine.js");

const packPath = process.argv[2] || path.join(__dirname, "..", "model-pack.json");
const pack = JSON.parse(fs.readFileSync(packPath, "utf8"));

// 1. Python parity on every exported test case
const res = TaskModel.selfTest(pack);
const errCases = pack.test_cases.filter((c) => c.expected.error).length;
console.log(`Parity with Python: ${res.total - res.failed}/${res.total} cases match ` +
  `(${res.total - errCases} answers + ${errCases} expected errors)`);
res.failures.slice(0, 10).forEach((f) => console.log("  FAIL", JSON.stringify(f)));

// 2. Behaviour checks the app relies on
let ok = res.passed && res.total === 620;
function check(name, cond) { console.log(`${cond ? "ok  " : "FAIL"} ${name}`); ok = ok && cond; }
const base = { created: "2026-01-01" };
const add = (n) => TaskModel.fmtDay(TaskModel.toDay("2026-01-01") + n);
const adv = (priority, repeated_task, lead) => TaskModel.advise(pack, { ...base, priority, repeated_task, due_date: add(lead) });

check("620 test cases (600 answers + 20 lead-0 errors)", res.total === 620 && errCases === 20);

// low-risk in-range task: realistic message, no date in it, no dates shown
const lows = [];
for (const p of pack.inputs.priorities) for (const r of pack.inputs.repeats) for (let L = 3; L <= 21; L++) {
  const a = adv(p, r, L); if (!a.flagged) lows.push(a);
}
check("every low-risk in-range task: 'Your date looks realistic.' with no date in the message",
  lows.length > 0 && lows.every((a) => a.message === pack.messages.ok && !/\d{4}-\d{2}-\d{2}/.test(a.message)));

// outside 3-21: A-02 for every combination, even when flagged
let outCount = 0, outFlagged = 0, outOk = true;
for (const p of pack.inputs.priorities) for (const r of pack.inputs.repeats) for (const L of [1, 2, 22, 25, 30, 90]) {
  const a = adv(p, r, L); outCount++; if (a.flagged) outFlagged++;
  if (a.message !== pack.messages.out_of_range || a.plan_for !== null || a.likely_finish !== null || !a.extrapolated) outOk = false;
}
check(`all ${outCount} deadlines outside 3-21 get the A-02 message and no dates (${outFlagged} of them flagged)`, outOk && outFlagged > 0);

const human = adv("High", "None", 2);
check("High, one-off, 2 days gets A-02", human.message === pack.messages.out_of_range && human.extrapolated);

// A-04: flagged task with a plan-for date after the due date
const a4 = adv("Low", "None", 9);
check("flagged in-range task: plan-for date in the message",
  a4.flagged && a4.plan_for !== null && a4.message.includes(a4.plan_for) && a4.message.endsWith("Keep working to your own date."));

// flagged with no plan-for date or plan-for not after due: 'The risk is high.'
let highCount = 0, highOk = true;
for (const p of pack.inputs.priorities) for (const r of pack.inputs.repeats) for (let L = 3; L <= 21; L++) {
  const a = adv(p, r, L);
  const planAfter = a.plan_for !== null && TaskModel.toDay(a.plan_for) > TaskModel.toDay(add(L));
  if (a.flagged && !planAfter) { highCount++; if (a.message !== pack.messages.miss_high) highOk = false; }
}
check(`flagged without a later plan-for date gets 'The risk is high.' (${highCount} cases)`, highCount > 0 && highOk);

// lead 0, negative lead, unknown inputs: errors, no estimate
function throwsA00(fn) { try { fn(); } catch (e) { return /^A-00/.test(e.message); } return false; }
check("a lead of 0 is an error", throwsA00(() => adv("Low", "None", 0)));
check("a due date before the creation date is an error", throwsA00(() => adv("Low", "None", -3)));
check("unknown priority is an error", throwsA00(() => adv("Critical", "None", 10)));
check("unknown recurrence is an error", throwsA00(() => adv("Low", "Yearly", 10)));

// format-1 pack is rejected with a clear message
let msg = "";
try { TaskModel.advise({ pack_format: 1 }, { ...base, priority: "Low", repeated_task: "None", due_date: add(10) }); } catch (e) { msg = e.message; }
check("a format-1 pack is rejected with a clear message", /format 1/.test(msg) && /format 2/.test(msg));
msg = "";
try { TaskModel.selfTest({ pack_format: 1 }); } catch (e) { msg = e.message; }
check("selfTest rejects a format-1 pack too", /format 2/.test(msg));

// chart curve and model-type errors
const curve = TaskModel.riskCurve(pack, "Medium", "None", 1, 30);
check("risk curve covers leads 1-30", curve.length === 30 && curve[0].lead === 1 && curve[29].lead === 30);
let threw = false;
try { TaskModel.evaluate({ type: "tree" }, {}); } catch (e) { threw = /Unsupported model type/.test(e.message); }
check("unsupported model type gives a clear error", threw);
threw = false;
try { TaskModel.evaluate({ type: "logistic", intercept: 0, categorical: [], numeric: [{ feature: "assignee_load", mean: 0, scale: 1, weight: 1 }] }, {}); } catch (e) { threw = /assignee_load/.test(e.message); }
check("model needing an unknown input names it in the error", threw);

console.log(ok ? "\nALL TESTS PASSED" : "\nSOME TESTS FAILED");
process.exit(ok ? 0 : 1);
