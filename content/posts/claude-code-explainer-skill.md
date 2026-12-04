---
title: "Claude Code Explainer Skill: Get Any Decision Explained"
date: 2026-12-04
topic: claude-code
draft: false
tags: [claude-code, skills, plugins, learning, socratic-method]
summary: "Claude Code can explain a decision back to you in short layers. Install the explainer skill, point it at a doc, then say the idea back at the end."
---

Install the `explain` skill in Claude Code with two slash commands, then ask Claude to explain any document to you. Claude reads your files first, gives a one-sentence thesis, and walks you through the idea in short layers.

The skill is one plain text file at `skills/explain/SKILL.md`, and it is about 65 lines long. It is public at [github.com/evoleinik/explain-skill](https://github.com/evoleinik/explain-skill) under the MIT license. It explains a fixed idea to you in conversation, such as a decision, a plan, or an existing system. The output is a conversation, and the skill never redesigns the idea.

In August 2026 I had just reached a decision in a long Claude Code session. I wanted that decision explained to me without filling the current session with the explanation. Claude drafted the first seven steps, then a second session built the skill. I have loaded it 168 times in 109 sessions since September 2026, so it is the skill I use most.

## Install the explainer skill

Run these two commands inside Claude Code to add the repository and install the skill:

```text
/plugin marketplace add evoleinik/explain-skill
/plugin install explain@evoleinik-explain
```

You can also install it by hand in a shell if you prefer managing files directly:

```bash
git clone https://github.com/evoleinik/explain-skill
cp -r explain-skill/skills/explain ~/.claude/skills/
```

I tested the plugin install on a clean Claude Code config. If you used the plugin, you can check it from a shell:

```bash
claude plugin list
```

## Ask Claude to explain a decision

Claude always sees each skill's name and its one-line description. When your request matches that description, Claude loads the whole file into the conversation and follows it. This relies on Claude's judgment rather than strict keyword matching.

The `explain` description matches requests like "explain X to me" or "walk me through the decision". It also triggers when you say "help me consolidate this". If you want to force it, you can say "use the explain skill on X".

Here are three example prompts you can run inside Claude Code:

```text
explain the decision in docs/adr/0007-queue.md to me
walk me through why we picked this pricing
help me consolidate what we decided today
```

## Read what the skill tells Claude to do

Before explaining anything, Claude must read every source document you mention. Because the idea in the documents is fixed, Claude logs any disagreements as open questions at the end. Once the reading is done, the skill tells Claude to follow eight steps:

1. **State the thesis first.** Claude gives you the whole idea in one sentence before sharing any detail.
2. **Ask where to start.** Claude offers 3 or 4 entry angles, such as the why, the mechanism, the money, or the risks. It uses Claude Code's `AskUserQuestion` tool, so you get a clickable choice.
3. **Use layers, not a lecture.** Claude gives you one layer at a time in 10 lines or less. It ends every layer by asking "clear, or dig here?"
4. **Use real numbers only.** Every layer carries one real example with real numbers pulled directly from the sources. Claude never uses an invented illustrative number, and a missing number is reported as "not in the sources".
5. **Steelman after each layer.** Claude states the strongest objection to what was just said, then answers it honestly. Both "unknown" and "unproven" count as valid answers here.
6. **Write in plain English.** Claude uses short sentences of about 15 words, with one idea per sentence and no jargon.
7. **Ask for a playback.** At the end of the explanation, you say the idea back in one sentence. Open confusions get written down, so they are never smoothed over.
8. **Handle a wrong playback with a narrower question.** If your playback is wrong, Claude asks one question that shows the contradiction in what you said. It explains directly only after 2 or 3 misses, then tests the same idea again from a new angle. Saying "just tell me" skips this step entirely.

## Verify the skill worked

You can tell the skill loaded by looking at Claude's first reply. The reply should be a one-sentence thesis, followed by a clickable choice of 3 or 4 places to start. Once you pick an angle, you will get a layer of 10 lines or less ending in a question.

If Claude starts with a long lecture instead, the skill did not load. Stop the response and say "use the explain skill", then Claude will load the file and start over.

## Edit a skill, then start a new session

When Claude loads a skill, the file's text is copied into the conversation as one message. Claude has no other memory of the skill outside that message. This means editing the skill file on disk does not change the copy already sitting in your active conversation.

I ran two tests on 4 December 2026 to see how Claude Code handles skill edits during a session. I ran one test of each case, so treat this as strong evidence rather than absolute proof.

In the first test, I edited a skill file that Claude had also opened with its `Read` tool. Claude Code noticed the change on disk and sent a notice with the changed lines right away. In the second test, I edited a skill that had only been loaded as a skill. No notice came, even after I ran two more commands in that session. When I added a brand new skill folder during a session, it showed up in the skill list right away, with no restart.

The practical rule is simple. After you change a skill file on disk, start a new Claude Code session. You can ask Claude to reread the file in your current session, which adds a new copy. However, the old copy stays in the conversation history, so a deleted step can linger.

## Compare the explainer skill with Jane Street's socratic tutor

Jane Street published a repository of agent skills at [github.com/janestreet/agent_skills](https://github.com/janestreet/agent_skills). Its one skill so far is `socratic-tutor`, which is also released under the MIT license.

The `socratic-tutor` skill teaches a whole subject to mastery, and it can save its state to span many sessions. It starts with a diagnostic of 3 to 5 questions, then builds a skill map with levels 0 to 5. It asks one question at a time, runs spaced review, and finishes with a final exam. The default target is reaching level 4 of 5 on every part of the map. It triggers when you say "teach me", "tutor me", "quiz me", or "drill me".

I installed `socratic-tutor` unchanged and tried it on the topic "how Claude Code skills work". The initial diagnostic was good. Then it drilled into a small detail I did not need, so I stopped it. Full mastery is the wrong goal when you only need a working picture of a system.

Still, `socratic-tutor` has one rule worth taking, for handling wrong answers. When you answer wrong, it does not give you the answer. Instead, it asks a narrower question that exposes the contradiction in your thinking. It explains the point directly only after 2 or 3 failed attempts, then re-tests from another angle. I copied that rule into `explain` as step 8. I still keep `socratic-tutor` installed for when I actually want to be quizzed on a subject.

Use `explain` when you want to understand one fixed idea in a single conversation. You choose the layers, then you do a quick playback at the end. Use `socratic-tutor` when you want to master a broad subject over many sessions using diagnostics, levels, and exams.

## Weigh the trade-offs before using it

The `explain` skill is built for a narrow job, so it has clear limits:

- **It needs sources.** If you give it nothing to read, it has no real numbers to use in step 4.
- **Step 2 relies on a specific tool.** It uses Claude Code's `AskUserQuestion` tool to render the menu, so other coding agents have to ask in plain text.
- **The plain-English rules are opinionated.** If you dislike sentences of about 15 words, edit step 6 in `SKILL.md`.
- **It only explains.** The skill will help you understand a document, but it will not tell you whether the underlying idea is right.
- **Step 8 can feel like a quiz.** When you get the playback wrong, the follow-up questions take time. Saying "just tell me" ends them.
