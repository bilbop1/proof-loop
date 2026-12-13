# What's waiting on me?

> Look through the last two weeks of [chats you may read]. What did I forget to answer? What am I still waiting for from you? Check the later replies and the work itself before putting anything on either list. Keep a private note in [workspace] so I can ask here next time.

Say you left this message in a chat about two school concerts.

> Friday's concert moved to the gym. Saturday's still in the auditorium. Fix Friday's invitation and let me see it before you send it.

The draft says "Gym." Tap **Add to calendar** and it still sends you to the auditorium.

Whose turn is it? The calendar needs fixing before you have anything worth approving. If a different chat made the calendar file, the chat you asked should follow up there and bring you the corrected invitation. That's the job of the orchestrator.

## How much could your chat see?

Unless you choose other dates, the agent looks back 14 days in your time zone. It reads the history without changing it. For each source, it should tell you how much it read and point out gaps.

> I read 18 of 21 chats. Three wouldn't open, and the first half of the concert chat was missing.

If it read a sample, it should say how it picked the chats. If it can't read a source, it can start with what you supplied and ask for just the missing excerpt if a decision depends on it. Keep private notes in your approved workspace. Leave personal details and chat logs out of public files, the skill itself and requests for outside review.

## What belongs on the list?

- **Your own requests.** Three agents quoting the same message can make one task look like four. Trace it back to your words. Keep separate versions and destinations straight, even if Friday and Saturday have identical filenames.
- **Answers you never got.** Check later replies, scheduled work and the actual files. If the attachment was fixed yesterday, the agent can answer you now and leave the file alone.
- **Changes of plan.** Link to the message that changed the decision. Say what it replaced and who still has the old instructions. Moving this Friday's concert says nothing about next week's venue. If a mistake keeps happening, [test a proposed rule on a fresh example](comparisons.md#when-a-correction-deserves-to-stick).

Keep last month's approvals with last month's invitations. Check what you agreed to for this one.

## What the next chat needs

Keep using the private project notes you already have. Otherwise, one private file that a fresh chat can open will do. If the agent can't save it, it should give you the filled-in note in the chat and say it's unsaved.

Here's an example. In your own note, include links to the chats and files you used. Leave gaps where you couldn't verify who has the work.

| Question | Friday's invitation |
| --- | --- |
| Where do I ask next time? | In the concert planning chat. Bring the checked draft and the answer back here. |
| Who can edit what? | The invitations chat edits the draft. The calendar chat edits the event file. |
| What changed? | Friday moved from the auditorium to the gym. Saturday stays put. |
| What did we check? | Friday's draft says "Gym." The attached event still says "Auditorium." |
| What happens next? | Check whether an old email is scheduled. Fix Friday's event file and open it from the revised draft. |
| What's waiting on me? | Nothing yet. I asked to see the corrected invitation before anyone sends it. |

Add a few lines for the next chat.

> Start here. Answer what you can already verify. Look up a request before adding it again. Ask the agent doing the work for the missing part. If I change something, check who got the correction and which scheduled jobs still use the old plan. Check what comes back, update this note and answer me here.

## See if it works

Pick one open request the agent has permission to work on. Check anything about to go wrong first, like an old invitation due to go out. Then fix what keeps you from using the result. A prettier invitation can wait while the directions are wrong.

Find who's already on the job before starting another copy. Give each shared file one editor. Here's what the planning chat could ask the calendar agent.

> Open the event attached to the latest Friday draft. Which building does it list? You may correct the local Friday file using the venue change in the planning chat. Leave Saturday alone. Send nothing. Return the file and tell me what you saw when you reopened it.

The planning chat should confirm the correction arrived, get the revised draft from the invitations chat and open the attachment from that draft. If the reply goes missing, [trace where it went](handoffs.md) before asking again.

A useful answer might read like this.

> I opened the event from the revised Friday invitation. It says "Gym." Saturday still says "Auditorium." Here's the draft for you to check. I couldn't see scheduled emails, so I don't know whether the old one is still set to go out.

Finally, can a fresh chat tell from the private note which concert moved and what it can do next? If there's no open request or correction, say so. If chats can't pass work to each other, rehearse a past correction on a private copy and label what remains untested. Keep real recipients and scheduled jobs out of the rehearsal. A saved note won't keep an agent running after the chat ends.
