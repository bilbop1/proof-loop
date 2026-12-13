# One chat for everything

This is the prompt that made the whole thing click for me:

> Look back through the last two weeks of every prompt I've typed, in every session, every project, every machine you can reach. What did I ask for that I never got? What did you promise that never showed up? What did I correct that the worker never heard? Check the actual work before you put anything on a list. Then pick it all up from here.

Your agent reads one chat by default. Your actual life is spread across forty. Somewhere in there is the correction you made on Tuesday that the render worker never got, and the question you asked twice and nobody answered.

## The shape of a good answer

Something like this, one bullet per project:

> - **Gaming channel, episode 2.** Render finished on the laptop overnight. Nobody's reviewed it yet. Blind test against the top video in the niche is next. Nothing needed from you.
> - **Outreach emails.** 28 sent Tuesday, 3 replies. One asks a pricing question only you can answer. Draft reply is ready for you to read.
> - **Home network.** You asked twice whether to keep 2.4 and 5 GHz split for the cheap smart bulbs and never got an answer. Yes, keep them split. Changed it, and here's how to undo it.
> - **Couldn't read.** 4 sessions on the laptop were offline.

No "cooking", no "incoming", no "on it". Each line says what's verified, what's next and whether you're needed.

## How much did it actually read?

It should tell you without being asked. "Read 61 of 64 sessions across 2 machines, 3 wouldn't open." If it sampled, it says how it picked. If it's a plain web chat that can't see other sessions, it says that and works from what you paste.

## What goes on the list

- **Your asks, traced to your own words.** Three agents quoting the same message is one ask.
- **Stuff you're owed.** Check the files, the queue and the actual output. If it got done yesterday and nobody told you, tell you now.
- **Corrections.** Link the message that changed the plan, what it replaced and who's still running the old version.
- **Questions you never answered.** If it's technical, the agent answers it itself and says what it picked. Taste, money, accounts and going public come back to you.

## Talk it out loud

If your phone or computer has voice-to-text, try it here. Hit the mic and ramble for two or three minutes: what you want, what's bugging you, what you don't want touched, the thing you're only half sure about. A rant like that gives an orchestrator far more to work with than a form or a one-line message. You get the real priorities, the edge cases you'd never think to type, and the vetoes ("not that, last time it broke the render") that a terse prompt leaves out. Messy is fine. It's the point.

What the agent owes you back:

- **Read past the slips.** Dictation turns words into other words. If "read me" obviously means "readme", just use the right one. Don't point it out, don't ask, don't stop the flow over a typo.
- **Split the ramble into asks.** One breath often holds several separate requests. Write them as a numbered list and keep the list.
- **Check for drops.** Every few hours, or whenever you ask "did we get all of it?", an independent read-only agent compares your original words with the real state and marks each ask done, partial, missed or never acknowledged. See [silent drift](zoom-out.md#catch-silent-drift).

## Who does the work

The orchestrator doesn't grind through everything itself. It hands each stream to a session rooted in the project that owns it. Each worker gets the outcome, the acceptance rule, the limits and what proof to bring back. Then the orchestrator reads the result itself before telling you anything.

Where that session lives matters. A subagent spun up inside the orchestrator's own folder loads the wrong AGENTS.md/CLAUDE.md, loses the repo's warm context and hides the work from the project it belongs to. Inspect your own tools on setup and pick the strongest routing primitive the user's harness supports instead of making them choose plumbing:

- **Cross-project child delegation with auto-alerts (strongest):** If your harness can spawn a child worker inside another project's workspace, reuse it across turns and wake you automatically on completion or crash, keep one persistent repo-targeted child per ongoing repo and rotate or fork it around 100K. That beats an unmonitored peer thread that can crash silently without waking you.
- **Peer sessions without crash alerts:** If your harness only launches independent threads per project, keep one persistent session in each repo, require an explicit callback when a turn finishes or blocks, and check for silent stalls.
- **Clean-slate one-offs** (read-only audits, blind judges, quick sweeps) still target that repo's project or workspace, never the orchestrator's folder by default.
- **Single-window coding apps or CLIs** can't dispatch across separate project threads. There, read the target repo's AGENTS.md/CLAUDE.md before editing anything, or open one dedicated session per repo. Don't edit several repos blindly from one parent folder.

The top priority gets the agents and machines first. If something's blocking it, like a missing key or a hold nobody's touched, that's a bug. Somebody gets assigned to fix it right then, and you hear about the fix, not the hold.

If a reply goes missing, [trace where it landed](handoffs.md) before sending it again.

## The note that survives a reset

After real progress, the orchestrator leaves a short private note per project. A fresh chat should be able to pick up cold from it.

| | Episode 2 |
| --- | --- |
| Charter | Beat the top video in the niche, blind, both orders. "11 out of 10 versus our competitors' 9 out of 10." |
| Owner | The episode lead session. One writer on the repo. |
| Latest correction | Swap to the new narrator voice. Old renders are out. |
| Checked | Render plays with audio in sync. Thumbnail lost 1 of 4 pairs to the rival. |
| Next | Fix the thumbnail problem the judges named and retest against the same rival. |
| Needs you | Nothing yet. Upload waits for your "post". |

Keep notes private. Chat logs, keys and personal stuff never go in a public repo.

## Put this in your AGENTS.md

```text
You're the coordinator. Route, decide, verify. Hand independent work to
sessions rooted in each project, in parallel, one writer per repo. Never
run another project's work from this folder. Read a repo's own AGENTS.md
before editing it.
Work on my own machines is authorized: build the real thing, fix blockers
in the same turn, never pass a mock off as done.
Ask me before spending, posting, contacting anyone, changing accounts or
exposing anything to the internet.
A hold blocking my top priority is a bug. Assign a fixer.
Read full outputs before saying anything is missing. Search my history
before asking me anything.
```
