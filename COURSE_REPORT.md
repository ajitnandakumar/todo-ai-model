# Will I Finish by My Date? Predicting Task Delays

**Data:** 5,000 to-do tasks created in 2025. Each records its priority, recurrence, category, the date the person first set (the **original due date**), any later deadline move, and the completion date.
**Question:** when someone adds a task and picks a due date, can we tell whether they'll miss it, and if so, when they'll realistically finish?

## The short answer

- **Yes, the risk of missing your own date can be predicted.** Three facts known when the task is created are enough: **priority**, **whether it repeats**, and **how many days you give it**. On tasks the model has never seen it scores AUC 0.895 and catches **88% of missed dates**.
- **"If not, when?" can be answered by counting.** The **plan-for date**, the day by which 80% of similar past tasks were done, was met by 85% of test tasks.
- **"What deadline should I set?" cannot be answered from this data.** It has no measure of how much work a task is, and tasks given more time simply took longer.

## Measure delay against the person's own date

The course defines delay against the **final** deadline, after any extensions. That hides most of the problem:

- **27% of tasks** had their deadline moved, and **93% of those** had already missed the original date.
- **Against the final deadline**, 36.5% of tasks are late. **Against the original date**, 48.4% are.

The original date is what the person estimated and committed to, so every result below uses it.

## What drives delay

![Late rate by lead time and priority](sandbox/EXP-002-spike-original-due-date/outputs/fig_late_by_lead_priority.png)

| Matters a lot (share missing their original date) | Makes no difference |
|---|---|
| **Days given:** 8% with 3–5 days, 97% with 15+ days | Category (all 8 are about 43–51%) |
| **Priority:** Urgent 13%, High 30%, Medium 46%, Low 80% | Task type (Deploy, Review, Migrate…) |
| **Recurrence:** Daily 11%, Weekly 15%, one-off 72% | Month, weekday, workload, the task's own history |

Longer deadlines go with *more* lateness, within every priority level. The riskiest tasks are low-priority, one-off, with long deadlines.

## The solution: what the app shows when a task is added

1. **The chance you'll miss your date.**
   - **The model:** logistic regression on the three facts above, trained on 4,000 tasks and tested once on 1,000.
   - **Results:** AUC 0.895 (95% range 0.875–0.914), recall 88%, precision 74%.
   - **The percentages are honest:** predicted and actual rates agree within 8 points in every group. That matters more than the yes/no flag, because about half of all tasks miss their date anyway.
2. **If you're likely to miss it, a plan-for date.**
   - **How it's worked out:** look at past tasks with the same priority, the same recurrence and a deadline within a day of yours (97.8% of tasks have at least 20 such matches), and count by when 80% of them finished.
   - **How well it works:** 85% of test tasks finished by it. Its "likely finish" (the halfway point) was 1.7 days off on average, against 2.6 days for the person's own date.
   - **For tasks flagged and then late:** 78% still finished by the plan-for date.
3. **Advice that keeps your date as the target:**
   - **Low risk:** "Your date looks realistic." No later date is suggested.
   - **High risk:** "You are likely to miss this date. Plan for 23 Jan (80% of similar tasks were done by then). Keep working to your own date."
   - **Deadline under 3 or over 21 days:** "This deadline is outside anything in the data, so the estimate cannot be trusted." No percentage is shown.

A browser viewer (`viewer/index.html`) runs all of this offline. It checks itself against the Python results on every load (620 of 620 cases match).

## Where this can mislead

- **More time does not mean finishing on time.** Each extra day of deadline went with about 1.5 more days of work, so the advice never suggests a longer deadline as the fix. The plan-for date is a buffer to plan around, not a new deadline. This is a correlation, not proven cause and effect.

![Duration follows the time given](sandbox/EXP-001-spike-delay-final-deadline/analysis/figures/fig15_duration_vs_lead.png)

- **Moved deadlines hide lateness** when delay is measured against the final date, as the course's definition does.
- **The flag is broad.** It flags 59% of tasks, because about half miss their date. It catches 81% of tasks whose deadline is later moved, against 95% of the rest.
- **The data is probably synthetic:** categories are perfectly balanced, volume is flat, and timing never matters. Real data will be noisier.
- **It doesn't know the work or the person:** there is no effort estimate and no owner, which are likely the biggest drivers in real life.
- **Priority is chosen by the user,** so people could learn to mark everything Urgent.
- **Some pass marks were narrowly missed and kept as failed:**
  - the model score was 0.895, against a target of 0.90;
  - the plan-for date was met by 85.4%, against a band of 75–85%;
  - a machine-learning version of the plan-for date was 0.014 days better than simple counting, which was kept because its answer explains itself.

## Recommendations

1. **Show the risk percentage when a task is created,** with the plan-for date only when the risk is high.
2. **Keep the person's date as the target.** Use the plan-for date for planning and telling others, not as a new deadline.
3. **Treat a moved deadline as a missed estimate,** and report lateness against the original date.
4. **Collect what's missing:** an effort estimate, the owner, a start date and sub-tasks. These would let the app say how long a task needs, not just how similar tasks went.
5. **Test it:** give similar tasks tighter or looser deadlines at random, to learn whether deadlines really change how long work takes.

---
*How it was done:* three experiments, each with a spec, code, outputs and a report in `sandbox/`:
- **EXP-001:** what drives delay, and a first model against the final deadline.
- **EXP-002:** delay against the original due date.
- **EXP-003:** the plan-for date and the advice rules.

The viewer is in `viewer/`; decisions and their reasons are in `docs/decisions.md`. Run commands are in each folder's README.
