# Proof Loop

**You told one agent to hold the release. Does the agent shipping it know?**

Proof Loop is a skill for Claude and Codex. Use it to coordinate scattered projects from one conversation or to see if your work can beat the strongest real alternative.

Give your agent this repo link and one prompt below. If it can't open the repo, share the folder with its references. It can read [SKILL.md](SKILL.md) directly without installing anything.

## Get my projects into one place

> Read SKILL.md. Use my authorized sessions from the last two weeks to build one private orchestrator for my projects. Pick up my corrections and show me one handoff that works.

Ask "What's still waiting on me?" The agent traces your requests across sessions, finds who owns each result and checks what actually came back. It leaves a private record a fresh session can use, including any projects it couldn't read or workers it couldn't reach.

[How it builds your orchestrator](references/orchestrator.md)

## Beat the best alternative

> Read SKILL.md. Put [my work] up against the strongest real competitor. Fix what loses, retest it and keep the best version you can prove.

For a video, that might mean two unlabeled openings played in both orders to independent reviewers. For code, it might mean running the same messy import through your app and an established tool, then checking every row before comparing speed.

If the subject disappears against a bright window, turning up the brightness may never help. Can you move the camera? The agent should try a different shot before it tells you the scene is impossible.

[How to run a fair comparison](references/comparisons.md)

## Try both

> Read SKILL.md. Build my orchestrator from the last 14 days of authorized sessions. Use it to challenge [one result] against the strongest alternative and bring back the evidence.

Use a private workspace where your agent is allowed to read your history. The skill grants no access or permission to publish anything.

## What a useful loss looks like

We once measured **15.7% faster** with [identical code on both sides](references/comparisons.md#the-day-identical-code-beat-itself). In [a transcription experiment](references/first-copy.md), parallel decoding really did cut first-request processing from **28.40 to 19.69 seconds**. The transcript still put an answer before the question. The five-second target stayed open.

For a smaller job, pick [one check](references/field-guide.md) or [trace a missing delivery](references/handoffs.md).
