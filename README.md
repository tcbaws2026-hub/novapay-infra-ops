# NovaPay · Infra & Operations

**AI Agents Bootcamp · Track 1 · The Cloud Bootcamp**

> NovaPay is a fictional fintech created for this bootcamp. The AWS account, the app and the work are real.

## Your story

Imagine your first days working in the **Infra & Operations team** at NovaPay, a payments company in Austin, Texas,
for small businesses like **Bean & Bloom Coffee**. You join as a senior member of the team.

Most of NovaPay is modern and **serverless**: you hand AWS the code, not a server, and it runs only when someone
uses it (like taking a taxi instead of owning a car). But one thing was never moved: **the old payouts server**, a
single machine from the early days that still sends the merchants their money every evening at 18:00. The last
admin left and wrote nothing down.

Your manager is **Priya Raman, Head of Infra & Operations**. Her first words to you:

> "Here's the access. Tell me what we have."

You will not do this work alone. This repo comes with a **team of AI agents**, each one a file in `.claude/agents/`.
You give them the job, they do the work in front of you, and you make the calls.

## The six modules

Every module starts from the result of the one before. The runbook you write in Module 1 is the same runbook your
on-call agent follows in Module 5.

| Module | NovaPay asks | Your agents do | What you SEE |
|---|---|---|---|
| **1 · Map it and write the runbook** | Priya: "Tell me what we have." | `infra-engineer` maps the legacy server (through SSM) and the serverless side; writes `CLAUDE.md`, `ops/INVENTORY.md`, `ops/RUNBOOK.md` | Commands running on the old server; problems on the status page explained one by one |
| **2 · Hardening from one page** | Sam (Security) publishes one page of rules | `security-reviewer` checks, `infra-engineer` fixes, and you save the fix as a skill | The Security row going from red to green |
| **3 · Why is 9:00 slow?** | Bean & Bloom: "Paying takes forever at 9." | Your agent reads CloudWatch through MCP and matches the slow checkout with what runs on the old server | The graph that explains it; checkout fast again |
| **4 · A team of agents** | Priya is away and 20 tickets wait | A coordinator hands tickets to `infra-engineer`, `network-engineer` and `security-reviewer` in parallel; hooks block dangerous commands | Three agents at work at once; a hook stopping a delete live |
| **5 · The on-call agent** | Jordan hands the pager to your team | An agent in AWS (`oncall`, brain = `oncall-engineer.md`) wakes up on an alarm, follows your runbook and e-mails you a fix to approve | The alarm e-mail on your phone; your click; the problem fixed |
| **6 · Agent in production** | Priya: "Fix the known ones while we sleep." | The on-call agent fixes the cases in a signed playbook on its own, writes an audit log, asks you about the rest | "Resolved by agent" on the status page |

What you see here on AWS works the same way on Azure, Google Cloud and Oracle Cloud: only the service names change.

### Portfolio lines

| Module | Portfolio line |
|---|---|
| 1 | NovaPay: Mapping a Serverless App and Its Legacy Server, with Inventory and Runbook, on AWS with AI Agents using Claude Code |
| 2 | NovaPay: Hardening a Legacy Server and a Serverless API from a One-Page Spec with AI Agents using Claude Code Skills |
| 3 | NovaPay: Diagnosing Production API Throttling from CloudWatch with AI Agents using Claude Code and MCP |
| 4 | NovaPay: Clearing an Operations Ticket Queue with a Team of AI Agents using Claude Code, Subagents and Hooks |
| 5 | NovaPay: An Event-Driven On-Call AI Agent on AWS that Proposes Fixes for Approval, Built with AI Agents using Claude Code and the Claude Agent SDK |
| 6 | NovaPay: An Autonomous Incident-Response AI Agent on AWS with a Playbook and Audit Log, Built with AI Agents using Claude Code |

## What is in this repo

| Path | What it is |
|---|---|
| `POLICY.md` | NovaPay's rules for AI agents. Every agent reads it first |
| `.claude/agents/` | Your team: `infra-engineer`, `security-reviewer`, `oncall-engineer` (Module 5), `network-engineer` (Module 4) |
| `.claude/skills/` | Saved recipes: `novapay-cli` (the helper command), `ssm-inventory` (look inside the old server safely) |
| `.claude/settings.json` + `.claude/hooks/guard.py` | The guard: blocks the few commands an agent must never run |
| `ops/` | Where your agent writes the inventory and the runbook |
| `aws-agents/` | Where your on-call agent lives, from Module 5 |
| `CLAUDE.md` | **Not here yet.** Your agent writes it in Module 1: it is the agent's memory of this project |

## Before you start (once, in the Module 1 lessons)

1. **Launch Stack.** Click the Launch Stack button in the lesson. It creates NovaPay in your AWS account (stack name
   `novapay`, region `us-east-1`), the agent's own user `novapay-agent` with its limited permissions, and a **$50
   budget with a hard stop**.
2. **Copy the agent's key.** In the stack's **Outputs** tab, open the link to the secret `novapay-agent-key` in
   Secrets Manager and click **Retrieve secret value**.
3. **Put it in HQ.** In AI Workforce One HQ, open **Team Secrets** and add `AWS_ACCESS_KEY_ID` and
   `AWS_SECRET_ACCESS_KEY` (as secrets) and `AWS_DEFAULT_REGION` = `us-east-1` (as a variable).
4. **Restart the HQ session.** Secrets only reach the session when it starts.
5. **Install the helper.** In the session: `curl -fsSL https://novapayus.com/install.sh | bash`, then
   `novapay status` to see NovaPay's address.

## How to start

1. On GitHub, click **Use this template** → create your own copy of `novapay-infra-ops`.
2. Create a GitHub token limited to that one repo and add it to HQ Team Secrets as `GH_TOKEN`. Restart the session.
3. In your HQ session, ask the agent to clone your repo into your home folder (`~/novapay-infra-ops`).
4. **Connect your repo's agents to HQ** (once): ask the agent to run `bash ~/novapay-infra-ops/setup.sh`, then click **Restart**
   on the session. Why: HQ starts Claude Code in your home folder, and Claude Code reads agents, skills and the guard
   from the folder it starts in or from `~/.claude`. The script links this repo's `.claude/agents`, `.claude/skills` and
   the guard hook into `~/.claude`, and installs the GitHub CLI (`gh`) if it is missing. After the restart, `/agents`
   lists your team.
5. Open `.claude/agents/` together and read `infra-engineer.md`: this is the job description your agent reads every time.
6. Make your first request (type it, or dictate it with Wispr Flow):

> Use the infra-engineer agent. Read POLICY.md, then write a CLAUDE.md for this repo that explains NovaPay, my
> team and how we work. Plan first and wait for my OK.

## The Module 1 project: "Map it and write the runbook"

1. **Your repo, your agents, the agent's memory.** Clone the repo, read the agent files, and let the agent write
   `CLAUDE.md`.
2. **Look at NovaPay.** `novapay status`, open the address and the `/status` page. Note the amber and red rows.
3. **The inventory, plan first.** Ask `infra-engineer` for a plan (read-only) to map:
   - the old payouts server (wake it with `novapay legacy start`), through **SSM**: its scheduled jobs, open ports,
     disk, users, services and backups;
   - the serverless side: the `novapay-api` function, its errors and timeouts, its logs and its alarms.
4. **Approve and watch.** Watch the commands run on the server. Ask "what does that mean?" any time.
5. **`ops/INVENTORY.md`.** What exists, where it runs, and what looks wrong, each finding with its evidence.
6. **`ops/RUNBOOK.md`.** A recipe card per problem: how you notice it, how you check it, how you fix it, how you
   check the fix, who to call. Do not fix anything yet: Priya wants the map first.
7. **"Findings for Priya."** A short list, each finding matched to a row of the status page.
8. **Save your work.** The agent commits and pushes to your repo, explaining each Git step.

**Done means:** `CLAUDE.md`, `ops/INVENTORY.md` and `ops/RUNBOOK.md` are in your GitHub repo, and every red or amber
row on the status page that belongs to your team is explained in them.

**Looking ahead:** in Module 2 you harden the old server and the API from Sam's one page of rules.

## If you get stuck

- Press **Esc** to stop the agent at any time (stuck, slow, wrong direction). Then ask again or correct it.
- To start fresh, create a **new session in HQ**. Your repo and files are still there.

#GoForIT
