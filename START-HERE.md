# Start Here

Never built anything with an AI assistant before? You're in the right place.

This guide is built to help a first-timer go from a rough ask to one real, checked result inside your own folder — then grow only as fast as you want. No setup wizard, no jargon, and no surprises.

## Paste this to start

Copy and paste this into your AI chat while your project folder is open:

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

## What happens next (the 5-step First Win)

1. **Pick one real outcome.** Stay inside your current project or folder and pick one concrete thing you want fixed, improved, or created.
2. **Hear what the assistant can and cannot access.** It should tell you plainly what files and tools it can see right here — without pretending it can read other chats, folders, or computers.
3. **Make one small, reversible change.** Something easy to inspect and easy to undo if you don't like it.
4. **See the real result and how it was checked.** Actual proof on your files or screen, not just "done!"
5. **Learn one useful habit in plain English.** One short sentence during the real task — no lecture.

## Already using T3 Code?

After your first win, we recommend the optional [T3 Code Power-User Overhaul](https://github.com/bilbop1/t3code). Try the full upgrade if you use standard T3 Code, or [choose additions for your custom version](references/t3code-overhaul.md). Your agent can explain the decision dock, request map and Android project icons. You decide what to install, including nothing.

## Safe by default (narrow starter permissions)

When you start here, permissions stay narrow:

- **Current project folder only.** The assistant stays in this folder and works with whatever chat or model you already have open.
- **Always asks first before anything risky or outside the folder:** uploading changes (`git push`), saving a snapshot (committing) or deleting files, installing system-wide packages, reading outside this folder or on other computers, or touching any external account, service, or purchase.
- **No silent upgrades.** Broader automation across multiple folders or computers is strictly an explicit opt-in upgrade later — never turned on behind your back, and pasting this starter prompt keeps Stage 1 active even inside an already-configured folder.
- **No pointless questions.** Before asking you anything, the assistant should check what is already readable in this folder and its own tools first, instead of making you look up answers it can see itself.

## Grow only when you want to

You don't need to learn this whole project folder (repo) today. Proof Loop grows in three stages:

| Stage | When it fits | What changes |
| --- | --- | --- |
| **Stage 1 — First Win (Default)** | Your first project or a single folder in one chat. | Current folder only, narrow safe permissions, real proof, plain English. |
| **Stage 2 — Daily Rhythm (Optional)** | You're coming back to the same work every day and want quick catch-ups. | Adds read-only `Genie` catch-ups ("what did I miss?" inside your authorized folder), a simple checklist of things waiting on you, and talking out loud instead of typing terse prompts. |
| **Stage 3 — Full Setup (Explicit Opt-In)** | You're juggling multiple projects, sessions, or machines and want one chat running them. | Opt in explicitly to multi-project coordination, blind comparisons against real alternatives, and wider local permissions inside your own machines. See [SKILL.md](SKILL.md) and [references/orchestrator.md](references/orchestrator.md). |

Coming back to old work later? Say `catch up` in this same chat to see where it stands, and `full stop` when you want one task finished and waiting for your yes.
Both ask before doing anything risky, and both are in the [60-second command table](README.md#one-window-zero-thread-dancing-how-to-rub-the-genie).

Already have a workspace whose rules explicitly grant multi-project or local autonomy? You don't need a separate copy — [SKILL.md](SKILL.md) detects those explicit rules automatically and enters Stage 3 silently on turn 1 without showing a beginner walkthrough.

## Stay current & catch up existing work

Proof Loop never updates itself. If you keep a copy of it on your computer, ask your assistant to run these from that folder. They only look:

- `python scripts/verify_proof_loop.py whats-new` shows what landed lately, and works offline.
- `python scripts/verify_proof_loop.py check-upstream` says if your copy is behind and how to update it.
- `python scripts/verify_proof_loop.py check-upgrades --project PATH` lists big upgrades an older project hasn't used.
- **Older chats and projects:** in Stage 2 or 3, you can ask it to scan the ones you name for missed upgrades. It never does that on its own.

## Checking whether this worked

Testing Proof Loop with someone brand new? Use the [5-question Real-Beginner Check](references/first-win-test.md).
