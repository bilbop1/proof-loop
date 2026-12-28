# Did my message actually land?

I sent a correction to a busy agent. It sat in a queue for twelve minutes as a separate turn instead of steering the work already running. The agent kept building the old version the whole time, and the orchestrator told me it was "sent."

Another time a job showed up as a success, then twelve minutes later the same job showed up as cancelled. Turned out the system had handed the message to the agent that was already busy and cancelled the extra job. Nobody had checked whether that agent ever did anything with it.

Before you ask for another run, try this:

> Find my original request for [result]. Follow it if it moved to a different session or job. Which agent got my latest correction? Where did the result end up? Check whether I can actually use it there. Don't run anything again while you're looking.

## What each step actually proves

| What you found | What it proves | What to check next |
| --- | --- | --- |
| The tool says "Success" | It accepted the request | Did the message reach the right session? |
| The message shows up in that session | It arrived | Did it steer the running turn or sit in a queue? |
| An agent started work | You know which run to read | Did it act on this request and the latest correction? |
| There's a finished file | Somebody made a file | Is it the right version? Does it open where you asked for it? |
| You opened the right file there and it works | You got the result | Did anybody actually tell the user? |

Look for a request ID if there is one. Check the destination and the version too. Two jobs both called "episode 2 render" can have different audio.

Sometimes the only missing piece is the reply. If the agent already knows which file went out, it should say so now, even while it's still checking the rest.

## Make sure a correction got through

"Got it" means the message arrived. When a mistake would cost you, ask the receiving agent a question it can only answer if it read the thing.

> Which version are you allowed to change right now? What, if anything, are you allowed to send? What would make you stop?

Practice this on a throwaway project with nothing real attached. Mark one draft as approved and scheduled, leave a second one as a draft, then flip the first to "show me first" while the agent's mid-task. Hand the work to a fresh chat. It should flag the scheduled one, point at the message that pulled permission and leave both drafts editable. If it misses the change, find out whether it ever got the message before you waste time rewording it.

## When the screen dies after you click

The upload page spun and went blank. You might already have a public video.

> Check the channel's uploads for this exact file. Look for a video ID or a receipt. If you can't tell whether it went through, say what's missing and don't upload again.

Some services let an agent tag repeat attempts with one unique key so a retry can't double up. Reuse the same key for every attempt at the same action. A fresh key each time throws that protection away. If anything about the action changed, check what was approved before trying again.

## The note for the next agent

Put it in the session where the work started, or in the project's private notes for anything long. Something like:

> The intro renders fine on the desktop but the laptop's copy has no audio after a fresh pull. The episode lead has the latest project. Pull again on the laptop and play the first 10 seconds. Keep the desktop render. You can fix a local copy. Leave the uploaded version alone. Bring back which machine, which file and what you heard.

Give one agent the job of checking the answer and bringing it back. If several agents help, give them different questions and one editor for any file they share. When a new agent takes over, confirm who still has work running and where the results will land. Leave live jobs alone.

Link evidence in the private workspace. Keys, customer info and full chat logs stay out of the note.

## Before you walk away

Review partner PRs directly on shared repos. Never merge in catch-up, full-stop or read-only mode. Elsewhere, merging requires explicit approval and passing checks. Apply the public release gate and final owner approval before any public push.

Make sure the next agent knows what it may spend or change and when to stop. For each open question, write what would settle it. If repeated attempts keep showing the same problem, save the best checked version plus one failing example and move on to a different check.

Ask which jobs are actually running and where their answers will show up. If an agent can't keep working after you close the chat, it should say so while you're still there.

## Guard against Compaction Amnesia on Human Blockers

Chat compaction silently drops open human-in-the-loop gates (licensing purchases, launch packets, uploads, billing fixes) whenever they live only in thread history. Never trust chat memory or a compacted summary for what still needs the user.

Only normal execution sessions (the coordinator or worker running real work — never read-only `Genie`) create, edit, and update the canonical on-disk human-blocker ledger (`HUMAN-BLOCKERS.json` / `HUMAN-BLOCKERS.md`) with unique slug IDs, bucket (`hands_on` | `eyes_on` | `greenlight`), priority, exact target, status (`open` | `done` | `killed`) and `closed_evidence`.
Open blockers can never be silently deleted across compaction or handoffs; closing one requires concrete verified `closed_evidence` or an explicit user kill. After any compaction or handoff, read the disk ledger and verify `0` open blockers were dropped before answering what needs the user. Read-only `Genie` only inspects the ledger and reports plainly if it is missing or stale.
