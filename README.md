# Proof Loop

**Give it the task your agent keeps almost finishing.**

The bug disappeared in the test. You can still trigger it from the app. The overnight job says it ran. Nobody can find the result. The rewrite got faster by skipping the part you cared about.

Proof Loop is a small skill for Claude and Codex. It asks the agent to find the gap, do the work and bring back evidence you can inspect.

## Try it

In a session that has the skill, add this to your task.

> Use Proof Loop on this task. Show me what changed, what could break it, and the evidence.

Already have the folder open in a coding agent? Ask it to read [SKILL.md](SKILL.md) and apply it to the task in front of you. No other agent or service is required.

If you share the repository link with an agent that has read access, give it one real task. A useful first instruction is **"Read SKILL.md. Find the last thing we called fixed that still fails for me. Prove it, fix it, and show me."** No standing access or permission to publish comes with this skill.

For a narrower assignment, use the [field guide](references/field-guide.md). For an agent that cannot open private repositories, supply the folder with its references intact.

## What that looks like

Suppose you want the last five minutes of a conversation transcribed faster. A repeat request can look spectacular if it reuses four minutes of earlier work. You still sit there waiting the first time.

In a local experiment, decoding the two audio tracks in parallel cut first-request processing from **28.40 to 19.69 seconds** on average. The transcripts matched byte for byte, right down to the mistake where an answer appeared before the question.

A separate fix put the answer back in order. Then it moved a correctly timed word eight seconds late in a different conversation. We kept the speed experiment and dropped the automatic correction.

[See the measurements, the failed control and what remained untested.](references/first-copy.md)

## Where to start

| If this keeps happening | Try this |
| --- | --- |
| A prettier demo beats a better result | [Give the old version a fair chance](references/comparisons.md) |
| You have to remind three agents what changed | [Hand off the decision and check the return path](references/handoffs.md) |
| Every correction becomes another permanent rule | [Test whether the rule earns its place](references/comparisons.md#when-a-correction-deserves-to-stick) |

For a straightforward question, ask it. If one observation settles the matter, stop there.
