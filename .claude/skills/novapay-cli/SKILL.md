---
name: novapay-cli
description: How to install and use the `novapay` helper command in the HQ session (status, module, fire, deploy, dev, legacy start/stop) and what each one prints. Use whenever you need NovaPay's address, want to know if it is running, load a module's problems, wake or stop the legacy payouts server, fire a test event, or (Dev & QA) run or publish the app.
---

# The `novapay` command

NovaPay itself was built by the **Launch Stack** button (a CloudFormation stack named `novapay` in `us-east-1`).
The `novapay` command is a small helper that runs in the HQ session and talks to that stack. You never need it to
build NovaPay: it is for looking, loading module problems, and practice events.

## Before anything: check who you are

```bash
aws sts get-caller-identity --query Arn --output text
```
It must end in `user/novapay-agent`. If it says anything else, or "Unable to locate credentials", stop: the human
must put the agent's key in HQ Team Secrets (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, variable
`AWS_DEFAULT_REGION=us-east-1`) and **restart the HQ session** so the new secrets load.

## Install (once per HQ computer)

```bash
command -v novapay || curl -fsSL https://novapayus.com/install.sh | bash
novapay status
```
It installs into `$HOME/.local/bin`, which survives restarts of the HQ session. If `novapay` is "not found" right
after installing, open a new terminal or run `export PATH="$HOME/.local/bin:$PATH"`.

## The commands

The outputs below are examples (`<...>` = a message that depends on the module): your address, account and
numbers will differ.

| Command | What it does | Who runs it |
|---|---|---|
| `novapay status` | Is NovaPay running, its address, today's cost, which module is loaded, the legacy server on/off | The agent, any time |
| `novapay module <N>` | Loads module N's planted problems. Module 1 is already loaded by the Launch Stack. Never deletes your work | The agent, first step of each module (from Module 2) |
| `novapay fire <event>` | A realistic practice event: `traffic`, `payout`, `disk-full` (`app-down` arrives in a later module) | The agent, when a lesson asks |
| `novapay legacy start` / `stop` | Wakes or stops the old payouts server `novapay-payouts-legacy` | The agent |
| `novapay dev` | (Dev & QA) Runs a local copy of the app from `app/` with an in-memory database on port 3000 (or the next free one; `--port N` to choose), for HQ Preview | The agent |
| `novapay deploy` | (Dev & QA) Packs `app/` and updates the `novapay-api` function and the pages | The agent, after the human's OK |
| `novapay reset` | Rebuilds the current module from a clean copy | **Only the human**: `! novapay reset` |
| `novapay destroy` | Deletes everything NovaPay at the end of the bootcamp | **Only the human**: `! novapay destroy` |

The guard hook blocks the agent from running `reset` and `destroy`. In the read-only repos (Architecture &
Leadership always, Cloud & DevOps in Module 1) it also blocks `legacy`, `fire`, `module` and `deploy`: there the
human types them with `!` when a lesson asks (for example `! novapay module 2`); `novapay status` always works. If one of them seems needed, explain why and
let the human type it.

### `novapay status`
```
You are novapay-agent in account 123456789012, region us-east-1. OK.
NovaPay: running · Module 1 · Track all
Address: https://d1abcd2efgh3.cloudfront.net   (buy a coffee: https://d1abcd2efgh3.cloudfront.net/pay)
Legacy server: stopped (i-0abc123def4567890) · stops itself after 30 idle minutes
Cost so far ...

Status page (red): https://d1abcd2efgh3.cloudfront.net/status
  ● Checkout       ...one line per area, with its details...
```
The address is also in the CloudFormation stack's **Outputs** tab.

### `novapay module 2`
```
Loading Module 2 (the payouts server is started if needed; about 1-2 minutes)...
<what was loaded>
```
Your repo and your earlier work are never touched.

### `novapay legacy start`
```
Waking the payouts server and waiting until it answers (about 60-90 seconds)...
<the server's state>
```
The legacy server is **off most of the time** to save money. Anything that needs it (SSM commands, the admin page,
the disk) needs `novapay legacy start` first. Commands sent to a stopped server simply fail.

### `novapay fire <event>`
```
novapay fire disk-full
<what was fired> - then watch the "Legacy server" row on /status (about 1-2 minutes)
```
| Event | What happens |
|---|---|
| `disk-full` | The legacy server's disk fills up fast |
| `app-down` | (later module) A bad version of the API is published, so checkout starts failing |
| `payout` | Runs the evening payouts job now instead of waiting for 18:00 |
| `traffic` | A burst of Bean & Bloom customers buying coffee |

### `novapay dev` (Dev & QA)
Run it **from the repo folder** (`cd ~/novapay-dev-qa`): it needs `app/api/novapay_api.py`.
```
NovaPay (local copy, in-memory database) on http://localhost:3000  ·  Ctrl+C to stop
Open it in HQ: Preview (session header) → port 3000 → Open
```
**Never use port 8080**: HQ's own runtime already listens there on the Cloud Computer ("Address already in use").
The default is 3000; if it is busy, `novapay dev` takes the next free port and says so
(`Port 3000 is busy; using 3001 instead.`). Pick one yourself with `novapay dev --port 5173`. HQ Preview opens any
port from 1024 to 65535: open the port the command printed.
The database starts empty every time. Nothing you do here touches AWS. Run it in the background if you also need
the terminal.

### `novapay deploy` (Dev & QA)
Also from the repo folder.
```
Publishing the API function novapay-api...
  novapay-api version 7 is live
  14 page files published (the CDN refreshes in about a minute)
Done. Open https://d1abcd2efgh3.cloudfront.net
```
This changes the live app: run the tests first (`python3 -m pytest app/tests`), show the plan and wait for the
human's OK.

## Good habits
- Start every work session with `novapay status`.
- Quote what the command printed when you report back; never guess an address or a number.
- If a command fails, show the error in plain words and stop. Do not try a different way that skips the tool.
