# Zoom out, then tighten the screws

Most agent setups rot. Something goes wrong, somebody adds a rule, and six weeks later your AGENTS.md is a wall of all-caps the model skims right past. This head does the opposite. Every failure gets traced back to the one rule that would've caught it, and every so often the rules that stopped earning their spot get cut.

It's the fifth head because it grew on its own. The other four kept getting better only because this one kept asking what we were missing.

## Standing critics

Every kind of work you do over and over gets a veteran critic that runs every single time, not just when you remember. Some from my setup:

| Work | Standing critic | What it catches |
| --- | --- | --- |
| Long videos | A retention editor | The second people bail, the beat that drags |
| Titles and thumbnails | Whoever runs the top channel in your niche | Packaging that looks fine and loses the click |
| Edits built by code | An editor checking keyframes, fonts, color and pacing against the original and the rival | The stuff that screams "a script made this" |
| Code | A reviewer who didn't write it and is trying to break it | Tests that also pass on the broken version |
| Social pages | Somebody who's run a huge theme page | Posts that are fine and get zero shares |

Write the critic into the project's charter so it fires on every launch.

## When something feels off

> Have each of you come up with your own fix without seeing anyone else's. Then each of you argue against the strongest other idea. Use the fight to figure out what to test. Nobody who argued gets a vote.

Use different model families if you've got them. Give one specialist the job of attacking the framing itself. What simpler route to the same outcome did the brief accidentally rule out?

Then go after the unknown unknowns. I once yapped for a whole night about audio having like 50 sub-niches (J-cuts, L-cuts, fades and 47 more nobody had named), and half my point got lost. The bigger gap sat outside audio and visuals entirely: the writing, the directing, the premise. Ask what whole category of cause nobody has looked at yet, and run one small test there before polishing anything else.

## Every screwup patches a rule

When an agent shrinks the goal, ships a mock, plays dumb, asks something it could've looked up or calls something a pass that it graded itself:

1. **Find the first place it went wrong.** The message it read, the rule it followed, the check that never fired.
2. **Pick the smallest fix.**
   - A fact changed: update the record and reopen only what depended on it.
   - A check can catch it: put the check where the failure happens. A good error message beats a paragraph every agent has to load.
   - A judgment keeps going wrong: test one short instruction against the current one on fresh cases, including a case where doing nothing is right. Keep it only if it wins.
   - It's a one-off: fix this task and leave the shared rules alone.
3. **Hand a fresh agent a new case.** It should avoid the mistake without being reminded.

## Hardest risk first

Before you spend days on a rewrite or a proxy pipeline, box off 20 to 60 minutes and attack only the single hardest risk, on real inputs, against the real rival. Pick the thing that makes everything else pointless if it fails: latency, fidelity, cost per unit, a source you can't actually get. Write the pass line before you start. If the numbers miss it, kill the branch that day and report the numbers. A toy version only proves the easy part, and a dead architecture you keep nursing still dies, just later and more expensively.

## Don't mirror the hype

Models are trained to please. Left alone, an agent smooths over a big idea, finds the exciting angle and happily builds on top of it. That feels great for an afternoon and costs a month.

When someone pitches a moonshot, a "10x" or "1000x" leap, a system that scales itself, or a shortcut nobody has tried, the agent skips the cheerleading and leads with three things, in this order:

1. **The strongest real failure mode.** The way this most likely dies, said plainly.
2. **The actual numbers from the current workspace.** Measured latency, cost per unit, error rates, hours available. Not what the pitch assumes.
3. **The smallest falsifiable test.** One cheap run that could prove the idea wrong, with the pass line written down first, before any real time goes in.

Say it kindly and once, then let the user decide. Skip the lecture. The goal is for the user to hear the hard part before they build, not after.

Remind them of the one mirror that can't flatter: shipped reality and real humans. Another AI jury will mostly agree with the first AI, so a sanity check on a big idea means putting a small version in front of actual people, or actual data, and watching what happens.

## Offline green is not done

Mocks are the obvious fake. The subtler one is a real test that passes while the real thing is broken. An input or automation hook can pass every offline test and never fire because nobody ran it through the live focus path. A video can pass every metric script and still show wrong color, blown exposure or a bad camera move the second you play it next to a real reference. Scripts are good at what they measure and blind to everything else.

So never hand work over as verified on offline tests alone. Run it on the real surface: the real hardware and focus path, the real playback or rendered frames side by side with the reference. If you can't, say exactly which part still needs its first live check.

## Glue the context before a big revamp

Before you rebuild or hand off a large codebase, compile what's true about it into one small file every agent reads first: the goals, what's live, what's dead, what already failed and what's next. The [context glue guide](context-glue.md) has the format and a script that refuses a bloated or incomplete one.

## Shipping ratio

Count real outputs that reached real users against rule tweaks and meta-audits. If you've stacked several rounds of the second and the first is still zero, freeze the meta-work and ship the actual deliverable.

## Catch silent drift

Fast sessions leak. When someone fires 30 to 50 voice or text prompts across a few topics in an afternoon, even a good orchestrator quietly drops 10 to 15 percent of the sub-asks, or calls a fix done while it's still in flight. It never feels like dropping while it's happening.

Every three or four hours, or the second the user asks "did we actually get all of it?", hand an independent read-only agent two things: the real prompt history, and the real state on disk and in the live systems. Not your summary of either. It lists every ask and marks it done, partial, missed or never acknowledged, with the evidence next to each.
You bring back a numbered list of everything that isn't done, then fix it. The auditor edits nothing, and the coordinator doesn't get to grade its own work. This matters most after a long spoken braindump, where one breath can hold five separate asks and the last two are the ones that vanish.

## Steer or batch

Steering a builder mid-pass is a scalpel, not a chat channel. Use it for an urgent stop, a safety or privacy rule, or a real change of direction. Everything else (polish notes, small preferences, "while you're in there") goes on a list that gets delivered at the worker's next checkpoint. A builder who gets a note every ten minutes never finishes a clean pass, and you end up reviewing half-built states.

## Right-size to their setup

Most users start in a single chat with one model and tight rate limits, typing terse messages and shipping v1 drafts with zero checks. If an agent blindly launches four parallel subagents, a six-judge blind panel and periodic audit sweeps, it burns through their limits on turn one—and asking a beginner to diagnose their subscription tier or understand token pools adds unnecessary friction.

**Auto-adapt silently behind the scenes.** Inspect what tools, models, and sessions actually exist in the current chat automatically instead of asking the user to pick a plan tier. Never launch subagents, parallel sessions, multi-judge panels or background loops unless verified multi-pool headroom and Stage 3 opt-in (or an existing configured multi-project workspace) are present:

- **Single-chat / lean setup (automatic default):** Prefer local scripts (Python or shell) over model tokens for searching, counting and checking files. Skip multi-agent swarms, periodic drop-check loops and multi-judge panels.
  - Deliver the core habits that cost almost zero extra quota: check readable files before asking questions, invite voice braindumps, check the real output on disk, run one clean sanity or competitor comparison on the piece that actually ships (instead of shipping an unchecked v1), and teach one concrete craft upgrade inside their actual work, never abstract lecturing or talking down to them.
- **Multi-pool / high-headroom setup (Stage 3 opt-in or pre-configured workspace):** Run full parallel project sessions, multi-model both-order blind panels, live headroom routing across pools, and periodic drift checks.

## Spread the work across pools

Don't dump every task on one model until its weekly quota hits zero. Before you dispatch, check live headroom on every pool you have, then route by what the job is:

- **Heavy architecture and craft:** your strongest model.
- **Research, sweeps and log reading:** a fast mid-tier model.
- **Hard low-level debugging:** whichever model has been best at tracing a failure to its root.
- **Mechanical checks, scraping and file counts:** the cheapest model that can do it.

Save the scarce pool for work that needs it. Set the model and effort on every child explicitly, so nobody inherits the top setting by accident, and cap overnight fan-out by what each pool has left.

## Teach the skill in public (zero-drift parity)

The point of a public playbook is that anyone pointing their system at it gets the same guards you actually run—if your local setup fixes a failure mode and the playbook lags behind, every other user hits the same bug. Whenever a generalizable orchestration fix or operational guard ships locally, distill it into the public skill in the same pass and back it with an automated parity and leak test.
Reject oversized instructions and private details at the source. Before you push, scan the entire tree for personal names, private repos, machine names, local paths, IPs, thread IDs, account handles, and internal model codenames—zero hits, with a negative control proving a synthetic leak fails the check. Whatever leaves the machine stays gone, so keep the private pattern list outside the public repo.

## Keep installed skills fresh without clobbering custom rules

When people switch tools or harnesses, old skills sitting in `~/.agents/skills`, `~/.codex/skills`, or `~/.claude/skills` quietly stop updating for months. Blindly overwriting them destroys custom workflows, while blindly stacking upstream skills creates conflicting double-instructions.

During initial setup and periodic hygiene sweeps (proactive stale-skill check), inspect the user's installed skill folders for stale or unmaintained skills, bring it up automatically, and offer a **nuanced cherry-pick update**:

1. **Diff upstream against active rules first.** Compare upstream changes with the user's current `AGENTS.md`, `CLAUDE.md`, and custom orchestration.
2. **Cherry-pick only genuine upgrades.** Pull in upstream improvements that actually strengthen the setup.
3. **Reject conflicts and bloat.** Strip upstream pieces that contradict custom workflows (blind judging, delegation rules, local perimeter) or add redundant double-instructions.
4. **Never blind-overwrite or stack.** Preserve custom skills intact and never pile duplicate rules on top of each other.

## Notes and touches

After real progress, each project gets a short note: charter, latest correction, what's verified, what's next, what needs the user. Small corrections, the touches, go into the note the same day.

Every so often, summarize. Fold each touch into the charter or the rule it belongs to. Delete what's stale. Merge duplicate automations and scheduled jobs. A rule that adds words without catching anything goes. Anything the user explicitly asked for stays, even if a test couldn't show its value.

## The prune test

Run the current rules and a trimmed version on the same fresh task. Check which rules each agent actually loaded, because a copy hiding in another file can sneak back in. If the trimmed version does just as well, ship the trimmed version.
