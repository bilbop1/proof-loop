# Proof Loop

I got tired of being the only one who remembered what I told the other chat.

I had one chat working on a video, another fixing my recording setup, and a third helping me plan the next thing. Every time I switched tabs, I had to explain what the other two had figured out. Half the time I forgot something.

So I started asking one chat to go back through the others and figure out what I was actually trying to get done. Then I gave it a second job. **Find the best example of the thing we're making and try to beat it.**

This is the collection of prompts I wish I'd had when I started.

## Try this in the chat you use most

Paste the block in the chat where you work. If it can't see your other chats, add the relevant parts underneath. Take out personal details first.

```text
Read https://github.com/bilbop1/proof-loop/blob/main/SKILL.md and use it.

Look back through the last two weeks of work I've shared with you.
What keeps coming up that we still haven't solved?
What would still disappoint me if you did exactly what I asked last time?

Pick up the work from here. Give separate parts to other agents
when they can help. Keep track of who owes me what.

Take the result that matters most and put it up against the best
real example you can find. Let someone who didn't make ours
compare them without knowing which is which. Fix what loses.
Show me what changed and where the other one is still better.

If you can't read something or bring in a second opinion, tell me.
Use what you have and leave a note I can carry into the next chat.
```

Here's a quick way to try it. One chat planned a Friday concert in the auditorium. In another, the concert moved to the gym. Your invitation says Gym, but where does **Add to calendar** send your guests? Ask your assistant to check both.

If the chat can't open links, [download the whole folder](https://github.com/bilbop1/proof-loop/archive/refs/heads/main.zip) and give it to your assistant. Keep your conversations private.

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
