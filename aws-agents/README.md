# aws-agents/ (from Module 5)

Empty for now. In Module 5 your **on-call agent** moves here and goes to live in AWS.

- It is a small Python program that uses the **Claude Agent SDK** (the engine of Claude Code as a library).
- Its brain is the same file you meet in Module 1: `.claude/agents/oncall-engineer.md`. Its recipes are your
  `ops/RUNBOOK.md` and the skills in `.claude/skills/`.
- It runs as an AWS Lambda function that sleeps until something happens. When the old server's disk alarm fires,
  AWS wakes it, it checks the server through SSM, and it e-mails you a fix with **Approve / Reject**.
- In Module 6 it fixes the cases in Priya's signed `PLAYBOOK.md` on its own and writes every action to an audit log.

The Module 5 lessons give you the starter files for this folder and the command that ships the agent to AWS.
You will also need the $10 Anthropic API credit announced in Module 1.

The same idea works on Azure (Functions + Event Grid), Google Cloud (Cloud Run + Eventarc) and Oracle Cloud
(OCI Functions + Events).
