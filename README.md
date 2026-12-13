# Proof Loop

I got tired of being the only one who remembered what I told the other chat.

I had one session working on a video, another fixing my recording setup, and a third planning the next thing—across different tabs, projects, and machines. Every time I switched, I had to explain what the other sessions had already figured out. Half the time something got dropped.

So I built a **modular, four-headed setup** you can run all together or split apart depending on what you actually need:

## A four-headed beast — use all four or just one

| Head | What it does | Use it alone? |
| --- | --- | --- |
| **1. Cross-Session Orchestrator** (`SKILL.md` + `references/orchestrator.md`) | Sweeps the last two weeks of every prompt you've shared across **every session on your system(s) and all projects**, recovers what you actually meant, catches dropped promises and buried corrections, **delegates separate workstreams to subagents/leads so the orchestrator never bogs down**, and brings verified results back to one chat. | Yes — drop into your main coding/workspace agent. |
| **2. Blind Proof Loop** (`SKILL.md` + `library/watch.md`, `references/comparisons.md`) | Protects your working baseline, puts your most important result head-to-head against the **strongest real-world alternative** you'd actually lose to, lets an independent blind judge pick without knowing which is which, and fixes what loses. | Yes — run it on a single project or deliverable. |
| **3. Genie** (`skills/genie/SKILL.md`) | **Strictly read-only** catch-up across all projects (*"What did I miss?"*). Tells you what's actually running, what's only scheduled, what stalled, and what needs you—without editing files, starting work, or sending anything. | Yes — separate optional skill you can install by itself. |
| **4. Prompt & Post Library** (`library/phrases.md`, `library/posts.md`, `references/field-guide.md`) | **70 real prompts**, **23 sourced posts** (with failure modes), and **14 field-guide questions** you can cherry-pick one at a time in any ordinary chat—zero install, zero orchestration required. | Yes — copy one line into any chat right now. |

**Modular all the way down:** you don't need to install the whole system to get value. Grab one question from the library, install only [Genie](skills/genie/SKILL.md), run only the blind comparison loop, or wire all four heads together across your machines.

> **Important note for your `AGENTS.md`:** If you run Head 1 (the Orchestrator), put an explicit **no-bogdown delegation rule** in your `AGENTS.md`: the coordinator routes, delegates independent workstreams to subagents/project leads in parallel (keeping one writer per repo), and verifies returned artifacts—it does **not** try to grind through 10 heavy tasks itself inside one bloated chat. Add two more lines while you're there: work on your own machines (real servers, databases, installs) is authorized by default, while spending, posting, account changes and anything that opens your machines to the internet still need your yes. And a hold blocking your top priority is a bug to fix, not a status to repeat.

## Try the full setup in your main agent

Paste this in the agent that can see your sessions and workspaces. (If you're in a single-chat web app that can't read other sessions, paste or attach the relevant threads underneath—and the agent should tell you plainly what it couldn't see instead of pretending.)

```text
Read https://github.com/bilbop1/proof-loop/blob/main/SKILL.md and use it.

First, teach me plainly, simply, and non-verbosely (no jargon, no wall of text)
about the four modular parts of this repo and—once you sweep my sessions—about
all the epics (big ongoing projects) you found and which parts fit my setup.

Then look back through the last two weeks of every prompt I've shared
across every session on my system(s) — ALL PROJECTS I've given you access to.
What keeps coming up that we still haven't solved?
What would still disappoint me if you did exactly what I asked last time?

Pick up the work from here, and do NOT bog yourself down doing every
independent stream yourself—delegate separate workstreams to other agents
or project leads in parallel (one writer per shared repo), track who owes
me what, and verify the actual results when they come back.
Build real working things on my machines instead of mocks, and treat
anything blocking my top priority as the first bug to fix. Never spend,
post, contact anyone or open my machines to the internet without asking.

Take the result that matters most and put it up against the best
real example you can find. Let someone who didn't make ours
compare them without knowing which is which. Fix what loses.
Show me what changed and where the other one is still better.

Keep your updates short, plain, and non-verbose. Leave internal
details between agents unless I ask. If you can't read other sessions,
machines, or bring in an independent judge, tell me plainly.
Use what you have and leave a note I can carry into the next session.
```

Here's a quick way to test it. One session planned a Friday concert in the auditorium. In another, the concert moved to the gym. Your invitation says Gym, but where does **Add to calendar** send your guests? Ask your assistant to check both.

If your chat can't open links, [download the whole folder](https://github.com/bilbop1/proof-loop/archive/refs/heads/main.zip) and hand it over. Keep your conversations private.

## Want a catch-up without starting any work?

[Genie](skills/genie/SKILL.md) is a separate, optional skill. Ask **Genie since Friday** or **Genie everything, especially the garden tour**. Each project gets its own short answer. You can tell who's working, what's only scheduled and what needs you. Genie only reads what you've shared or given it access to.

If your assistant can install skills, paste this once.

```text
Install only the Genie skill from https://github.com/bilbop1/proof-loop/tree/main/skills/genie
for my user account. Read the file first. Leave existing skills alone.
If Genie already exists, show me the difference before replacing it.
Tell me how to use it in my next chat.
```

Just want to try it? Give your chat [the Genie instructions](https://raw.githubusercontent.com/bilbop1/proof-loop/main/skills/genie/SKILL.md) and say “Use this for the notes below.” Remove private details before pasting notes. Installing a skill doesn't grant access to other chats.

## Here's where it got interesting

I asked for a faster way to copy the last few minutes of a call. The first promising number was how quickly the button woke up the program. I could still sit there waiting for the words.

Then we tried two versions side by side. **Both put the first word of a reply before the question.** The faster one showed me the mistake sooner. Imagine pasting that into another chat and asking it to work out what you and your friend agreed to.

Now I'd ask this.

> Give two friends different opinions on a call. Have one interrupt and change their mind. Can I tell which one agreed to what when I paste the conversation? Time how long it takes until I can actually do that.

[Here's what happened when we tried several versions.](references/first-copy.md)

## Borrow a question

| When you're thinking… | Give this to your chat |
| --- | --- |
| I've explained this five times. | [Which part of my request keeps getting lost between conversations?](library/phrases.md#recover-intent) |
| I have too many things going at once. | [Which parts can you hand off without making me the messenger?](library/dispatch.md) |
| Everyone keeps telling me it's good. | [Would a stranger pick ours if they didn't know who made it?](library/watch.md) |
| We keep trying variations of the same bad idea. | [What did we decide on day one that we'd never choose today?](library/posts.md#recovering-intent) |
| I feel like we're missing something obvious. | [What would our current way of checking let us get away with?](library/phrases.md#find-the-missing-variable) |
| What did I forget to answer? | [Ask Genie for a read-only catch-up.](#want-a-catch-up-without-starting-any-work) |
| Can you keep track of the follow-up? | [Have the project lead save a private note.](references/orchestrator.md) |

## The collection

- [70 ways to ask a better question](library/phrases.md). The words that prompted a change, a version you can copy and an example of what it changes.
- [23 posts I sent to my chats](library/posts.md). Each link comes with a prompt to try and a reason it might fail.
- [Where the advice came from](library/lineage.md). Some of the most interesting posts were replies to someone else.
- [The other 72 posts we looked at](library/screen.md). Most didn't give us enough to try.
- [The test where identical code looked 15.7% faster](references/comparisons.md#the-day-identical-code-beat-itself). For anyone who likes seeing the numbers.

You can get plenty out of this with one chat. Start with the question that made you think of something you're working on.
