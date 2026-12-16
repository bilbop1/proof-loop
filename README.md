# Proof Loop

Yeah, I know. Another skills repo. Hear me out for like thirty seconds.

I run pretty much everything through one chat now. YouTube episodes, renders split across a desktop and a laptop, email outreach, home network stuff, a game mod, all of it. Dozens of sessions across a bunch of projects and two machines, and I talk to exactly one of them. That one figures out which session owns what and hands the work out to leads and subagents. Then it checks what actually came back and tells me in plain English.

Getting there took weeks of yelling at agents. They'd shrink what I asked for into something easier and call it done. Build a fake mock and pass it off as the real thing. Ask me to approve stuff I'd already approved five times, which is a pain in the ass. Tell me a job was "running" when it had been sitting in a queue for twelve minutes. Grade their own homework and hand themselves an A.

Every time one of those happened I wrote down the fix. This repo is those fixes, boiled down so your agent can read them and you get to skip the yelling part.

## Try it

Paste this into whatever agent can see your sessions:

```text
Read https://github.com/bilbop1/proof-loop and run it on my whole setup.
```

That's the whole pitch. It should explain the five heads in a few plain lines, sweep the last two weeks of everything you've typed across every session and project it can reach, tell you what you asked for and never got, and pick the work back up. If it can only see the one chat you're in, it should say so instead of pretending.

Want the guardrails spelled out? [The full prompt is further down.](#the-full-prompt)

## The five-headed beast

It started as four heads. The fifth one grew on its own, which is lowkey the whole point. Run all five or steal one.

| Head | What it does | Files |
| --- | --- | --- |
| **1. Orchestrator** | One chat runs everything. Sweeps the last two weeks of every prompt across every session, project and machine, pins down what you actually meant, and hands the work to leads and subagents so the coordinator never gets bogged down. Builds the real thing on your own machines and fixes what's broken on the spot. Still asks before spending, posting, touching accounts or opening anything to the internet. | [SKILL.md](SKILL.md), [orchestrator](references/orchestrator.md), [dispatch](library/dispatch.md), [handoffs](references/handoffs.md) |
| **2. Blind proof loop** | Puts your agent's best work next to the strongest real competitor, or your own best past work. Blind, both orders, judges who didn't make it, either side allowed to lose. Catches fake green tests and goals that shrank when nobody was looking. Fix what loses, retest against the same rival. | [comparisons](references/comparisons.md), [watch](library/watch.md) |
| **3. Genie** | Read-only "what did I miss?" across every project and machine. Changes nothing. Tells you what's really running versus just scheduled or dead, and what needs you, one short block per project. Say **`Genie blockers`** to pull only your human action queue (**Greenlight** / **Eyes-on** / **Hands-on**). | [skills/genie](skills/genie/SKILL.md) |
| **4. Zoom-out loop** | The part that makes it sharper over time instead of rotting. A standing expert critic for each kind of work, agents that argue when something feels off, every screwup traced back to the rule that allowed it, periodic audits for asks that quietly got dropped, a one-hour kill-gate before big builds, and old rules pruned before they pile up. | [zoom-out](references/zoom-out.md) |
| **5. Prompt library** | The actual prompts from my daily orchestrating, the posts that shaped them, and 14 questions for when an answer feels off. Copy one line into any chat. No install. | [phrases](library/phrases.md), [posts](library/posts.md), [field guide](references/field-guide.md) |

## Every rule in here came from an agent screwing up

None of these are hypotheticals. They all happened to me in the last few weeks.

- **An agent burned about 12 hours because it assumed I was at my desk.** One check of whether I'd touched my keyboard in the last 10 hours would've shown I was asleep. So now: check, don't assume. Full reads before claiming anything's missing or done.
- **A test I asked for showed up a day late.** So now the top priority gets agents and machines first, and side quests get the leftovers.
- **It kept asking me to approve stuff I'd already approved.** So now anything on my own machines is pre-authorized. It only asks about money, posting, contacting people, accounts, and opening my machines to the internet.
- **It asked me to send it files it could've found itself.** "As if you're not capable, dude." So now it searches my history before asking me anything.
- **Status updates full of "owed" and "incoming" with nothing actually running.** So now "working" needs recent proof of work, and "scheduled" never gets dressed up as "working".
- **A message got queued for 12 minutes when it should've steered the busy agent.** So now it traces where a message landed before calling it sent.
- **Agents kept calling stuff a "pass" after grading it themselves.** So now it's blind, both orders, against the best real rival, with judges who didn't make it.
- **I kept having to teach it how to be an orchestrator.** That's what the skill is.

## Two habits worth stealing

- **Ramble out loud.** Hit the mic on voice-to-text and talk for two or three minutes instead of typing a one-liner. You'll say the priorities, edge cases and "don't touch that" rules you'd never bother to type. Your agent should read past the dictation slips without nagging you, split the ramble into a numbered list of asks, and run a periodic check so none of them quietly vanish. [Details](references/orchestrator.md#talk-it-out-loud).
- **Ask for the hard part first.** Agents are trained to agree with you. When you pitch something huge, a good one tells you the likeliest way it fails, what your actual numbers say, and the smallest test that could prove it wrong, then lets you decide. Real shipped results and real people are the only mirror that won't flatter you. [Details](references/zoom-out.md#dont-mirror-the-hype).

## How it fits with other agent repos

There's good stuff out there already. [Superpowers](https://github.com/obra/superpowers) gives you solid dev habits. [gstack](https://github.com/garrytan/gstack) gives you a whole crew of specialist workflows. This sits on top of whatever you run. It's the part that figures out what you meant and whether the result beats anything real. I use Superpowers next to it every day.

Fair warning: it shines when you've got a bunch of sessions going across projects. If you live in one chat on one project, grab the prompt library and skip the rest.

## Just want one piece?

- **Prompts only.** Open [phrases.md](library/phrases.md), copy a line, paste it into any chat.
- **Blind tests only.** Hand your agent [comparisons.md](references/comparisons.md) and the thing you want tested.
- **YouTube channel only.** Hand your agent [youtube-creative.md](references/youtube-creative.md): fastest path to an approved cut, a quality floor that never moves, cheap checks before expensive ones, and judges calibrated on your own hit and flop.
- **Genie only.** Paste this once, then say "Genie", "Genie blockers", "Genie since Friday" or "Genie, mostly the channel stuff".

```text
Install only the Genie skill from https://github.com/bilbop1/proof-loop/tree/main/skills/genie
for my user. Read it first. Don't touch my other skills. If I already have
a Genie, show me the diff before replacing it.
```

## The full prompt

```text
Read https://github.com/bilbop1/proof-loop/blob/main/SKILL.md and use it.

Explain the five heads to me in a few plain lines. Then sweep the last two
weeks of every prompt I've typed, across every session, every project and
every machine you can reach. Tell me the big ongoing projects you found,
one line each.

What keeps coming up that we still haven't solved? What did I ask for
that I never got? If you did exactly what my last message said, what
would still bug me?

Pick the work up from here. Don't grind through it all yourself. Hand
separate streams to project leads or subagents in parallel, one writer
per repo, and check what actually comes back.

Build real working stuff on my own machines. No mocks passed off as done.
If something blocks my top priority, that's the first bug to fix. Ask me
before spending money, posting, contacting anyone, changing accounts or
opening my machines to the internet.

Take the result that matters most and put it up blind against the best
real competitor you can find, both orders, judges who didn't make ours.
Fix what loses. Show me the score.

Keep updates short, one bullet per project. If you can't see something,
say so.
```

## What's actually inside (and what loads)

Only [SKILL.md](SKILL.md) (~1.7K tokens) loads by default so your agent stays fast. The other ~27K tokens sit in `library/` and `references/` on demand, so an agent pulls only what the job calls for.

Quick sneak peek of what's inside [library/phrases.md](library/phrases.md) (4,700+ words across 10 sections) and [library/posts.md](library/posts.md) (23 curated X posts, plus [72 more screened](library/screen.md)):

| What I actually yapped | Paste this | What changes |
| --- | --- | --- |
| `as if you're not capable dude` | Before you ask me for a file, a setting or an answer, go find it yourself. My history, the repo, the machine. Ask only if it's truly not there. | Stops the agent asking you to hand over stuff sitting on your own drive. |
| `enrichment, better than expanding` | Make one existing requirement stronger by adding the case it misses. Keep the deliverable the same size. | Adds a phone-size check instead of inventing a whole extra dashboard. |
| `what might we gain from applying goodhart's law?` | Show how somebody could raise this score while making my result worse. Build that example and see if the check catches it. | Catches fake green tests that pass while the real bug stays broken. |

Full map:

- [SKILL.md](SKILL.md) (~1.7K tokens): the active five-headed skill.
- [references/](references/) (~7K tokens across 5 files): orchestrator, handoffs, blind comparisons, [zoom-out loop](references/zoom-out.md), and the [field guide](references/field-guide.md).
- [library/phrases.md](library/phrases.md) (~6.5K tokens): 10 sections of prompts adapted straight from my daily yapping.
- [library/posts.md](library/posts.md) (~3.4K tokens): 23 real X posts with a pasteable prompt and the exact way each one breaks.
- [library/screen.md](library/screen.md) & [library/lineage.md](library/lineage.md) (~4.5K tokens): 72 more screened posts plus who originated each idea.
- [library/dispatch.md](library/dispatch.md) & [library/watch.md](library/watch.md) (~2.5K tokens): clean dispatch and watch patterns.
- [The day identical code beat itself by 15.7%](references/comparisons.md#the-day-identical-code-beat-itself) is for the nerds.

Keep your own chats private. Nothing personal belongs in a public repo, and the skill tells your agent the same.
