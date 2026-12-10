---
title: "Claude Code High Memory Usage: Auto-Kill Idle Sessions"
date: 2026-12-10
topic: claude-code
tags: [claude-code, memory, linux, systemd]
summary: "Claude Code never stops idle sessions, so they fill your RAM. Killing them is safe because they restart on open. This script kills them for you."
---

Claude Code keeps every session running, even ones you have not touched in weeks. On my dev box, 33 old sessions filled 62 GiB of RAM and crashed it. The oldest had been idle for 48 days.

Killing an old session is safe. When you open it again, Claude Code restarts it from its saved history, and nothing is lost.

Claude Code will not kill them for you. There is no setting for it. Someone asked Anthropic for this a week ago in [issue #113670](https://github.com/anthropics/claude-code/issues/113670), and Anthropic has not replied.

So I wrote [agent-discard](https://github.com/evoleinik/agent-discard), a small script that kills idle sessions every 30 minutes. Its first run freed 13 GiB.

## Install it

```bash
git clone https://github.com/evoleinik/agent-discard
cd agent-discard
./install.sh
```

See what it would kill. This changes nothing:

```bash
agent-discard
```

Then turn on the timer:

```bash
loginctl enable-linger "$USER"
systemctl --user enable --now agent-discard.timer
```

## What it kills

It kills a session only when all of these are true:

- Its saved history is on disk, so it can come back.
- Nobody has used it for over an hour.
- It used no CPU in the last few seconds.
- It is not running a subtask.

It works on Linux, for Claude Code sessions that the desktop app runs on a remote machine over SSH.
