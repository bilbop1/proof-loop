# Yield factory

Use this when a project makes the same kind of thing over and over: videos, game levels, landing pages, data reports, outreach drafts. It covers how to set up the line, and how to stop and rebuild it when most attempts fail.

The number to watch is **first-attempt yield**: of everything you started, how much cleared the final bar without a retry. Count every start, including crashes, bad plans and missing evidence. A line that needs four tries per keeper will hide that fact if you only count finished pieces.

The rules came out of one long pipeline that went wrong. The [case study](case-study-reward-hacking.md) has the numbers and says which parts are still unproven. Treat the thresholds here as starting points and set your own before you see results.

## The line, in order

| Step | Question it answers | Stops |
| --- | --- | --- |
| 1. Recipe gate | Is this based on something real that worked? | Generic ideas |
| 2. Structure check | Is it actually different from the last ones? | Renamed clones |
| 3. Pre-flight X-ray | Is anything mechanically broken? | Defects a script can find |
| 4. Expensive work | The full render, build or run | |
| 5. Blind judging | Is it better than the best real rival? | Work that is clean but weak |
| 6. Yield counter | Is the line itself healthy? | Endless patching |

Steps 1 to 3 run locally and cost close to nothing. Most failures should die there.

## 1. Ground every piece in a real recipe

Left alone, a model writes the average of everything it has read. So each piece starts from a named competitor result that you have checked did well, and the plan does not compile without it.

Require these fields and reject placeholders such as "TBD":

- **Source:** the exact rival piece, with where and when its result was checked.
- **Borrowed mechanics:** what it does that works, specific enough to build.
- **Upgrades:** what yours does clearly better. Aim for a 10x difference a stranger would notice. A list of small polish items does not count.

Borrow the mechanics, never the assets or the wording. A recipe proves the idea worked once for someone else. It does not prove yours will. [competitor_parity.py](../scripts/competitor_parity.py) checks a related set of fields for creative releases.

## 2. Compute variety from structure

Never let the author's label decide whether two pieces are different. The author, human or agent, is the one being checked.

1. Build a fingerprint from the compiled plan or the recorded behavior: what starts the event, who touches whom, in what order, and what follows.
2. Leave out names, colors, small timing shifts and anything else that changes without changing the piece.
3. Cap how many pieces may share one fingerprint.
4. Test it with fakes. A renamed copy and a copy shifted by one frame must match the original. Pieces you know are different must not.
5. If the cause can't be determined, hold the piece. Don't guess.

The same idea works elsewhere. For a landing page, compare the section order and the argument. For a test suite, compare which behavior each test can catch.

## 3. X-ray before you spend

Anything a script can detect should be caught before an expensive run or a judge call.

| Check | Example |
| --- | --- |
| Assets | Missing, substituted or deleted parts |
| Geometry | Clipping, blocked views, objects through the camera |
| Every frame at the native frame rate | A flash that lasts a fraction of a second |
| Exposure and grade | Clamped whites, brightness pumping |
| Audio and timing | Silent channels, sound that lands late, cuts with no spare samples |

Rules that keep the X-ray honest:

- **Three answers.** `PASS`, `BLOCK` or `UNKNOWN`. Missing evidence is `UNKNOWN`, and `UNKNOWN` stops the line. Never fill a gap with a default.
- **Prove it can fail.** Run it on archived broken pieces and on injected faults.
- **Prove it leaves good work alone.** Run it on your past winners and on real rivals. If it blocks them, it is measuring the wrong thing.
- **Separate defects from taste.** Hard-block only what is broken in any context. Log proxy numbers such as distance or loudness shape, and let blind judges decide. Stacked taste vetoes multiply: twelve that each pass 90% of good work pass about 28% of it ([Attention OS](attention-os.md#3-block-defects-log-taste)).
- **Don't sample.** A judge that sees two frames a second can't clear a defect that lasts a third of one.

## 4. Pull the cord when yield drops

Track first-attempt yield over a rolling window, for example the last 12 starts. When it falls below one in three (33%), stop starting new pieces. Patching one piece at a time feels like progress, and it buries the cause.

Also stop when one-off scripts are piling up outside the main repo, or when the same defect keeps reaching the expensive step.

1. **Isolate the machine.** Freeze production. Hash the old scripts and outputs so nobody can quietly change the evidence.
2. **Autopsy, read-only.** Count every attempt, where it died and what it cost. List what worked too, so the rebuild keeps it. No fixes yet.
3. **Blind two-model debate.** Two independent frontier models each design the replacement from the same autopsy, without seeing the other's answer.
4. **Cross-examine against the code.** Each attacks the other's design and cites files and measurements. Drop any claim that can't be traced, including claims in the autopsy.
5. **Rebuild small, in isolation.** Each part must name a past failure it would have stopped. If it can't, it waits.
6. **Replay the archive.** Known defects get blocked. Known winners do not.
7. **Run a sealed benchmark** before production restarts.

### The sealed benchmark

Offline replay shows the new line would have caught old mistakes. Only new work shows that it makes better things.

- Pick six new, varied cases. Freeze the code, inputs, rivals, judge prompts and pass marks, with someone who built none of them holding the hashes.
- One attempt each. Crashes, missing files, split votes and failed controls all use up the attempt. No dry runs, reseeding, swaps, re-votes or waivers.
- **Yield bar:** at least 5 of 6 win on the first attempt. Four of six is 66.67%, which misses a 67% target.
- **Quality bar, separate and mandatory:** the pieces are distinct to cold viewers and at least as good as your previous best. High yield with dull or repeated work is a fail.
- **Zero known defects** reach the expensive step.

Six cases is a small sample. A line whose true rate is 67% would reach 5 of 6 only about 36% of the time, and a 5 of 6 result still leaves a 95% interval of roughly 44% to 97%. Report the count and the interval. Don't call it a proven rate.

## 5. Settle taste with footage, not arguments

When two designs disagree about format, camera, layout or tone, more prose won't settle it. Make both versions from the same source, change one thing, and judge the real outputs blind.

- Show both orders (`A/B` and `B/A`) to judges who made neither. A result that flips with the order is not a win.
- Allow "both fail".
- Prove the judges can perceive what they are scoring. If sound matters, include a copy with the key sound removed and a copy with it delayed.
- Write down what result would change your mind before you look.

See [comparisons](comparisons.md) for the full method. Blind model judges are a filter. Real people using or watching the thing are the final test. Once something ships, the [Attention OS](attention-os.md#5-ship-then-let-viewers-grade-your-checks) turns their numbers into changes to your gates.

## Start a new project with this

```text
Set this project up as a yield factory using references/yield-factory.md.

Before making anything, find the strongest real competitor results and write
one recipe card for each piece: source, borrowed mechanics, upgrades. Tell me
which mechanical checks can run before the expensive step, and prove each one
fails on a broken example and passes on a good one.

Work out what makes two pieces the same from their structure, never from
their labels. Count every attempt. If fewer than one in three of the last 12
clear the final bar first time, stop, show me the autopsy and rebuild the
line before making more.
```

One piece is not a factory. For a single deliverable, use the recipe gate, the X-ray and one blind comparison, and skip the rest.
