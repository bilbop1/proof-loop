# The posts that actually got sent around

These are **23 posts** people (mostly me) dropped into chats between Nov 22 and Dec 12, 2026, pulled from every workspace we could reach. A repost counts once. Each one has a link, a prompt you can paste and the way it breaks.

**Source key.** *Text* means we had the post text or a real excerpt. *Report* means an earlier reader summarized it or followed the link. *Question* means the post itself was unreachable, so we kept what the person sharing it wanted to figure out. The prompts are new writing. No private messages or screenshots of other people's stuff ride along.

Jump to [recovering intent](#recovering-intent), [understanding systems](#understanding-systems), [directing a scene](#directing-a-scene) or [finding a customer](#finding-a-customer). There's also [the 72-post screen](screen.md) and [who came up with what](lineage.md).

## Recovering intent

### 01 · Read the corrections across conversations
[Gabriel, short version](https://x.com/gabriel1/status/2128869258134274319) · Text

> Find the first request, the last time I pushed back and the place I said what I'd do with the result. What outcome explains all three? Which earlier answer looked helpful but made me ask again?

I asked twice for a five-sentence story. It was really about how I stopped running between projects. A list of everything the projects shipped missed it both times. Asking for a filename doesn't need any of this.

### 02 · Question the project you inherited
[Gabriel, expanded prompt](https://x.com/gabriel1/status/2130749150522114306) · Text

> Read the original evidence, with recent corrections weighted heavily. Sketch the smallest system you'd build today for this purpose and put it next to the current one. For each big difference, find the constraint that once justified it and check whether it's still real. Prove one difference on a hard case.

If two databases disagree about who owns a task, a routing dashboard just adds a third opinion. Try one source of truth and prove a correction actually reaches the worker. Keep the weird old exception until you know what breaks without it.

### 03 · Ask what question your habits keep you from asking
[Alex Finn](https://x.com/AlexFinn/status/2126158673659470254) · Report · [quoted starting point](https://x.com/LyalinDotCom/status/2126141233651487050)

> Given what I keep doing by hand, what bigger question am I dodging? Give me one small answer I can use today and a different answer that kills the recurring job. Tell me what would make the big answer a bad bet.

A faster status recap saves a minute. A lead that actually reports back kills the daily recap request. Count how often you're still the messenger.

### 04 · Make a good result survive you going to sleep
[Alex Finn](https://x.com/AlexFinn/status/2126798685396963513) · Text

> Trace a task that made real progress yesterday. If I vanished after the first decision, where would it stall? Leave exactly the input, the next allowed experiment and the proof of success it'd need to get past that point. Rehearse it with a fresh worker.

A task scheduled for tomorrow can fire into a busy session and just sit there. Look for its first real action. A reminder only makes sense when the next move is truly yours.

### 05 · Give weird alternatives room to exist
[Vadim Strizheus](https://x.com/VadimStrizheus/status/2128754956672831701) · Text

> Pretend we can afford a much bolder design. One worker removes a dependency, another removes a whole step, a third defends the current path with evidence. Which option changes the actual outcome enough to be worth it?

"Unlimited" is great while brainstorming. The experiment still eats real memory and time. If all three need to write the same file, split the analysis and keep one writer.

### 06 · Spot a factory that feeds itself
[Poteto](https://x.com/poteto/status/2131281895103385616) · Report of a satirical diagram

> Start with the oldest complaint nobody's fixed. Walk forward through every coordinator, reviewer and report it spawned. Point at the first event that made the complaint less true. Which steps could vanish next time?

Use your own team's embarrassing example. A new status agent that reports a stuck render faster still leaves the render stuck.

### 07 · A wild prediction is a hypothesis
[Long-range prediction](https://x.com/realbilbop/status/2126693979986997648) · Text

> Assume the dramatic forecast is wrong. Which small experiment is still worth running? Now assume it's right. What can we rehearse cheaply before it's normal?

Try recovering one forgotten decision after a context reset. Doing it reliably supports that one recovery trick. It says nothing about when self-improving systems show up.

### 08 · Turn a pile of talks into one decision
[Seven-talk recommendation](https://x.com/pundiranusha/status/2126684742334787919) · Report

> Before summarizing, name a decision I keep putting off. Pull the smallest idea from each source that could change it. Where do the speakers disagree? What would I actually do differently tomorrow?

An earlier reader turned this into a short book. That proves the book exists. Check the talk itself before quoting a speaker.

## Understanding systems

### 09 · Find the shortest path to a contradiction
[Vox](https://x.com/Voxyz_ai/status/2128897126658670959) · Text

> Name the states a job can be in, who can move it between them and one outcome that must never happen. Search event orders including retries, restarts and revoked approvals. Bring back the shortest sequence that breaks the rule and make it a regression test.

Try "approved, queued, withdrawn, worker restarts." A fresh process has to check the current decision. A small search only covers the states you modeled, so missing transitions still bite.

### 10 · Compress without losing a behavior
[Yukang Chen](https://x.com/yukangchen_/status/2130256369165185296) · Report

> If this code had to cost half as much to read, what would you collapse? First have an independent worker freeze the odd inputs, error messages, side effects and public callers. Try the short version in isolation. Show me the first behavior it lost, if any.

A version that skips old file formats looks gorgeous right up until restore day. Hand the challenger an old file the author has never seen.

### 11 · Take a ridiculous speed request literally, once
[1337isnot1337](https://x.com/1337isnot1337/status/2131752431423996110) · Report

> What would have to disappear for this whole job to get 100 times faster? Measure where the time goes before touching anything. Try deleting a round trip before optimizing what's inside it. Time the whole command on identical inputs, and race the unchanged code against itself too.

A history scan spent most of its time launching Git over and over, and an early rewrite cut that. A separate unchanged-code control then showed a fake 15.7% gain. [Here's that comparison.](../references/comparisons.md#the-day-identical-code-beat-itself) The post gave us the challenge, not the numbers.

### 12 · Diagnose before you change anything
[Ethan](https://x.com/ethan11O1/status/2130361781084369282) · Report

> Rebuild the failure window from independent traces. What did the user see? Which counters or logs changed at the same moment? Pick the least disruptive observation that splits the two likeliest causes.

A healthy machine at noon can't disprove a problem during last night's backup. Permission to read logs isn't permission to fix things.

## Directing a scene

### 13 · Find the technical word for the feeling
[Ziwen](https://x.com/ziwenxu_/status/2129076297951322265) · Text · [credits Poteto](https://x.com/poteto/status/2128224903812006072)

> When I say the action feels late, give me three specific mechanisms that could cause it. Define each in normal words and make one prediction I can check. Change only the one we can test most clearly.

A jump that ignores a slightly early press needs input buffering. A jump that ignores a press just after the ledge needs coyote time. A hit that feels weightless might need a tiny freeze on contact. A glossary earns its keep when the fixes are different.

### 14 · Steal the direction hiding in a gorgeous demo
[Finn Ardley linking an animation article](https://x.com/finnardley/status/2126390431734960626) · Text of linked material

> Read the prompts next to the outputs. Which instructions control staging, timing, lens and what survives a cut? Pull one technique into a totally different scene. Move the camera after the first success and see what falls apart.

A demo can teach you a transition without proving the whole workflow carries over. Check what stays editable and what one revised shot costs.

### 15 · Ask what a public render actually proves
[Derek Nee](https://x.com/DerekNee/status/2131590661862478314) · Text of the shared caption

> Split the claim into what's visible in the output and what needs the source. What would tell a live renderer apart from a baked sequence? Can a fresh machine move the camera and get a new view of an original scene?

A beautiful clip can't tell you the renderer or how long it took. Park the question until there's a project you can reproduce, and use original art for the test.

### 16 · Try a new perception aid without poisoning the jury
[JackWoth98](https://x.com/JackWoth98/status/2130686513868321007) · Question only

> Could a transformed still help a reviewer notice a defect in the original? Plant two known defects and one clean control. Give separate reviewers the original, the transformed view or both. Count invented defects and misses. Every positive finding has to point back to the original.

The sender wanted to feed generated images to a blind council. The post was unreachable. A filter that invents a gap between fingers makes the reviewer confidently wrong.

### 17 · Find the camera move that breaks the illusion
[Ege](https://x.com/egeozin/status/2130446706093543452) · Report

> Before calling a scene walkable, slide the camera sideways past a foreground edge and check which newly visible surfaces actually exist. If the real use only needs one fixed angle, how much work does a layered view save?

A relit room can be perfect for a fixed wall display. A hole behind the chair kills it for a walkthrough.

### 18 · Measure editability by the second request
[Ben Cobley](https://x.com/cobley_ben/status/2130371720196321429) · Report

> Ask for the graphic. Then replace the longest line of text, move one object and change its shadow. Can the next person do all three without regenerating the image or breaking the reflections?

Open the document tree. One flattened picture inside an SVG wrapper gives the editor almost nothing.

### 19 · Ask what can move on its own
[abspawnd](https://x.com/abspawnd/status/2126651661733278193) · Report

> Pick the object we'll have to move later. Check its edges, its underside and the surface behind it. Move it. Which parts of the reconstruction tag along wrong?

In a room scan, judge the chair separately from the floor. How many reference photos worked somewhere else tells you little about usable geometry here.

### 20 · Reverse-engineer the choice of moment
[Schlayerr](https://x.com/Schlayerr/status/2129375329424929257) · Report from a saved reference study

> What does the viewer believe right before the turn? What single visible cue flips it? Write down when that cue lands and what follows. Make an original version in a different setting and see if a cold viewer can still explain the turn.

Good for informing a short without copying a scene, or treating one popular reference as proof the audience wants it.

### 21 · Compare tools on an annoying revision
[caesarscales](https://x.com/caesarscales/status/2125199782557991411) · Question and prior tool comparison

> Give the shiny demo and our current workflow the same annoying revision: change the narrator's timing after the cut is built. Which one keeps sync, editable layers and export settings? Keep the smallest part worth taking.

Two tools that look alike prove nothing about shared code or who made what.

## Finding a customer

### 22 · Turn the pitch into a reason to reply
[Sumit](https://x.com/Sumitboy_007/status/2124504618084553046) · Report

> Before drafting, find one true detail about this person that changes what we'd offer. What can we show them in one click? What's the smallest useful reply they could give? Delete any line that would work unchanged on a hundred strangers.

Draft privately. Compare real replies only once a real campaign is approved. A draft, a sent email and an offer are three different events.

### 23 · Separate being seen from being picked
[spreadjam](https://x.com/spreadjam/status/2126441489412808894) · Report

> For the same real customer question, track whether the source was reachable, cited, recommended and acted on. Find the first missing step. Would changing the copy, the access or the actual offer fix that step?

More citations can come with fewer recommendations. Keep a negative example and a result from outside your favorite search engine.

---

**What this doesn't cover.** It's a bounded pull of direct links, including four from a second machine. Links sent as screenshots, deleted history, locked accounts and older chats can be missing. The separate screen measures whether reviewers saw something they could act on in a snippet. Neither one measures real-world results.
