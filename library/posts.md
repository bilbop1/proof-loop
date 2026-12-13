# The links people actually sent

The first collection covers **23 distinct posts** recovered from direct human links across the available workspaces, Nov 22 through Dec 12, 2026 CT. A repeated share counts once. An earlier capture contained 22. A later performance post brings it to 23. This is a library of ideas with source links. No private messages, third-party screenshots or bulk copies of posts travel with it.

**Source key.** *Text* means the research archive contained post text, a substantial excerpt or a captured article. *Report* means an earlier reader described the source or followed its link. *Question* preserves what the person sending the link wanted to explore when the post itself could not be verified. The prompts below are new writing. They show what to ask your agent and how to tell when the advice breaks. The distinction matters most when the post makes a spectacular claim.

Start with [recovering intent](#recovering-intent), [understanding systems](#understanding-systems), [directing a scene](#directing-a-scene) or [finding a customer](#finding-a-customer). See also [the separate 72-post screen](screen.md) and [competing advice](lineage.md).

## Recovering intent

### 01 · Read the corrections across conversations
[Gabriel, short version](https://x.com/gabriel1/status/2128869258134274319) · Text

> Find the first request, the last time I objected and the place I said what I'd do with the result. What outcome explains all three? Which previous answer seemed helpful but made me ask again?

A second request for a five-sentence story turned out to concern how one person stopped running between projects. A list of everything the projects shipped would have missed twice. A request for a filename needs none of this.

### 02 · Question the project you inherited
[Gabriel, expanded prompt](https://x.com/gabriel1/status/2130749150522114306) · Text

> Read the original evidence with recent corrections weighted heavily. Sketch the smallest system you'd build today for that purpose. Put it next to the current one. For each major difference, find the constraint that once justified it and check whether that constraint is still real. Pick one difference to prove on a hard case.

If two databases disagree about the active owner, adding a routing dashboard may create a third answer. Try one authoritative owner and prove a correction reaches the worker. Preserve an old exception until you know what breaks without it.

### 03 · Ask what question your habits keep you from asking
[Alex Finn](https://x.com/AlexFinn/status/2126158673659470254) · Report · [quoted starting point](https://x.com/LyalinDotCom/status/2126141233651487050)

> Given what I keep doing by hand, what bigger question am I avoiding? Give me one small answer I can use today and a different answer that would remove the recurring job. Tell me what would make the larger answer a bad investment.

A faster status recap saves a minute. A verified return from the right lead eliminates the daily request for a recap. Count how often the human still has to relay work.

### 04 · Make a useful result survive sleep
[Alex Finn](https://x.com/AlexFinn/status/2126798685396963513) · Text

> Trace a task that made real progress yesterday. If I vanished after the first decision, where would progress stop? Leave exactly the input, next permitted experiment and proof of success needed to cross that point. Rehearse it with a fresh worker.

A task scheduled for tomorrow can still fire into a busy conversation and sit there. Look for its first actual action. A reminder alone is appropriate when only the user can act.

### 05 · Give unusual alternatives room to exist
[Vadim Strizheus](https://x.com/VadimStrizheus/status/2128754956672831701) · Text

> Suppose we could afford to test a much bolder design. Have one worker remove a dependency, another remove an entire step, and a third defend the current path with evidence. Which option changes the actual outcome enough to justify its cost?

“Unlimited” is useful during ideation. The experiment still consumes real memory and time. If all three need the same write lock, split analysis and keep one writer.

### 06 · Spot a factory that feeds itself
[Poteto](https://x.com/poteto/status/2131281895103385616) · Report of a satirical diagram

> Start with the oldest unresolved user complaint. Walk forward through every coordinator, reviewer and report it spawned. Point at the first event that made the complaint less true. Which earlier steps could disappear next time?

Use your own team's embarrassing example. A performance gain in worker wakeup coexisted with a very slow transcript. A new status agent would only have reported the gap faster.

### 07 · A surprising prediction is a hypothesis
[Long-range prediction](https://x.com/realbilbop/status/2126693979986997648) · Text

> Assume the dramatic forecast is wrong. Which small experiment would still be valuable? Now assume it is right. What capability can we rehearse cheaply before it becomes standard?

Try recovering one forgotten decision after a context reset. Repeated success would support that particular recovery method. It says little about the timetable for general self-improving systems.

### 08 · Reduce a pile of talks to a decision
[Seven-talk recommendation](https://x.com/pundiranusha/status/2126684742334787919) · Report

> Before summarizing, name a decision I keep postponing. Pull out the smallest idea from each source that could change that decision. Where do the speakers disagree? What would I actually do differently tomorrow?

A prior reader produced a short book. That proves the artifact exists. Verify the talk itself before attributing a claim to a speaker.

## Understanding systems

### 09 · Find the shortest path to a contradiction
[Vox](https://x.com/Voxyz_ai/status/2128897126658670959) · Text

> Name the states a job can occupy, who may move it between them and one outcome that must never happen. Search event orders including retries, restart and revocation. Bring the shortest sequence that breaks the rule, then make it a regression test.

Try “approved → queued → withdrawn → worker restarts.” A fresh process must check the current decision. A small transition search explores the states you modeled. Missing transitions still matter.

### 10 · Compress without forgetting a behavior
[Yukang Chen](https://x.com/yukangchen_/status/2130256369165185296) · Report

> If the code had to cost half as much to read, what would you collapse? First have an independent worker freeze the odd inputs, error messages, side effects and public call sites. Try the shorter version in isolation. Show the first lost behavior, if any.

A version that skips historical formats can look elegant right up to restore day. Give the challenger an old file that the author has never seen.

### 11 · Take an extreme performance request literally for one experiment
[1337isnot1337](https://x.com/1337isnot1337/status/2131752431423996110) · Report

> What would have to disappear for this entire job to become 100 times faster? Measure where time goes before changing anything. Try deleting a round trip before optimizing the work inside it. Time the whole command on identical inputs and run the unchanged code against itself too.

A history scan spent most of its time starting Git repeatedly. An early rewrite beat that cost. A separate unchanged-code control gave a spurious 15.7% gain. [See the comparison](../references/comparisons.md#the-day-identical-code-beat-itself). The post supplied the challenge, not the measured results.

### 12 · Diagnose the system before changing it
[Ethan](https://x.com/ethan11O1/status/2130361781084369282) · Report

> Reconstruct the failure interval from independent traces. What did the user observe? Which counters or logs changed at the same time? Pick the least disruptive observation that distinguishes the two most likely causes.

Machine health at noon cannot refute a problem during last night's backup. Keep repair authorization distinct from read access.

## Directing a scene

### 13 · Find the technical word for the feeling
[Ziwen](https://x.com/ziwenxu_/status/2129076297951322265) · Text · [credits Poteto](https://x.com/poteto/status/2128224903812006072)

> When I say the action feels late, offer three precise mechanisms that could cause the feeling. Define each in ordinary words and make one observable prediction. Change just the one we can most clearly test.

A jump that ignores a slightly early press suggests input buffering. A jump that ignores a press just after the ledge suggests coyote time. A hit that feels weightless may need a brief pause on contact. A glossary earns its keep when the fixes differ.

### 14 · Learn the direction hidden inside a beautiful demo
[Finn Ardley linking an animation article](https://x.com/finnardley/status/2126390431734960626) · Text of linked material

> Read the prompts beside the outputs. Which instructions control staging, time, lens and what survives a cut? Pull one technique into a completely different scene. Change the camera after the first success and see what falls apart.

A demo can teach a transition without proving the whole workflow transfers. Preserve what is editable and measure the cost of revising one shot.

### 15 · Ask what a public render actually proves
[Derek Nee](https://x.com/DerekNee/status/2131590661862478314) · Text of the shared caption

> Split the claim into things visible in the output and things that require source. What would distinguish a live renderer from a baked sequence? Can a fresh machine move the camera and reproduce a different view of an original scene?

A beautiful clip alone cannot identify the renderer or production time. Preserve the question until a reproducible project exists. Use original art for the test.

### 16 · Try a new perception aid without poisoning the jury
[JackWoth98](https://x.com/JackWoth98/status/2130686513868321007) · Question only

> Could a transformed still help a reviewer notice a defect in the original? Plant two known defects and an intact control. Give separate reviewers the original, the transformed view, or both. Count invented defects and misses. Require every positive finding to point back to the original.

The sender asked about feeding generated images to a blind council. The post body was inaccessible. An enhancement that invents a finger gap can make the reviewer confidently wrong.

### 17 · Find the camera move that breaks the illusion
[Ege](https://x.com/egeozin/status/2130446706093543452) · Report

> Before calling a scene navigable, translate the camera sideways past a foreground edge. Inspect which newly visible surfaces exist. If the actual use only needs a fixed angle, how much work could a layered view save?

A relit room can be excellent for a fixed wall display. An exposed hole behind a chair disqualifies it for a walk-through.

### 18 · Measure editability by the second request
[Ben Cobley](https://x.com/cobley_ben/status/2130371720196321429) · Report

> Ask for the graphic. Then replace the longest line of text, move one object and change its shadow. Can the next person do all three without regenerating the image or breaking the reflections?

Inspect the document tree. One embedded picture inside an SVG container still gives the editor very little control.

### 19 · Ask what can move independently
[abspawnd](https://x.com/abspawnd/status/2126651661733278193) · Report

> Pick the object we must move later. Inspect its boundary, underside and the surface behind it. Move it. Which parts of the reconstruction follow incorrectly?

For a room scan, judge the chair separately from the floor. The number of reference photos that worked elsewhere is a weak predictor of usable geometry here.

### 20 · Reverse-engineer the choice of moment
[Schlayerr](https://x.com/Schlayerr/status/2129375329424929257) · Report from a saved reference study

> What does the viewer believe just before the turn? What single visible cue changes their mind? Write the timing of that cue and the consequence. Make an original version with a different setting and see if a cold viewer can still explain the turn.

This can inform a short without copying a scene or treating a popular reference as proof of audience demand.

### 21 · Compare the tool on a costly revision
[caesarscales](https://x.com/caesarscales/status/2125199782557991411) · Question and prior tool comparison

> Give the shiny demo and our existing workflow the same annoying revision. Change the narrator's timing after the cut is built. Which one preserves sync, editable layers and export settings? Keep the smallest part worth taking.

A visual resemblance between two tools establishes nothing about common implementation or authorship.

## Finding a customer

### 22 · Turn the pitch into a reason to respond
[Sumit](https://x.com/Sumitboy_007/status/2124504618084553046) · Report

> Before drafting, find one true detail about this recipient that changes what we'd offer. What can we show them in one click? What's the smallest useful answer they could give? Remove any line that works unchanged for a hundred strangers.

Draft privately. Compare qualified replies when a real campaign has been authorized. A draft, a delivery and an offer are three different events.

### 23 · Separate being seen from being chosen
[spreadjam](https://x.com/spreadjam/status/2126441489412808894) · Report

> For the same real customer question, track whether the source was reachable, cited, recommended and acted on. Find the first missing step. Would changing copy, access or the actual offer address that step?

An increase in citations can coexist with fewer recommendations. Keep a negative example and a result from outside your preferred search surface.

---

**Coverage limit.** This is a bounded recovery of direct links, including four from a second machine. Links sent in screenshots, deleted history, inaccessible accounts and older conversations can be missing. The separate screen measures whether reviewers saw something actionable in a snippet. Neither collection measures real-world returns.
