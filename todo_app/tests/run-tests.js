// Checks the JavaScript engine gives the same answers as Python's score_task().
// Usage (from the Dataset folder):  node todo_app/tests/run-tests.js [path/to/model-pack.json]
const fs = require("fs");
const path = require("path");
const TaskModel = require("../model-engine.js");

const packPath = process.argv[2] || path.join(__dirname, "..", "model-pack.json");
const pack = JSON.parse(fs.readFileSync(packPath, "utf8"));

// 1. Python parity on every exported test case
const res = TaskModel.selfTest(pack);
console.log(`Parity with Python: ${res.total - res.failed}/${res.total} cases match`);
res.failures.slice(0, 10).forEach((f) => console.log("  FAIL", JSON.stringify(f)));

// 2. Behaviour checks the app relies on
let ok = res.passed;
function check(name, cond) { console.log(`${cond ? "ok  " : "FAIL"} ${name}`); ok = ok && cond; }
const r = TaskModel.scoreTask(pack, { name: "Migrate Billing Pipeline", priority: "Medium", repeated_task: "None", created: "2026-01-05" });
check("no due date -> Rule A 20 days, Rule B 5 days", r.suggestion.suggested_days === 20 && r.suggestion_rule_b.days === 5);
check("conflict note shown for Medium one-off", r.notes.some((n) => n.startsWith("Conflict")));
check("similar tasks found from task name", r.similar_past_tasks[0].n === 10 && r.similar_past_tasks[1].n === 54);
const low = TaskModel.scoreTask(pack, { name: "x", priority: "Low", repeated_task: "None", created: "2026-01-05", due_date: "2026-01-25" });
check("Low one-off: Rule B none + recommend +14 days", low.suggestion_rule_b.days === null && low.your_due_date.recommended_lead_days === 34);
const urg = TaskModel.scoreTask(pack, { name: "x", priority: "Urgent", repeated_task: "Weekly", created: "2026-01-05", due_date: "2026-01-09" });
check("Urgent weekly 4 days -> Low risk, keep date", urg.your_due_date.delay_risk.band === "Low" && urg.your_due_date.recommendation === "Keep your due date");
let threw = false;
try { TaskModel.scoreTask(pack, { name: "x", priority: "Low", repeated_task: "None", created: "2026-01-05", due_date: "2026-01-05" }); } catch (e) { threw = true; }
check("due date on creation day is rejected", threw);
threw = false;
try { TaskModel.evaluate({ type: "tree" }, {}); } catch (e) { threw = /Unsupported model type/.test(e.message); }
check("unsupported model type gives a clear error", threw);
threw = false;
try { TaskModel.evaluate({ type: "logistic", intercept: 0, categorical: [], numeric: [{ feature: "assignee_load", mean: 0, scale: 1, weight: 1 }] }, {}); } catch (e) { threw = /assignee_load/.test(e.message); }
check("model needing an unknown input names it in the error", threw);

console.log(ok ? "\nALL TESTS PASSED" : "\nSOME TESTS FAILED");
process.exit(ok ? 0 : 1);
