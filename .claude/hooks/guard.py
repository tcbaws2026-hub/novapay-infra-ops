#!/usr/bin/env python3
"""NovaPay guard: a PreToolUse hook for the Bash tool.

Claude Code runs this script before every Bash command the agent wants to run.
It reads the hook message (JSON) from stdin. If the command is one of the few
things an agent must never do at NovaPay, it prints a friendly reason to stderr
and exits with code 2: Claude Code then cancels the command and shows the reason
to the agent. Anything else exits with code 0 and runs normally.

Think of it as a guard at the door: it does not slow down normal work, it only
stops the handful of commands that could hurt NovaPay or your AWS account.
"""
import json
import os
import re
import shlex
import sys

# Track 1 (Infra & Operations): False. Your agent runs commands on the payouts server.
READ_ONLY_AWS = False

STUDENT_ONLY = (
    "Only you, the human, type this command, with a ! in front "
    "(for example `! novapay reset`). The agent never runs it."
)

# Text patterns checked against the whole command line.
BLOCKED_PATTERNS = [
    (r"\bnovapay\s+reset\b",
     "`novapay reset` rebuilds the current module from a clean copy. " + STUDENT_ONLY),
    (r"\bnovapay\s+destroy\b",
     "`novapay destroy` deletes everything NovaPay in your AWS account. " + STUDENT_ONLY),
    (r"\bnovapay\s+handover\b",
     "`novapay handover` changes who owns NovaPay's infrastructure. " + STUDENT_ONLY),
    (r"--no-preserve-root\b",
     "This would delete the whole computer, starting from the root folder /."),
]

# AWS CLI calls blocked in every repo: (service, operation) -> reason.
BLOCKED_AWS = {
    ("iam", "create-user"):
        "Agents never create IAM users. NovaPay has exactly one agent user, novapay-agent, "
        "and it was created by the Launch Stack.",
    ("iam", "create-access-key"):
        "Agents never create access keys. Your key was created by the Launch Stack and "
        "lives only in HQ Team Secrets.",
    ("secretsmanager", "get-secret-value"):
        "This would print a secret on the screen. NovaPay rule: never print a secret. "
        "You (the human) copy keys from the AWS console yourself.",
}

# Read-only verbs allowed when READ_ONLY_AWS is True.
READ_ONLY_PREFIXES = ("describe-", "list-", "get-", "lookup-")
READ_ONLY_SERVICES = ("sts", "pricing")
# Global AWS CLI options that take a value (so the value is not the service name).
GLOBAL_WITH_VALUE = {
    "--region", "--profile", "--output", "--query", "--endpoint-url",
    "--cli-read-timeout", "--cli-connect-timeout", "--color", "--ca-bundle",
    "--cli-binary-format",
}

SEGMENT_SPLIT = re.compile(r"&&|\|\||;|\||\n|\$\(|`|\(|\)")


def tokens_of(segment):
    try:
        return shlex.split(segment)
    except ValueError:
        return segment.split()


WRAPPERS = {"sudo", "env", "time", "nohup", "command", "exec", "xargs", "nice", "timeout", "watch"}
SHELLS = {"bash", "sh", "zsh", "dash"}


def command_position(toks):
    """Drop `FOO=bar`, `sudo`, `env`, `timeout 30`... so toks[0] is the real program."""
    toks = list(toks)
    while toks:
        t = toks[0]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t) or os.path.basename(t) in WRAPPERS \
                or t.startswith("-") or re.match(r"^\d+[smhd]?$", t):
            toks.pop(0)
            continue
        break
    return toks


def check_rm(toks):
    """Block `rm -rf /` and `rm -rf /*` (the whole computer)."""
    if os.path.basename(toks[0]) != "rm":
        return None
    args = toks[1:]
    flags = "".join(a.lstrip("-") for a in args if a.startswith("-") and not a.startswith("--"))
    long_flags = {a for a in args if a.startswith("--")}
    recursive = "r" in flags or "R" in flags or "--recursive" in long_flags
    force = "f" in flags or "--force" in long_flags
    targets = [a for a in args if not a.startswith("-")]
    if recursive and force and any(t in ("/", "/*") for t in targets):
        return "`rm -rf /` would delete the whole computer, starting from the root folder /."
    return None


def check_aws(toks):
    """Check an `aws <service> <operation> ...` call."""
    if os.path.basename(toks[0]) != "aws":
        return None
    positional = []
    skip = False
    for tok in toks[1:]:
        if skip:
            skip = False
            continue
        if tok.startswith("--"):
            if "=" not in tok and tok in GLOBAL_WITH_VALUE:
                skip = True
            continue
        if tok.startswith("-"):
            continue
        positional.append(tok)
        if len(positional) == 2:
            break
    if not positional:
        return None  # e.g. `aws --version`
    service = positional[0]
    operation = positional[1] if len(positional) > 1 else ""

    reason = BLOCKED_AWS.get((service, operation))
    if reason:
        return reason
    if service == "ssm" and operation in ("get-parameter", "get-parameters") \
            and "--with-decryption" in toks:
        return ("This would print a secret value from Parameter Store. "
                "NovaPay rule: never print a secret.")

    if READ_ONLY_AWS:
        allowed = (
            service in READ_ONLY_SERVICES
            or operation.startswith(READ_ONLY_PREFIXES)
            or operation in ("help", "wait")
            or (service == "s3" and operation == "ls")
            or (service == "configure" and operation in ("list", "get"))
        )
        if not allowed:
            return (
                f"`aws {service} {operation}` is not a read-only command. In this module your "
                "team only reads the account: use describe-*, list-*, get-*, "
                "lookup-*, sts, pricing or ce get-*. If something must change, write it down "
                "as a recommendation for the team that owns it."
            )
    return None


READ_ONLY_NOVAPAY = re.compile(r"\bnovapay\s+(legacy|fire|module|deploy)\b")


def find_problem(command, depth=0):
    for pattern, reason in BLOCKED_PATTERNS:
        if re.search(pattern, command):
            return reason
    if READ_ONLY_AWS:
        m = READ_ONLY_NOVAPAY.search(command)
        if m:
            return (f"`novapay {m.group(1)}` changes NovaPay (it starts, stops or changes things). "
                    "In this module your team only reads the account: `novapay status` is fine. "
                    "Write the change down as a recommendation for the team that owns it.")
    if depth > 3:
        return None
    for segment in SEGMENT_SPLIT.split(command):
        toks = command_position(tokens_of(segment))
        if not toks:
            continue
        for check in (check_rm, check_aws):
            reason = check(toks)
            if reason:
                return reason
        # Look inside `bash -c "..."` and `eval "..."`.
        prog = os.path.basename(toks[0])
        inner = None
        if prog in SHELLS and "-c" in toks[1:]:
            i = toks.index("-c")
            inner = toks[i + 1] if i + 1 < len(toks) else None
        elif prog == "eval":
            inner = " ".join(toks[1:])
        if inner:
            reason = find_problem(inner, depth + 1)
            if reason:
                return reason
    return None


def main():
    try:
        data = json.load(sys.stdin)
    except (ValueError, OSError):
        return 0  # not a hook message we understand: do not get in the way
    if data.get("tool_name") != "Bash":
        return 0
    command = (data.get("tool_input") or {}).get("command") or ""
    reason = find_problem(command)
    if reason:
        sys.stderr.write(
            "NovaPay guard stopped this command.\n"
            f"Why: {reason}\n"
            "What to do: tell the human what you wanted to do and why, and wait. "
            "Do not try another way around this rule (see POLICY.md).\n"
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
