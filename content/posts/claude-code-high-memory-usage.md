---
title: "Claude Code High Memory Usage: Stop Idle Sessions"
date: 2026-12-10
topic: claude-code
tags: [claude-code, memory, linux, mcp, systemd]
summary: "Idle Claude Code remote sessions keep their MCP servers in RAM until the host swaps to death. Stop them on a timer. --resume brings each one back."
---

If Claude Code shows high memory usage on a Linux host, look for sessions nobody is using. Each remote session keeps its process tree and its MCP servers in RAM until something stops it, and nothing ever does. Stop the idle ones with SIGTERM. When you open one again, `--resume` rebuilds it from its transcript.

I wrote [agent-discard](https://github.com/evoleinik/agent-discard) to do this on a 30-minute timer. It is one Python file with no dependencies, and it is read-only unless you pass `--discard`.

## What Claude Code high memory usage looked like

On 10 December 2026 my dev box stopped answering SSH and needed a power cycle. It has 62 GiB of RAM and 20 cores. Nothing useful was running on it.

| | |
|---|---|
| RAM | 59 of 62 GiB used |
| Swap | **167 of 167 GiB used, 0 bytes free** |
| `/proc/pressure/memory` | `full avg10=83.94` |
| Load average | 360, on 20 cores |
| Tasks in one login session | 16,998, holding 56.7 GiB |
| Clients connected | **1** |

I run Claude Code sessions on that box over SSH from the desktop app. Thirty-three of them were resident. Each one held its agent process plus about fifteen child processes, mostly the MCP servers it was configured with. That came to 0.8 to 1.9 GiB per session.

One client was connected. The oldest resident session had been idle for 48 days. All of them had been started at boot, when no client was connected at all. The remote server resumes every past session when the machine comes up.

## Check memory pressure first

```bash
free -h
cat /proc/pressure/memory
```

The `full` line is the share of time every task was stalled waiting for memory. On a healthy box `avg10` is `0.00`. At 83.94, the box spends most of its time waiting.

Nothing in Claude Code reads this file. With 167 GiB of swap behind 62 GiB of RAM, my box slowed down for 11 days before it died, and nothing warned me.

If swap is already full, stop and free memory before you investigate. I made this mistake. I opened six SSH sessions and dumped a process table of 17,000 tasks on a box with 0 bytes of swap left. Reading a machine's state uses memory too. The box went from slow to unreachable while I was measuring it.

## List the resident sessions

The remote server is one process. Each session it runs is a direct child of it.

```bash
SRV=$(pgrep -f '[r]emote/srv/.*/server --serve')
ps --ppid "$SRV" --no-headers -o pid,etime | wc -l
```

That prints the number of resident sessions. To see how idle each one is and what its whole process tree holds, run agent-discard without flags. It only reads.

```bash
git clone https://github.com/evoleinik/agent-discard
cd agent-discard
./agent-discard
```

```text
remote server pid 6089, 11 workers, 8.4 GiB resident
    pid  idle_h  rss_MB  title
* 11214  1166.2   787.0  Rewrite the invoice parser
*  9777    67.4   812.4  Draft the migration plan
   9625     0.2  1104.8  Add retry to the upload path
  11683     0.0  2436.6  Benchmark the new index   [MASTER of 4 WORKING]

* = eligible: idle > 1.0h, cpu delta <= 0.25s, transcript on disk, no working subsession
eligible: 2 sessions, 1.56 GiB reclaimable
dry run. re-run with --discard to reclaim.
```

The `idle_h` column comes from the newest timestamp inside the transcript. Do not use the file's modification time. Resuming a session appends a few lines with no timestamp, so the file looks fresh after every resume. With mtime, a session idle for 48 days read as 30 minutes old.

## Stop one idle session by hand

Each session process carries its own session ID in its arguments. Check that its transcript exists before you stop it, because the transcript is what brings it back.

```bash
PID=11214
tr '\0' '\n' < /proc/$PID/cmdline | grep -E -- '^--(resume|session-id)='
ls ~/.claude/projects/*/<session-id>.jsonl
```

Then stop it and check that its MCP servers went with it.

```bash
KIDS=$(pgrep -P "$PID" | paste -sd,)
kill -TERM "$PID"
sleep 10
ps -p "$KIDS" -o pid=,args= || echo "no orphans"
```

The session process stops its own MCP children on SIGTERM. Mine left zero orphans across 22 sessions.

The session stays listed in the desktop app. Open it and send a message. It comes back with its full history.

## Automate it with a timer

The installer copies the tool and a systemd user timer. It does not start the timer, because the tool sends SIGTERM to your sessions and that should be your call.

```bash
./install.sh
loginctl enable-linger "$USER"
systemctl --user enable --now agent-discard.timer
```

Without `enable-linger`, the timer dies when you log out. Every 30 minutes it stops a session only when all four of these hold:

- Its transcript is on disk. No transcript means no proof it can be rebuilt.
- Its newest transcript timestamp is older than `--idle-hours`, 1 by default.
- Its whole process tree used under 0.25 s of CPU in a 3-second sample.
- It is not driving a subsession that is still working.

The CPU check reads the whole tree, not just the session process. The session process sits idle while an MCP server runs a long tool call. Reading only that one process would stop a session in the middle of real work.

Right before it sends a signal, the tool runs the whole check again. Reading thirty transcripts takes seconds, and you can send a message inside that window.

## Verify it worked

These are the numbers from the first run on my box, when 22 sessions were stopped:

| | before | after |
|---|---|---|
| Memory used | 36 GiB | 23 GiB |
| Available | 26 GiB | 38 GiB |
| Resident sessions | 33 | 11 |

That is 13 GiB back. Memory pressure read `full avg10=83.94` when the box died, and it reads `0.00` now. Summing RSS predicted 21 GiB, but RSS counts shared pages once per process. The real number is the 12 GiB rise in available memory.

The session idle for 48 days came back at 339 MB. It had held 787 MB while it sat idle, so a resident session grows just by staying up.

To check the timer itself:

```bash
./verify-agent-discard.sh
```

It exits `0` when the timer is on, the last run succeeded, and nothing it could stop has been resident for more than 4 hours. It exits `1` with a fix command when something is broken.

## Claude Code memory leak, or something else?

I called it a leak before I checked. It was not one. Every process had a live, correct parent. Nothing had escaped and nothing had failed to be cleaned up. A cleanup tool would have found nothing.

The sessions were resident because something started them on purpose, and nothing ever decided to stop them. That is an eviction problem. Every other kind of software solved it long ago.

A database does not keep every page it ever read in memory. It has a buffer pool that throws pages out. A web server caps its workers and recycles them. Chrome has discarded background tabs under memory pressure for about ten years, and reloads them when you come back.

Claude Code remote sessions have one tier, hot. In a browser a background tab costs a few MB. Here a session nobody had touched in six weeks cost 800 MB.

## Why keeping every session hot is the wrong trade

Waking a session is slow, and that is the real argument for keeping it resident. I measured it. Each session spent 7 to 25 seconds starting its MCP servers. Call it ten seconds to bring one back.

So a hot session costs 800 MB for as long as it stays up. A stopped one costs ten seconds, once, on the next message. After an hour of no use, the ten seconds is the better deal. After six weeks it is not close.

At boot the argument does not apply at all. No client is connected, so nobody is waiting. Resuming every session at boot buys nothing.

## Sessions are documents run as processes

A session is a transcript and a position in it. That is a document. A document nobody has opened in six weeks should be bytes on disk and use no RAM. Your text editor does not keep every file you ever opened in memory.

This is also why the kernel cannot fix it. My box used every byte of its 167 GiB of swap. Swap does not know which pages belong to which session, so it takes pages from all 33 at once. Every session gets slower and none is freed. That is what the load average of 360 was.

The program running the sessions knows one thing the kernel does not. The whole process tree can be rebuilt from a file on disk. So it can drop one whole session with nothing lost.

The hard part already works. Bringing a session back from its transcript is what `--resume` does, and my box did it 33 times when it booted. The one missing piece is the decision to stop a session. agent-discard is 441 lines of Python that make that decision from outside. It belongs inside Claude Code.

Someone filed this upstream a week before my box died. They measured it on a 16 GB Mac and reached the same conclusions: [anthropics/claude-code#113670](https://github.com/anthropics/claude-code/issues/113670). My numbers are in a comment there. As of 10 December nobody from Anthropic has replied.

## What Claude Code could do instead

In rough order of how much each would help:

1. **Do not resume sessions at boot** when no client is connected. This is the cheapest fix on the list.
2. **Stop idle sessions** but keep them listed, and wake them on the next message.
3. **Start MCP servers on first use**, not at session start. Every session on my box ran all its MCP servers, whether or not it had called a single tool. The upstream reporter found servers starting even when permission rules denied all their tools. I did not check that part myself.
4. **Share one copy of a stateless MCP server** across sessions. I ran 33 private copies of the same search index. One shared copy would save more than stopping sessions ever can.
5. **Show memory per session** in the app, and warn when memory pressure is high.

## Trade-offs

Stopping a session is not free.

**A wake can cost money.** The next message re-sends the session's context to the model. With a large context that is a real bill. The provider's prompt cache expires anyway, so for a session idle three weeks the cache is already gone.

**Not all state is in the transcript.** A browser logged into a site, a build halfway done, a lock held on a file. None of that comes back from the transcript. If a session does real work that writes nothing to its transcript and uses no CPU during the sample, raise `--idle-hours` or leave the timer off.

**Sharing MCP servers shares crashes.** One server for 33 sessions means one bug stops 33 sessions. It is still worth doing, with care.

**agent-discard treats the symptom.** It only runs on Linux, because it reads `/proc`. I checked by hand, once, that a stopped session resumes. The verifier checks that the timer runs, not that every session comes back.

Stopping 22 sessions returned 13 GiB, about 600 MB each. A stopped session costs only its transcript on disk. If you run Claude Code on your own hardware, count your resident sessions.
