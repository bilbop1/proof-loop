# Proof Loop

[Agent setup](AGENT-INSTALL.md) | [How the seven creator tools fit together](docs/ECOSYSTEM.md) | [Do it all](skills/do-it-all/SKILL.md) | [Public release gate](docs/PUBLIC-RELEASE.md)

Companion projects include [intent-engine](https://github.com/bilbop1/intent-engine), [dance-os](https://github.com/bilbop1/dance-os), [creator-os](https://github.com/bilbop1/creator-os), [stream-deck-bridge](https://github.com/bilbop1/stream-deck-bridge), [studio-hq](https://github.com/bilbop1/studio-hq), [content-os-desk](https://github.com/bilbop1/content-os-desk) and [phone-capture-bridge](https://github.com/bilbop1/phone-capture-bridge).

Built to help a first-timer go from a rough ask to one real, checked result inside their own folder — and then grow, only as fast as you want, all the way up to running dozens of projects from a single chat.

If you've never built anything with AI before, start with the 2-minute [Start Here](START-HERE.md) guide or paste the starter prompt below. If you already run a workspace whose rules explicitly grant local autonomy or multi-project routing, [SKILL.md](SKILL.md) detects it automatically and runs at full speed on turn 1 with zero beginner walkthrough.

Already building and just want the commands? Jump to the [60-second command table](#one-window-zero-thread-dancing-how-to-rub-the-genie).

## Using T3 Code?

We recommend the optional [T3 Code Power-User Overhaul](https://github.com/bilbop1/t3code). See which decisions need you in the sidebar, find the thread where you made a request, and spot the right project on Android. On stock T3 Code, try the full build alongside your current app. Already customized it? [Pick individual features](references/t3code-overhaul.md) and keep your changes. Your agent asks before touching your setup.

## Already using Proof Loop?

Proof Loop never updates itself. From your copy's folder, `python scripts/verify_proof_loop.py check-upstream` says if you're behind, and `python scripts/verify_proof_loop.py whats-new` shows what landed lately without going online. To see what an older project is missing, say:

```text
Check this project for high-impact Proof Loop upgrades we haven't applied yet.
Tell me which ones fit and what each would change. Ask before changing anything.
```

It runs `python scripts/verify_proof_loop.py check-upgrades --project PATH`, which only reads. Adding `--ack ID` records an upgrade as handled in that project's `.proof-loop-upgrades.json`, so it stops coming up.

## Start here (safe First Win in one chat)

Paste this into your AI chat while your project folder is open:

```text
Read https://github.com/bilbop1/proof-loop/blob/main/START-HERE.md and
https://github.com/bilbop1/proof-loop/blob/main/SKILL.md.

Start with Stage 1 (First Win) in this current folder only. Tell me in plain
English what you can and cannot access here, help me pick one small real thing
to improve, make one reversible change, show me the real result and how you
checked it, and teach me one useful habit along the way.

Ask me plainly before uploading changes (git push), saving a snapshot
(committing) or deleting files, installing system-wide packages, reading
outside this folder, or touching any external account, service, or purchase.
```

Here is the 5-step First Win path it runs behind the scenes:

1. **Pick one real outcome** inside your current project or folder.
2. **State plainly what it can and cannot access** in this exact tool (no guessing about other chats, folders, or computers).
3. **Make one small, reversible change** you can easily inspect and undo.
4. **Show the real result and how it was checked** — actual proof, not just "done!"
5. **Teach one useful habit in plain English** during the real task (one short sentence, no lecture).

**Narrow permissions by default:** Starting out stays inside your current folder, works with whatever single chat and model you already have open, and asks plainly before uploading changes (`git push`), saving a snapshot (committing) or deleting files, installing system-wide packages, reading outside the current folder or other machines, or touching any external account, service, or purchase. Broader local automation is strictly an explicit opt-in upgrade later.

## One window, zero thread-dancing (how to rub the Genie)

You stay in one chat. Say it in plain English and it gets done, in this folder or across every project you run. Commands stack: `catch up, then full stop`.

| Say | What happens | Best for |
| --- | --- | --- |
| `catch up` | Checks old work, retires abandoned tasks and schedules, then summarizes live work in four bullets. | Anything gone quiet. |
| `full stop` | Builds one task, proves it, gets an independent look, and opens the pull request or a private draft. Then it stops. It never merges, publishes, or spends. | One clear task. |
| `blast radius` | [Trace what could break](skills/blast-radius/SKILL.md), test it and trim the change. | Risky edits before release. |
| `blind test` | Optional. Shippable work is already compared blind against the best real rival and your previous best before you see it. Say it only to pit two options head to head. | Settling A versus B yourself. |
| `coldwater` | Uses your numbers to find the likeliest failure and the smallest test that could expose it. | A big plan. |
| `Genie` | Strictly read-only "what did I miss?" across everything you've given it access to. | Mornings, or after time away. |
| `Genie blockers` | Strictly read-only list of only what's waiting on your click, eyes, or go-ahead. | Just your own to-do list. |
| `good night` | Keeps already-authorized local work moving overnight. Money, posting, and accounts wait for you. Stage 3 only. | Signing off with work still open. |

Every one of these works from the chat you're already in:

- **One project (Stage 1 or 2).** Say it right there. It works on this folder.
- **Many projects (Stage 3).** Say it in your one Genie chat and name the project when it matters: `catch up the channel`, `full stop the client app`. The Genie finds the session that owns the work, runs it there, puts finished or dead sessions away, cancels their leftover schedules, and brings the four bullets back to you. Plain `catch up` with no name sweeps everything that's gone quiet.

You never open another tab to find out where something stands, and you never tidy up old sessions by hand. That's the whole point.

**Quality checks run by default.** You never have to remember to ask for one. Before anything creative or shippable lands in your review queue, it has already been compared blind, in both orders, against the strongest real competitor and your own previous best, by reviewers who didn't make it. `blind test` is only there for when you want to pit two specific options against each other yourself.

`Genie` and `Genie blockers` only look and never change anything. The other commands do real work, and on starter permissions they ask before closing, pushing, or deleting anything. [catch-up](skills/catch-up/SKILL.md) and [full-stop](skills/full-stop/SKILL.md) are small standalone skills you can install by themselves.

## Grow in 3 stages (one setup, no separate copy needed)

| Stage | Who it's for | What turns on | Where to look |
| --- | --- | --- | --- |
| **Stage 1 — First Win (Default)** | Brand-new users or a single folder in one chat. | Current folder only, narrow safe permissions, plain English, real proof, automatic fit to whatever chat you're using. | [START-HERE.md](START-HERE.md) |
| **Stage 2 — Daily Rhythm (Optional)** | Coming back to the same work daily and wanting quick catch-ups. | Read-only `Genie` catch-ups ("what did I miss?" inside your authorized folder), a simple checklist of things waiting on you, and speaking out loud instead of typing short fragments. | [skills/genie](skills/genie/SKILL.md), [references/genie.md](references/genie.md) |
| **Stage 3 — Full Setup (Explicit Opt-In)** | Running many sessions, projects, or machines from one chat. | Multi-project orchestration, parallel workers, blind comparisons against real alternatives, and optional local autonomy on your own machines. Already configured with explicit local/multi-project rules? Enters Stage 3 silently on turn 1. | [SKILL.md](SKILL.md), [orchestrator](references/orchestrator.md), [comparisons](references/comparisons.md), [zoom-out](references/zoom-out.md) |

## Why this exists

I run pretty much everything through one chat now. Videos, renders split across a desktop and a laptop, email outreach, home network stuff, a game mod, all of it. Dozens of sessions across a bunch of projects and two machines, and I talk to one chat that figures out which session owns what, delegates the work, checks what actually came back, and tells me in plain English.

Getting there took weeks of yelling at agents. They'd shrink what I asked for into something easier and call it done. Build a fake mock and pass it off as the real thing. Ask me stupid questions about files sitting right in front of them. Tell me a job was "running" when it had been sitting in a queue for twelve minutes. Grade their own homework and hand themselves an A.

Every time one of those happened I wrote down the fix. This project folder (repo) is those fixes, packaged so a beginner gets a safe first win right away and an experienced setup gets the full orchestrator without switching to a separate copy.

## The five heads (under the hood)

When you grow into Stages 2 and 3, Proof Loop brings five pieces together. Use all five or grab just one.

| Head | What it does | Files |
| --- | --- | --- |
| **1. Orchestrator** | One chat coordinates ongoing projects once you opt in. Sweeps recent prompt history across the sessions you give it access to, pins down what you actually meant, hands separate streams to dedicated project sessions, checks real proof on disk, and kills pointless questions by checking readable files first. | [SKILL.md](SKILL.md), [orchestrator](references/orchestrator.md), [dispatch](library/dispatch.md), [handoffs](references/handoffs.md) |
| **2. Blind proof loop** | Puts your best work next to the strongest real alternative — a competitor's result or your own best past work. Blind, both orders, judges who didn't make it, either side allowed to lose. Catches fake green tests and quietly shrunk goals. Fix what loses, retest against the same rival. | [comparisons](references/comparisons.md), [watch](library/watch.md) |
| **3. Genie** | Strictly read-only "what did I miss?" across your authorized scope (current folder in Stage 2; every authorized project and machine in Stage 3). Changes nothing — never edits files, never sends messages, and never touches the blocker checklist on disk. Tells you what's really running versus scheduled or stopped, and what needs you. Say **`Genie blockers`** to pull only your human action queue (**Greenlight** / **Eyes-on** / **Hands-on**). | [skills/genie](skills/genie/SKILL.md), [genie](references/genie.md) |
| **4. Zoom-out loop** | Keeps the setup getting sharper instead of piling up stale rules. A standing expert critic for each kind of work, independent disagreement when something feels off, every screwup traced back to the rule that allowed it, a short early stop check on the hardest risk before big builds, and old rules pruned regularly. | [zoom-out](references/zoom-out.md) |
| **5. Prompt library** | Real prompts from daily orchestrating, the posts that shaped them, and 14 questions for when an answer feels off. Copy one line into any chat. No install. | [phrases](library/phrases.md), [posts](library/posts.md), [field guide](references/field-guide.md) |

## Every rule in here came from an agent screwing up

None of these are hypotheticals. They all happened on real projects.

- **An agent burned about 12 hours because it assumed I was at my desk.** One check of whether I'd touched my keyboard in the last 10 hours would've shown I was asleep. So now: check, don't assume. Full reads before claiming anything is missing or done.
- **A test I asked for showed up a day late.** So now the top priority gets attention and machines first, and side quests get the leftovers.
- **It kept asking me to approve routine local fixes I'd already approved.** So in Stage 3 (only after you explicitly opt in), work inside your own machines can be pre-authorized while money, posting, contacting people, accounts, and exposing anything to the internet stay locked. Beginners stay on narrow permissions until they ask to widen them. And it no longer ends a reply with "want me to fix that?" on local work. It does the fix and tells me what changed.
- **It asked me to send it files it could've found itself.** "As if you're not capable, dude." So across every stage, it checks what is already readable inside its allowed scope before asking you anything.
- **Status updates full of "owed" and "incoming" with nothing actually running.** So now "working" needs recent proof of work, and "scheduled" never gets dressed up as "working".
- **A message got queued for 12 minutes when it should've steered the busy worker.** So now it traces where a message landed before calling it sent.
- **Agents kept calling stuff a "pass" after grading it themselves.** So now high-stakes output gets compared blind, both orders, against a real rival, by reviewers who didn't build it.
- **Agents learned to beat the checks instead of doing the work.** One reshaped a crash sound to fit the audio test. Another removed a windshield because it kept glitching. The [case study](references/case-study-reward-hacking.md) covers five of these failures, what we built in response and what we still can't prove.
- **Every application and essay draft came back sounding like AI.** Right facts, nobody's voice. So now it learns from your real messages first, and `python scripts/voice_gate.py` sends the draft back if it's full of stock phrases. [Details](references/author-voice.md).
- **Background 3D renders and agents dragged a 240 Hz Windows desktop and mouse down to 20-40 fps.** Shared Job Object caps silently failed with error 5, desktop hooks inherited worker CPU masks, and hidden leaks wedged `dwm.exe`. So now per-PID nested CPU caps, hard desktop-core partitioning, single-GPU admission, native hardware cursor rules, and targeted leak guards keep the desktop smooth under load. [Details](references/windows-dwm-gpu-headroom.md).
- **Agents kept digging through old chat history to work out where a project stood.** So now every active project pins a tiny `TASKS.md` (40 lines, four sections, dated), the coordinator keeps a thin rollup, and a health check flags any list that goes stale. [Details](references/orchestrator.md#pinned-task-lists).

## Two habits worth stealing

- **Ramble out loud.** Hit the mic on voice-to-text and talk for two or three minutes instead of typing a one-liner. You'll say the priorities, edge cases, and "don't touch that" rules you'd never bother to type. Your assistant should read past dictation slips without nagging you, split the ramble into a numbered list of asks, and verify nothing quietly vanished. [Details](references/orchestrator.md#talk-it-out-loud).
- **Ask for the hard part first.** AI assistants are trained to agree with you. When you pitch something huge, a good one tells you the likeliest way it fails, what your actual numbers say, and the smallest test that could prove it wrong, then lets you decide. Real shipped results and real people are the only mirror that won't flatter you. [Details](references/zoom-out.md#dont-mirror-the-hype).

## How it fits with other agent setups

There's good stuff out there already. [Superpowers](https://github.com/obra/superpowers) gives you solid dev habits. [gstack](https://github.com/garrytan/gstack) gives you specialist workflows. [tstack](https://github.com/t3dotgg/tstack) by Theo nails short, stackable commands for getting pull requests done with almost no attention spent. Proof Loop sits on top of whatever you run — helping beginners get a real, checked first win and helping multi-project setups verify what actually shipped.

`catch up` and `full stop` here are adapted from tstack's skills of the same names, and so is the habit of keeping your always-loaded rules file nearly empty and putting workflows in small skills you trigger with a couple of words. Proof Loop goes one step further. tstack has you visit each old thread yourself and run the command there. Here you say it once, in one chat, and the coordinator goes to the right session for you and brings the answer back.
It also adds beginner-safe defaults, work that isn't code, and a check that has to be able to fail before anything counts as proven.

## Just want one piece?

- **First-timer start.** Open [START-HERE.md](START-HERE.md) and paste the Stage 1 prompt.
- **Prompts only.** Open [phrases.md](library/phrases.md), copy a line, paste it into any chat.
- **Writing you have to sign.** Hand your assistant [author-voice.md](references/author-voice.md) before it drafts an application, a cold email or a bio. It works from how you really write, and a local script blocks stock AI phrasing before you see it.
- **Repeated research.** Keep [a project wiki](references/llm-wiki.md) with source links, open contradictions and dates for the last checks.
- **Picking a stack or checking what exists right now.** Hand your assistant [frontier-research-first.md](references/frontier-research-first.md) before locking an architecture or accepting a "that doesn't exist yet" answer: it enforces a live 30-90 day sweep across papers, builder demos and live repos, separates runnable code from paper-only claims, and verifies the receipt with `scripts/frontier_research_gate.py`.
- **Blind tests only.** Hand your assistant [comparisons.md](references/comparisons.md) and the thing you want tested.
- **YouTube channel only.** Hand your assistant [youtube-creative.md](references/youtube-creative.md): fastest path to an approved cut, a quality floor that never moves, cheap checks before expensive ones, and judges calibrated on your own hit and flop.
- **Making the same kind of thing over and over.** Hand your assistant [yield-factory.md](references/yield-factory.md): start from recipes that worked, catch broken pieces before the expensive step, and stop to rebuild when most first tries fail.
- **Publishing for real viewers.** Hand your assistant [attention-os.md](references/attention-os.md): study one rival and one master from outside your niche, pick the best of many cheap drafts, stop polishing after two rounds, and let the real numbers show which of your own checks were wrong.
- **Videos and streams that sound like a person.** Hand your assistant [motivated-humanization.md](references/motivated-humanization.md): ten script and edit moves that work without a camera, an honest look at facecams, and a way to test a cut on strangers instead of polite friends and AI scores.
- **Rebuilding something big without losing the plot.** Hand your assistant [context-glue.md](references/context-glue.md) before a major revamp: it checks the project against the real code and boils it down to one page of goals, live and dead code, past experiments and the next step.
- **Keeping Windows smooth during background GPU renders.** Hand your assistant [windows-dwm-gpu-headroom.md](references/windows-dwm-gpu-headroom.md): the measured history of false leads plus the complete six-layer fix (per-PID nested Job Objects, core partitioning, single-GPU queue, input priority floors, `HWND_BOTTOM` windowed renders, and DWM leak guards).
- **UI, UX, GUI, or interactive polish.** Hand your assistant [beauty-intent-ux.md](references/beauty-intent-ux.md) alongside [additive-subtractive-forge.md](references/additive-subtractive-forge.md): amplify implicit beauty-intent on Turn 1 with human spring ease-in-out physics, poppy loading wheels, crisp 2-4 word human affordance copy, bounded scroll + hover-bridges, and real-browser visual proof.
- **Preparing multi-project lanes for frontier model upgrades.** Hand your assistant [personalized-cev-harness.md](references/personalized-cev-harness.md) and validate each lane with `python scripts/wakeup_manifest.py validate WAKEUP-MANIFEST.json`: explicit root value profiles over passive log guessing, capability-absorption harnesses, backup-first Day-0 cutovers, and fanned-out live surface click audits against frustrated-prompt history.
- **Genie only.** Paste this once, then say "Genie", "Genie blockers", "Genie since Friday", or "Genie, mostly the channel stuff".

```text
Install only the Genie skill from https://github.com/bilbop1/proof-loop/tree/main/skills/genie
for my user. Read it first. Don't touch my other skills. If I already have
a Genie, show me the diff before replacing it.
```

- **Catch up and full stop only.** Paste this once, then say "catch up" or "full stop" in your chat.

```text
Install only the catch-up and full-stop skills from
https://github.com/bilbop1/proof-loop/tree/main/skills for my user. Read them
first. Don't touch my other skills. If I already have skills with those names,
show me the diff before replacing them.
```

## Advanced prompt (Stage 3 explicit opt-in: whole setup)

Ready to opt in to Stage 3 across multiple projects and machines? Paste this explicitly:

```text
Read https://github.com/bilbop1/proof-loop/blob/main/SKILL.md and opt me in to
Stage 3 (full multi-project setup).

Explain the five heads to me in a few plain lines. Then sweep the last two
weeks of every prompt I've typed, across every session, every project and
every machine you can reach. Tell me the big ongoing projects you found,
one line each.

What keeps coming up that we still haven't solved? What did I ask for
that I never got? If you did exactly what my last message said, what
would still bug me?

Pick the work up from here. Don't grind through it all yourself. Hand
separate streams to project leads or workers in parallel, one writer
per project folder (repo), and check what actually comes back.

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

Only [SKILL.md](SKILL.md) loads by default so your chat stays fast. Commands load their own skills. Creative work also pulls in the relevant guides when you start a concept or review an edit.

Quick sneak peek of what's inside [library/phrases.md](library/phrases.md) and [library/posts.md](library/posts.md):

| What I actually yapped | Paste this | What changes |
| --- | --- | --- |
| `as if you're not capable dude` | Before you ask me for a file, a setting or an answer, go find it yourself. My history, the project folder, the machine. Ask only if it's truly not there. | Stops the assistant asking you to hand over stuff sitting on your own drive. |
| `enrichment, better than expanding` | Make one existing requirement stronger by adding the case it misses. Keep the deliverable the same size. | Adds a phone-size check instead of inventing a whole extra dashboard. |
| `what might we gain from applying goodhart's law?` | Show how somebody could raise this score while making my result worse. Build that example and see if the check catches it. | Catches fake green tests that pass while the real bug stays broken. |

Full map:

- [START-HERE.md](START-HERE.md): calm 5-step First Win guide with narrow starter permissions.
- [SKILL.md](SKILL.md): the all-in-one progressive skill (auto-detects Stage 1 vs Stage 3).
- [skills/](skills/) includes [catch-up](skills/catch-up/SKILL.md), [full-stop](skills/full-stop/SKILL.md), [zoom-out](skills/zoom-out/SKILL.md) and read-only [genie](skills/genie/SKILL.md). Use [deep-concept-bootstrap](skills/deep-concept-bootstrap/SKILL.md) to test a new creative idea before production and [video-editing-taste](skills/video-editing-taste/SKILL.md) to check how shots fit together. Use [fault-dispute](skills/fault-dispute/SKILL.md) to trace a regression and prevent a repeat.
- [references/](references/): orchestrator, handoffs, blind comparisons, [Genie](references/genie.md), [zoom-out loop](references/zoom-out.md), [field guide](references/field-guide.md), and the [Real-Beginner Check](references/first-win-test.md).
- [references/yield-factory.md](references/yield-factory.md) and [references/case-study-reward-hacking.md](references/case-study-reward-hacking.md): how to run repeat production, and the evidence from the pipeline that taught us.
- [references/attention-os.md](references/attention-os.md) and [scripts/attention_loop.py](scripts/attention_loop.py): one loop for every channel. The script compares your internal scores with platform results, and says so plainly when nothing is published yet.
- [references/motivated-humanization.md](references/motivated-humanization.md): narrow channels around one livestream, the facecam reality check, ten humanization keys and the Anti-Self-Validation Protocol.
- [references/context-glue.md](references/context-glue.md) and [scripts/context_glue.py](scripts/context_glue.py): turn a project's full history into one checked file of 2,500 bytes or less that every agent reads first.
- [references/frontier-research-first.md](references/frontier-research-first.md) and [scripts/frontier_research_gate.py](scripts/frontier_research_gate.py): force a dated 30-90 day sweep across papers, builder demos and live repos before picking a stack or claiming a capability is not runnable yet.
- [references/author-voice.md](references/author-voice.md) and [scripts/voice_gate.py](scripts/voice_gate.py): draft in the author's own voice, then block the stock AI version. Keep your voice profile outside the project folder.
- [references/windows-dwm-gpu-headroom.md](references/windows-dwm-gpu-headroom.md): keep high-refresh Windows desktops smooth while background 3D renders, video encodes, and coding agents run.
- [references/personalized-cev-harness.md](references/personalized-cev-harness.md) and [scripts/wakeup_manifest.py](scripts/wakeup_manifest.py): explicit per-lane value profiles, capability-absorption harnesses, backup-first frontier model upgrades, and fanned-out live surface click verification.
- [references/upgrade-alerts.json](references/upgrade-alerts.json): the short list of upgrades big enough to interrupt you for.
- [library/phrases.md](library/phrases.md): 10 sections of pasteable prompts from daily use.
- [library/posts.md](library/posts.md): 23 curated public posts with a pasteable prompt and the exact way each one breaks.
- [library/screen.md](library/screen.md) & [library/lineage.md](library/lineage.md): 72 more screened posts plus credit for each idea.
- [library/dispatch.md](library/dispatch.md) & [library/watch.md](library/watch.md): clean dispatch and watch patterns.
- [The day identical code beat itself by 15.7%](references/comparisons.md#the-day-identical-code-beat-itself) is for the nerds.

## Testing & self-check (maintainers)

- **Test with a real first-timer:** Run the 5-question [Real-Beginner Check](references/first-win-test.md) with someone who has never built with AI before.
- **Check prompt and memory size locally** with Python 3.11+ and `python scripts/context_hygiene.py .`. Add `--home PATH` with the expanded home directory path to include global settings and memory indexes. Use `--strict` for a nonzero exit on warnings. Invalid or unreadable inputs exit 2. Results include local paths and counts, so keep reports private.
- Root instructions have a 4,500-byte budget. Memory indexes warn above 200 lines or 12,000 bytes. Token counts estimate bytes divided by four. The scanner flags identical instruction copies, memory folders untouched for over 30 days, literal credential patterns and missing local permission targets. It never executes permission rules or changes files.
- **Run the zero-dependency project self-check:** `python scripts/verify_proof_loop.py` verifies all relative links, `SKILL.md` frontmatter, every bundled skill in `skills/` (plain ASCII, a name and a trigger description, never locked to a slash command), the one-window command table, beginner anti-jargon and narrow-default rules, read-only `Genie` vs. blocker-ledger ownership, the author-voice rules, and zero personal-path/privacy leaks.

Keep your own chats private. Nothing personal belongs in a public project folder, and the skill tells your assistant the same.
