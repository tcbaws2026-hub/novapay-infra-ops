#!/usr/bin/env bash
# Connects this repo's agents, skills and guard to your HQ session.
# Why: HQ starts Claude Code in your home folder, and Claude Code reads agents, skills and hooks from the folder it
# starts in (or from ~/.claude for every session). This script links the repo's files into Claude Code's user folder (CLAUDE_CONFIG_DIR, else ~/.claude), so every
# session of your NovaPay team sees them. Run it once after cloning:  bash ~/<this-repo>/setup.sh  then Restart.
set -euo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# HQ runs Claude Code with CLAUDE_CONFIG_DIR set (/data/.claude-users/<id>/.claude): ~/.claude is NOT read there
CL="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
mkdir -p "$CL/agents" "$CL/skills" "$HOME/.local/bin"

n=0
for f in "$REPO"/.claude/agents/*.md; do ln -sfn "$f" "$CL/agents/$(basename "$f")"; n=$((n+1)); done
echo "Linked $n agents into ~/.claude/agents"
n=0
for d in "$REPO"/.claude/skills/*/; do [ -f "$d/SKILL.md" ] || continue; ln -sfn "${d%/}" "$CL/skills/$(basename "$d")"; n=$((n+1)); done
echo "Linked $n skills into ~/.claude/skills"

python3 - "$CL/settings.json" "$REPO/.claude/hooks/guard.py" <<'PY'
import json, os, sys
path, guard = sys.argv[1], sys.argv[2]
cfg = {}
if os.path.exists(path):
    try:
        cfg = json.load(open(path))
    except ValueError:
        os.rename(path, path + ".bak")
cmd = f'python3 "{guard}"'
pre = cfg.setdefault("hooks", {}).setdefault("PreToolUse", [])
entry = next((e for e in pre if e.get("matcher") == "Bash"), None)
if entry is None:
    entry = {"matcher": "Bash", "hooks": []}
    pre.append(entry)
# One NovaPay guard at a time: the repo you set up last decides the rules (a read-only track's guard would
# otherwise block another track's work). Other hooks are kept.
entry["hooks"] = [h for h in entry["hooks"]
                  if not ("/novapay-" in h.get("command", "") and h.get("command", "").endswith('/.claude/hooks/guard.py"'))]
entry["hooks"].append({"type": "command", "command": cmd})
json.dump(cfg, open(path, "w"), indent=2)
print("Guard hook set in ~/.claude/settings.json (this repo's guard is now the active NovaPay guard)")
PY

if ! command -v gh >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/gh" ]; then
  V=2.62.0; ARCH=$(uname -m); case "$ARCH" in x86_64) A=amd64;; aarch64|arm64) A=arm64;; *) A=amd64;; esac
  T="$(mktemp -d)"
  curl -fsSL "https://github.com/cli/cli/releases/download/v$V/gh_${V}_linux_$A.tar.gz" -o "$T/gh.tgz"
  tar -xzf "$T/gh.tgz" -C "$T" && cp "$T/gh_${V}_linux_$A/bin/gh" "$HOME/.local/bin/gh"
  rm -rf "${T:?}"
  echo "Installed the GitHub CLI (gh $V) into ~/.local/bin"
fi
case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) grep -q 'local/bin' "$HOME/.bashrc" 2>/dev/null || echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.bashrc";; esac
echo "Done. Now click Restart on your HQ session so Claude Code loads the agents, skills and guard."
