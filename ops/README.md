# ops/

This folder is the Infra & Operations team's notebook. It is empty on purpose: **your agent writes it**, with you.

| File | Written in | What it is |
|---|---|---|
| `INVENTORY.md` | Module 1 | What NovaPay runs and where: the old payouts server (what is on it, what runs on a timer, what is open, how full, how backed up) and the serverless side (the API function, its errors, logs and alarms). Every finding with its evidence |
| `RUNBOOK.md` | Module 1 | A recipe card for each problem: how you notice it, how you check it, how you fix it, how you check the fix, who to call |
| `PLAYBOOK.md` | Module 6 | The one page Priya signs: the cases your on-call agent may fix alone. Everything else, it asks |

A good recipe card is short enough to follow at 2 a.m. half asleep. In Module 5 an agent of yours, living in AWS,
follows `RUNBOOK.md` when an alarm wakes it at night, so write it for someone who has never seen NovaPay.

No answers are given here: finding out what is on the server is the project.
