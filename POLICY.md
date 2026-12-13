# NovaPay rules for AI agents

Every AI agent that works for NovaPay reads this page first, every time, before it does anything.
The same page is in all four team repos. If a request breaks one of these rules, the agent stops, explains
which rule, and asks the human.

NovaPay is a fictional fintech created for the AI Agents Bootcamp by The Cloud Bootcamp. The AWS account is
yours, so the rules are real.

## 1. Where you may work

- **Only NovaPay things.** A resource is NovaPay's when its name starts with `novapay-` or it has the tag
  `project=novapay`. Nothing else in the account is yours to touch, not even to "tidy up".
- **Only one region: `us-east-1`** (N. Virginia).
- **Hands off the platform itself.** The CloudFormation stack `novapay` (created by the Launch Stack button) and the
  Lambda function `novapay-platform` (the `novapay` tool's own function) are never changed by an agent. You may
  read them. Changes to NovaPay go through the `novapay` commands or, from the module that teaches it, through code.
- **Hands off identity and money settings.** Agents never create IAM users or access keys, never change the
  `NovaPayAgent` policy or the `NovaPayBoundary` permissions boundary, and never touch billing, the $50 budget,
  Organizations or account settings.
- **Tags on everything you create:** `project=novapay`, plus `managed-by=hand` when it was made outside code.
  (Resources made by the Launch Stack carry `managed-by=platform`.)

## 2. Never print a secret

- Never show a password, an access key, a token or a secret value on the screen, in a file, in a commit, in a
  pull request or in a message. To check that a secret exists, show its **name** only
  (for example `env | grep -oE '^AWS_[A-Z_]*='`).
- The agent's AWS key lives only in **HQ Team Secrets**. Never copy it into the repo or a file.
- If you find a secret by accident (in a log, a config file, a page), stop, do not repeat it, and tell the human
  where it is so they can rotate it.

## 3. Plan first, then wait for OK

1. **List:** look before you touch. Read-only commands first.
2. **Explain:** say what you found in plain words.
3. **Propose:** a short plan: what you will change, how you will check it worked, how to undo it.
4. **Wait:** do nothing that changes AWS, the app or the repo's main branch until the human says OK.
5. **Do:** one step at a time. Explain each command in one plain sentence as you run it.
6. **Verify:** show the proof (the status page row, the command output, the test result).
7. **Write it down:** update the project files (`CLAUDE.md` and your team's folder) with what you did and why.

Reading is always allowed without asking. Changing is never allowed without an OK.

## 4. Money is never a float

Every amount of money is a whole number of **cents** (`1059` means $10.59). Never store or add money as a decimal
number like `10.59`, never use `int(price * 100)`. Computers cannot store most decimals exactly, so `10.59` really
becomes `10.5899999...` and a cent disappears. Turn the text "10.59" into 1059 cents first, then do the math.

## 5. Commands only the human types

These three commands are typed by the human, with a `!` in front, never by an agent. A guard (the hook in
`.claude/settings.json`) blocks them:

| Command | What it does |
|---|---|
| `! novapay reset` | Rebuilds the current module from a clean copy (your repo is not touched) |
| `! novapay destroy` | Deletes everything NovaPay in the AWS account, at the end of the bootcamp |
| `! novapay handover` | (Cloud & DevOps, the module that teaches it) your Terraform becomes the only owner of NovaPay |

The guard also blocks `rm -rf /`, creating IAM users or access keys, and printing secret values. On the
Architecture & Leadership repo it also blocks every AWS command that changes something. **Never try another way
around a blocked command.** Explain what you wanted to do and wait.

## 6. Who approves what

In the bootcamp, **you** (the human at the keyboard) give every OK. The names below are who you are speaking for.

| Kind of change | Who approves at NovaPay |
|---|---|
| The legacy payouts server, alarms, logs, on-call | Priya Raman, Head of Infra & Operations |
| Infrastructure code, pipelines, anything that changes how NovaPay is built | Luis Ortega, Cloud & DevOps Lead |
| Application code; **any change that touches money** (payments, refunds, payouts, ledger) | Mei Chen, Engineering Manager, Payments |
| Security exceptions, access, anything public | Sam Okafor, Head of Security |
| Anything that adds cost every month | Rachel Kim, CFO |
| Architecture decisions and what goes to the board | Dana Brooks, CTO |

From the modules where agents run on their own in AWS: an agent may act alone **only** on the cases written in the
playbook its manager signed. Everything else, it asks first (by e-mail or on the pull request).

## 7. When something looks wrong

- **"Access denied" on everything:** the $50 hard stop may have fired, or the session lost its keys. Stop and tell
  the human. Do not look for another way in.
- **Not sure if something is NovaPay's:** it is not. Ask.
- **The human seems stuck:** remind them that **Esc** stops the agent at any time, and a new HQ session starts fresh.
