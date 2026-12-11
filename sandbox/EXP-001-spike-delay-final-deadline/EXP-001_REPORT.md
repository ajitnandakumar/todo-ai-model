# Predicting Task Delays and Suggesting Deadlines

**Data:** 5,000 tasks created in 2025. Each one records its priority, recurrence, category, original due date, any deadline shift, and its completion date.
**Question:** When a task is created, can we tell whether it will finish late, and suggest a deadline it will actually meet?

## The short answer

- **Yes, delay can be predicted when a task is created.** Three facts are enough: **priority**, **whether the task repeats**, and **how much time it is given**. With only these, the model catches about **9 in 10 delays** on tasks it has never seen.
- **Suggesting a deadline is harder.** In this data, tasks with longer deadlines took longer to finish. **Every extra day given went with about 1.5 extra days of work.** So the obvious fix, giving risky tasks more time, may not work.

## What drives delay

![Delay rate by priority and lead time](analysis/figures/fig05_priority_x_lead.png)

| Matters a lot | Makes no difference |
|---|---|
| **Lead time:** 3% late with 3–5 days, 89% late with 15+ days | Category (all 8 are about 36% late) |
| **Priority:** Urgent 1% late, Low 74% | Task type (Deploy, Review, Migrate…) |
| **Recurrence:** Daily 4% late, one-off 58% | Month, weekday, weekend due dates |
| | Workload and past history of the same task |

The riskiest group is **low-priority, one-off tasks with long deadlines**: 81% are late. Urgent and recurring tasks are almost never late.

## The solution: three things shown when a task is created

**1. Delay-risk flag.** A simple model estimates the chance the task finishes late.
- It catches **87% of delays** on unseen tasks.
- About **7 in 10 flags turn out to be real delays.**
- It flags about 44% of tasks.

The cut-off deliberately favours catching delays over avoiding false alarms. A simple lookup table (priority × repeat × lead time) performs almost as well, so nothing complex is needed. Re-scoring a task when its deadline is moved adds almost nothing.

**2. Suggested deadline, using two rules.**

![Duration follows the time given](analysis/figures/fig15_duration_vs_lead.png)

- **Rule A, "typical duration":** the deadline that 80% of similar past tasks finished within. On test data, **83%** of tasks finished by this deadline. Only **50%** finished by the due dates users set themselves.
- **Rule B, "a deadline people actually meet":** the longest deadline at which similar past tasks were rarely late (20% risk or less).

| Task type | Rule A | Late if given Rule A's deadline | Rule B |
|---|---|---|---|
| Urgent, any | 2–12 days | ≤ 5% | agrees |
| Medium, recurring | 6–11 days | ≤ 10% | agrees |
| High, one-off | 16 days | 54% | **~9–10 days** |
| Medium, one-off | 20 days | 95% | **no deadline gets below ~25%**; shortest is best |
| Low, one-off | 26 days | ~100% | **none:** late 100% at every deadline from 6 to 21 days |

The two rules agree for 13 of the 20 priority × repeat combinations. Where they **conflict (7 of 20)**, the app shows both, with a note: *a tighter deadline, or splitting the task, may work better than more time.*

**3. Similar past tasks**, shown as context ("tasks like this took ~12 days; 39% were late"). I tested using the task's own history to adjust the estimate, and it made predictions *worse*. So past tasks are shown to the user but not used to set the deadline.

## Where this can mislead

- **More time ≠ more likely to finish.** Tasks expand to fill the deadline. This is a correlation, not proven cause and effect.
- **Deadline shifts hide lateness.** 27% of tasks were shifted, and **93% of those missed their original date**. Only 48% count as "delayed", because delay is measured against the moved deadline. Shifted tasks also look riskier only because risky tasks get shifted. Taking that into account, the shift itself slightly *reduces* delay.
- **The data is probably synthetic.** Categories are perfectly balanced, monthly volume is flat, lateness is capped at ±5 days, and timing never matters. Real data will be noisier, and accuracy will be lower.
- **It doesn't know who does the work, or how much effort a task needs.** These are probably the biggest drivers in real life.
- **Priority is chosen by the user.** If people learn that "Urgent" means low risk, they may mark everything Urgent.
- **Blind spot:** the model catches only **46% of delays on High-priority tasks**, because they're rarely late.

## Recommendations

1. **Show the risk flag when a task is created.** Nudge hardest on low-priority, one-off tasks with deadlines over ~10 days.
2. **Pre-fill deadlines from Rule A where the rules agree.** For conflicting task types, suggest **breaking the task into smaller steps with short deadlines** instead of more time.
3. **Treat a deadline extension as a warning sign**, and report lateness against the **original** date as well as the final one.
4. **Collect what's missing:** who owns the task, an effort estimate, a start date, and sub-tasks. That breaks the "deadline sets the duration" loop.
5. **Test it:** give similar tasks tighter or looser deadlines at random, to learn whether tighter deadlines really cut delays.

---
*How to reproduce:* run the scripts in `analysis/` in order, `01_data_audit.py` through `06_score_task.py`. `06_score_task.py` contains `score_task()`, which returns the risk, both deadline suggestions and similar past tasks for a new task. All charts are in `analysis/figures/`. Commands, run from the repo root: see `README.md` in this folder.
