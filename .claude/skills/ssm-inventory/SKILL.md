---
name: ssm-inventory
description: How to look inside NovaPay's old payouts server (novapay-payouts-legacy) safely through SSM Run Command - find the instance, wake it, send read-only commands, read the output, and record evidence. Use whenever you need to know what is on the legacy server or check its health.
---

# Looking inside the old payouts server with SSM

**SSM Run Command** is a remote control for a server: you send a command, AWS runs it on the server and gives you
the output. No passwords, no SSH keys, no open ports needed. That is why NovaPay reaches the old server only this way.

## 1. Find it and wake it

```bash
novapay legacy start
ID=$(aws ec2 describe-instances \
  --filters "Name=tag:Name,Values=novapay-payouts-legacy" "Name=tag:project,Values=novapay" \
            "Name=instance-state-name,Values=running" \
  --query 'Reservations[0].Instances[0].InstanceId' --output text)
echo "$ID"
```
If `ID` is `None`, the server is not running yet: wait a minute and try again. It stops itself after 30 idle
minutes, so if your commands start failing later, start it again.

Check that SSM can reach it:
```bash
aws ssm describe-instance-information \
  --filters "Key=InstanceIds,Values=$ID" --query 'InstanceInformationList[0].PingStatus' --output text
```
`Online` means ready.

## 2. Send a read-only command and read the answer

A small helper you can define in the shell (keep it for the session):
```bash
ssm_run () {
  local cmd_id
  cmd_id=$(aws ssm send-command --instance-ids "$ID" --document-name AWS-RunShellScript \
    --comment "novapay read-only inventory" \
    --parameters "$(python3 -c 'import json,sys; print(json.dumps({"commands": [sys.argv[1]]}))' "$1")" \
    --query 'Command.CommandId' --output text)
  aws ssm wait command-executed --command-id "$cmd_id" --instance-id "$ID" 2>/dev/null
  aws ssm get-command-invocation --command-id "$cmd_id" --instance-id "$ID" \
    --query '[Status,StandardOutputContent,StandardErrorContent]' --output text
}
ssm_run "uptime"
ssm_run "df -h | head -5"   # pipes and quotes are fine: the helper wraps the command safely
```
Keep each command short and read-only. For long scripts, send several small commands instead of one big one.
Output longer than about 24,000 characters is cut: narrow it down (`head`, `tail`, `grep`).

## 3. A read-only checklist for a server you do not know

Look at each area and write down what you see. These commands only **read**.

| Area | Questions | Commands that help |
|---|---|---|
| The basics | What system, how long up, how busy? | `cat /etc/os-release`, `uptime`, `free -m` |
| Disk | How full? What is taking the space? | `df -h`, then the "biggest folders" command below |
| Scheduled jobs | What runs on a timer, when, and which file defines it? | `ls -la /etc/cron.d/`, `cat /etc/crontab`, `sudo crontab -l`, `systemctl list-timers` |
| Services | What runs all the time? | `systemctl list-units --type=service --state=running` |
| Open ports | What listens for connections? | `sudo ss -tlnp`, then compare with the security group in AWS (below) |
| Logins | Who can log in, and how? | `cat /etc/passwd`, the "SSH settings" command below |
| Logs | What is being written, and how big is it? | `sudo ls -lah /var/log/`, then `sudo tail -n 20` on one file |
| Backups | Is there a backup script? When did it last really work? | look for scripts under `/opt`, then compare with what is in S3 (below) |

Commands with pipes, written out in full:
```bash
ssm_run "sudo du -xh / --max-depth=2 2>/dev/null | sort -h | tail -20"     # biggest folders
ssm_run "sudo sshd -T | grep -Ei 'permitrootlogin|passwordauthentication'"  # SSH settings
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
aws s3 ls "s3://novapay-backups-$ACCOUNT/" --recursive | tail -5          # newest backups (run in HQ, not on the server)
```

Then the AWS side of the same server:
```bash
aws ec2 describe-security-groups --group-ids $(aws ec2 describe-instances --instance-ids "$ID" \
  --query 'Reservations[0].Instances[0].SecurityGroups[].GroupId' --output text) \
  --query 'SecurityGroups[].IpPermissions'
```

## 4. Rules while you look

- **Never change anything** during an inventory: no `rm`, no editing files, no restarting services. Write what you
  would change as a recommendation.
- **Never print a secret.** If a file contains a password or key, write "contains a password" and move on.
- **One finding = one piece of evidence:** the command and the few output lines that prove it.
- Explain each command to the human in one plain sentence before you send it.

## 5. Where the results go

`ops/INVENTORY.md` (what exists and what is wrong, with evidence) and `ops/RUNBOOK.md` (a recipe card per problem).
