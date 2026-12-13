# Who came up with what

One person says aim higher. Somebody else turns that into a question you can paste. A third person tries it on a real project and finds where it breaks. You want all three in your feed.

These links come from a saved reading session. Where a writer credited somebody, the link shows it. Otherwise two people may just have been chewing on the same problem. The experiments are suggestions, not results.

## "What would I ask if I aimed higher?"

[Dmitry Lyalin](https://x.com/LyalinDotCom/status/2126141233651487050) questioned how small people's AI asks are. [Alex Finn quoted him](https://x.com/AlexFinn/status/2126158673659470254) and had the model find a bigger question from what it already knew about the person. Finn had [pulled this kind of flip before](https://x.com/AlexFinn/status/2106821555657560484).

> Take the last five things I asked you to fix. What am I spending my day doing because those five don't work together? Could you kill that whole job?

If the answer is "build a dashboard," ask which daily chore disappears the first morning you open it.

## "I know what feels off. What's it called?"

[Poteto](https://x.com/poteto/status/2128224903812006072) tied vocabulary to what people can even think to ask for. [Ziwen](https://x.com/ziwenxu_/status/2129076297951322265) made it useful for game designers. [More of Ziwen's reading list](https://x.com/ziwenxu_/status/2129685285675917703).

> Give me three pro terms for what I'm describing. Explain what I'd see or hear in this scene. Make the smallest version of one, then remove it. Can somebody tell what changed?

For video, try a **J-cut**: hear the next scene a beat before you see it. If people look at the right spot sooner, keep it. If it just sounds like a random extra noise, try a different cue.

## "I keep adding instructions and it keeps happening"

[Poteto's complaint](https://x.com/poteto/status/2128593148456898836) led to [an audit prompt](https://x.com/poteto/status/2128595523787431957). [Vox later floated a similar idea](https://x.com/Voxyz_ai/status/2131373441362067825). Nothing here says one copied the other.

> Find the last three times I corrected the same mistake. Which one could a tool catch right when it happens? Put the check there. See whether a new chat avoids the old mistake with fewer instructions.

Say every episode's voice settings keep reverting. Put a check in the render step that compares the voice ID with the project file and fails loudly. Then try a project that really does use two voices on purpose. A blanket "one voice only" rule would break a perfectly good episode.

## "What if we asked for something ridiculous?"

[Poteto's stretch requests](https://x.com/poteto/status/2126754224843473374) get better next to [the follow-up about evidence](https://x.com/poteto/status/2127183911050690606) and [a later post about building competing versions](https://x.com/poteto/status/2131783153215766591).

> How could we cut a day of work down to an hour? Which step would have to vanish completely? Have another agent keep that step and cut a different one. Give both the same hard example. Count the time I spend correcting them too.

Asking for five wildly different versions can get you five near-identical ones. Give each worker something different to question before anybody sees the others.

## "The model just got worse"

A video team [posted disappointment](https://x.com/noahmorris/status/2131671141794382286), [described the longer edit it tested](https://x.com/noahmorris/status/2131700243335176193), then [changed its mind](https://x.com/noahmorris/status/2131823775994060990). The author also [admitted the example was cherry-picked](https://x.com/noahmorris/status/2131825229681070248) and [talked through setup changes](https://x.com/noahmorris/status/2131825903944839377).

> What actually reached each reviewer? List the seconds of motion, sound and instructions they got. Give them the same hard clip. If the verdict changes, tell me what we still can't separate.

A highlight from a different edit can't settle a comparison. Find the original failure and show it again.

## "The chat remembered the number but forgot why it mattered"

[Theo's take on long conversations](https://x.com/theo/status/2131135651471057027) and [a report of lost detail](https://x.com/Dhavalx96/status/2131686901195358503) point different ways. [One small experiment](https://x.com/qinfenshuo/status/2131307453077925920) separated remembering an ID from remembering the reason behind it. [Its scoring notes](https://x.com/qinfenshuo/status/2131307550759100516) are a good start.

> Give a fresh chat two projects that both say "Friday." One's a deadline, the other's the earliest day we're allowed to start. Let it find the original corrections. Which project can move today? Show me the sentence that decided it.

## "Should I split this up?"

[Phil Schmid](https://x.com/_philschmid/status/2127436989637251123) lays out separate workers plus verification. [A counterexample](https://x.com/Torerone/status/2131388549685502412) argues one agent can do better. [Vox](https://x.com/Voxyz_ai/status/2123823693046616146) points at which settings the helpers actually inherit.

> Do the same job once with a single lead and once split across specialists. Count the time spent explaining the task, sorting out contradictions and redoing work. Which version leaves me with fewer decisions?

Try one job with truly independent parts and one where the same person needs to hear the whole conversation. Keep whatever works for that kind of job.

## "It worked all night. What did I get?"

[A disappointing night](https://x.com/enrico_bachmann/status/2131382771884982541), [a proposed stopping point](https://x.com/ali_ilhami/status/2131466066404446514) and [an expensive visual iteration](https://x.com/AureusGSG/status/2131756915205996545) are all anecdotes. Together they suggest a cheap test.

> Show me the strongest result from before I went to sleep and the strongest one from this morning, in random order. What got better? What got worse? What did you try that you now know to skip?

Keep the before version even if the morning one loses. You paid to learn which way not to go.

## "The button said sent. Did it land?"

[Claude's developer account](https://x.com/ClaudeDevs/status/2130763924232679832) separates work in progress from the returned result. [One example of matching attempts](https://x.com/sathya_ui_dev/status/2131541978156540377) and [another on checking the destination](https://x.com/ZubairThinksAI/status/2131771342223716765) suggest this drill.

> Use a practice inbox. Let a test email arrive, then hide the confirmation. Try to recover the original delivery without sending a second one. Change one word. Can you still tell which version arrived?

Never rehearse with a real recipient. [More on recovering lost work](../references/handoffs.md).
