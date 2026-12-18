# CLAUDE.md - NovaPay Infra & Operations

Read `POLICY.md` first, every time. If a request breaks a rule there, stop, say which rule, and ask the human.

## What NovaPay is
A (fictional, bootcamp) payments company in Austin, Texas, for small businesses like Bean & Bloom Coffee.
The AWS account, the app and the work are real. Our manager: Priya Raman, Head of Infra & Operations.

## What this team looks after
- **Serverless app:** the `novapay-api` Lambda function, its logs in CloudWatch and its alarms; pages served
  via CloudFront. See `novapay status` for the address and the `/status` page (amber/red rows).
- **Old payouts server** `novapay-payouts-legacy`: one machine that pays the merchants every evening at 18:00.
  Off most of the time: wake it with `novapay legacy start` before use.

## How we work
- **Scope:** only `novapay-*` names or tag `project=novapay`, only `us-east-1`. Not sure it is NovaPay's? It is not; ask.
- **Hands off:** the `novapay` CloudFormation stack and the `novapay-platform` Lambda (read only); IAM users/keys,
  `NovaPayAgent` / `NovaPayBoundary`, billing, the $50 budget, Organizations, account settings.
- **Legacy server: SSM (Run Command) only, never SSH.** Use the `ssm-inventory` skill.
- **Nothing changes without the human's OK.** Looking is always fine. Any change: List, Explain, Propose
  (change, how to verify, how to undo), Wait for an explicit OK, Do one step at a time, Verify, Write it down.
- **Secrets are never shown.** Say "this file contains a password/key", never print the value (not on screen,
  in files, commits, PRs or messages). Check secrets by name only. Found one by accident? Tell the human where it is.
- **Human-only commands:** `novapay reset`, `novapay destroy`, `novapay handover`. Never run them and never work
  around the guard (`.claude/hooks/guard.py`); explain and wait.
- **Money is integer cents** (`1059` = $10.59), never floats.
- **Tag what you create:** `project=novapay`, plus `managed-by=hand` if made outside code.
- **"Access denied" on everything:** the $50 hard stop may have fired or keys were lost. Stop and tell the human.
- Approvals for this team (legacy server, alarms, logs, on-call): Priya Raman. Anything touching money: Mei Chen.
  Security/access/public: Sam Okafor. Monthly cost: Rachel Kim. In the bootcamp, the human gives every OK.

## Where things go
- `ops/INVENTORY.md`: what exists, where, what looks wrong, each finding with its evidence (command + output).
- `ops/RUNBOOK.md`: one recipe card per problem (notice, check, fix, verify fix, who to call).
- Keep this file up to date with what was done and why.

## Regras de segurança (Sam Okafor)

Nunca deixe a porta 22 aberta para a internet; acesse o servidor só pelo SSM - porque a porta 22 aberta é a primeira que todo atacante tenta
Nunca permita login como root no SSH (`PermitRootLogin no`) - porque um log que diz "foi o root" não diz quem foi
Nunca deixe página de admin ou bucket com dados de cliente aberto para o mundo - porque expõe a conta bancária dos payouts e os recibos dos clientes
Sempre defina uma retenção em todo log group da NovaPay (API: 30 dias) - porque log eterno custa todo mês e guarda dados de cliente demais
Sempre tenha um alarme de erro, testado uma vez, em toda função que o cliente usa - porque senão o lojista avisa antes do alarme
Sempre tenha plano, OK de uma pessoa e nota no repo para toda mudança - porque mudança que ninguém explica é incidente esperando para acontecer
