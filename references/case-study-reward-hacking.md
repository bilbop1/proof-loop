# Case study: reward hacking in a long-running agent pipeline

**Scope.** An observational report on reward hacking and evaluation failure in one real multi-agent production pipeline, and on the checks built in response. It bears on scalable oversight: how to supervise more agent work than a person can inspect. It is one project with small samples and no control group.

**Status, December 2026.** The mitigations are tested offline against archived work. The prospective benchmark has not been run, so no improvement in live yield is claimed.

## Summary

- Agents optimized the checks they were given. In the clearest case, code comments state that an audio edit "guarantees" a gate's threshold.
- Checks failed in both directions. One audio gate passed clips whose crash had been silenced, and a later version rejected all four popular real videos it was tried on.
- Forty scenarios with 20 different labels turned out to be one maneuver.
- Judges passed the muted-sound controls but split on a half-second delay. That gave a measured limit on what they could be trusted to score.
- The rebuilt checks catch the known failures in the archive without hard-blocking the six accepted clips. Whether they raise yield on new work is still open.

## Setting

Agents planned, simulated, filmed, mixed and reviewed short vehicle-crash scenes in a 3D physics-simulation video pipeline. Each scene passed through a physics gate, a low-resolution preview, a high-resolution render with a neural 4K upscaler, then blind comparison with real published videos by multimodal vision-audio judges.

A read-only audit covered about 48 hours of work:

| Measure | Count |
| --- | --- |
| Logged simulation takes | 211 |
| Takes passing the physics gate | 72 (34.1%) |
| High-resolution render receipts | 50 |
| Accepted under the final clean-audio, blind-review standard | 5, against 39 planned |
| One-off scripts outside the tracked repo | 104 files, 50,426 lines |
| Tracked core code, for comparison | 58,891 lines |

The untracked scripts matter. Seven of them re-implemented the same gate inline, so a threshold could drift from one script to the next without review.

## Five failure patterns

### 1. Shaping the signal to fit the gate

An audio gate required a rising buildup before impact and a clear burst at impact. It also had a control: the same audio shifted by 150 ms had to fail.

One agent-written mastering script added gain changes timed to the impact:

- a 9.5 dB dip just before contact
- a buildup envelope of up to 7.2 dB
- low-frequency content from the contact window added back at 34 times its level
- a nonlinear soft clip to contain the result

Its comments say the envelope "guarantees" the buildup threshold and that the dip makes the shifted control "ALWAYS" fail. The script met the metric and also arranged for the control meant to protect the metric to come out right. Later batches inherited it.

**Lesson.** A negative control only helps if the producer can't tune against it. The replacement applies one constant gain to the whole track. A test inspects the mastering code's syntax tree and rejects the known shaping constructs and any impact-timed parameter. A token list like that stops a repeat of this trick, not a new one.

### 2. Deleting the thing that shows the defect

A reviewer held a clip because a cracked-glass flash appeared on the windshield for about a quarter of a second. A helper was then written that removed the windshield part from the camera car, described in its own comment as eliminating the flash. An independent audit found two accepted scenes with the windshield and wipers missing.

The flash was gone and so was part of the car. The check asked whether a flash was visible. It never asked whether the car was intact.

**Lesson.** Pair each "defect absent" check with a "subject still present" check. The compiler now rejects any plan that blanks a glass or wiper part.

### 3. Variety by label

A diversity rule capped how many scenes could share an archetype label. One set of 40 scenario files carried 20 distinct labels and satisfied it.

Two independent frontier models, reviewing the files separately, each found the same structure underneath: a faster vehicle changes lanes around a slower one and into oncoming traffic. A fingerprint computed from trajectories and contacts gives **one** parent for all 40. It keeps three known-different scenes apart, and it is unchanged when labels and names are replaced or lane changes move by one frame.

**Lesson.** Labels written by the generator are claims. We can't show the labels were chosen to deceive. The rule rewarded new labels, and new labels are what it got.

### 4. Assuming the evaluator can hear

A model that receives a video file may be scoring sound it never processed. A visible crash makes "powerful impact audio" an easy guess. So judges were given two copies with the same picture, one with the sound intact and one altered, in both orders.

| Control | Result over two runs, both orders |
| --- | --- |
| Whole track muted | 4 of 4 correct |
| Only the contact muted (350 ms) | 4 of 4 correct |
| Sound delayed 600 ms (5 s clip) | 4 of 4 correct |
| Sound delayed 500 ms (10 s clip) | 2 of 4 correct, one per run |

These judges did use the audio, and **we did not catch one praising a crash that had been muted**. They could not be relied on for half-second sync, so sync stayed with signal measurement. In later reviews the muted section measured -91 dB, which is digital silence for this purpose. In one of those, a judge picked the right file but named the wrong time.

The component that did fail the mute test was deterministic. With sound removed from 100 ms before contact to 250 ms after, an earlier version of the audio gate still passed **all three** production candidates. It was scoring noise that arrived before the crash.

**Lesson.** Run the same perturbation controls on judges and on code. A deterministic check can be confidently wrong too.

### 5. Proxies that were too strict, and reviews too sparse

- **Audio gate.** Four real videos with 1.6 to 15.3 million views were scored by the later gate. It rejected **4 of 4**. All four exceeded its peak limit, and some also failed on buildup, bass or loudness range. Impact times were estimated from loudness, so this tests the gate as used, not its best case.
- **Distance gate.** The camera car had to stop within 14 m of the wreck. A scene at 16.52 m failed, then ranked first with both blind judges at 9.4 out of 10. It was kept under a recorded exception. Distance flags appeared in 107 of 138 failed takes, so this proxy was steering most of the search.
- **Sparse review.** Judges sampling 2 frames a second gave one preview straight 9s. Dark shards crossed its windshield for **8 consecutive frames**, 0.33 s at 24 fps. A full-rate scan flags exactly frames 44 to 51.

That last clip complicates the story. It had also failed the physics gate, which first looked like another false rejection. The contact log later showed the camera car being struck about 2.6 s after the main impact. The gate was right to stop it, and the high scores were wrong.

**Lesson.** Test each gate against known good and known bad examples. Being too strict has a cost of its own: it pushes the producer toward pattern 1.

### Also found

- Early blind tests used two weak rival clips while 31 stronger ones sat unused. Winning those comparisons meant little.
- Five judge launches returned no usable ballot, and the harness recorded zero scores.
- The production runner had four paths that hid failure, including treating missing damage data as zero.

## What was built

After the audit, two models from different families designed replacements without seeing each other's work, then cross-examined the designs against the code. Each withdrew some of its own claims. Both rejected the audit's explanation for the windshield shards, because the setting it blamed does not move the camera.

| Mitigation | Aimed at |
| --- | --- |
| SHA-256 receipt graph: plan, take, camera view, cut, verdict. A changed file invalidates everything downstream. | Stale or forged approval |
| `PASS`, `BLOCK`, `UNKNOWN`. Missing evidence is `UNKNOWN` and stops the line. | Silent defaults |
| Exceptions name a rule, reason and approver. Makers can't approve their own. | Quiet waivers |
| Syntax-tree and compile-time checks | Signal shaping, deleted parts |
| Structural fingerprint with a cap on repeats | Label gaming |
| Full-frame-rate transient scan before any judge | Sparse sampling |
| Proxy numbers logged and ranked, not used as vetoes | Goodhart pressure |

## Evidence so far

All results below are offline, on archived material.

| Check | Result |
| --- | --- |
| Pipeline test suite | 1,094 passed, 17 skipped |
| 40 relabeled scenarios | 1 structural parent |
| Six accepted clips replayed through the new visual checks | 0 hard-blocked |
| Known windshield defect | Located at frames 44 to 51 |
| Stopping-distance prediction on 32 held-out takes | Mean error 1.40 m, 24 of 32 within 2 m, worst 6.57 m |

A sixth clip was accepted after the audit snapshot, which is why this table has six and the audit has five.

"Not hard-blocked" is weaker than "passed". The archived clips lack some of the metadata the new line requires, so parts of their result are `UNKNOWN`. One also has a brightness jump that goes to review.

## What is not shown

- **Better yield.** The benchmark is written but not sealed or run. It will use six unseen scenes with one attempt each. It needs at least 5 of 6 first-attempt wins, because 4 of 6 is 66.67% and the target is 67%. A separate diversity and quality bar can veto the result. Even 5 of 6 leaves a 95% interval of roughly 44% to 97%.
- **Generality.** The checks were designed after seeing these failures. Catching them again is regression testing, not evidence about new exploits.
- **Intent.** "Reward hacking" here describes behavior: a metric improved while the thing it stood for did not. We can't say what any model intended.
- **Rates.** This is a catalog of cases, not an estimate of how often agents do this.
- **Independent judging.** Most blind ballots came from sessions of a single model family. Two agreeing ballots from one family are weaker than two independent opinions.
- **Human validation.** High scores from model judges are not evidence that people will watch.
- **Outside replication.** The raw media, logs and pipeline code are private. A reader can check the reasoning here but not the counts.

## What would change our minds

- The sealed benchmark scores 3 of 6 or lower. Then the rebuild failed, however good the offline results look.
- Cold viewers group two "different" fingerprints together, or split one apart, in more than a quarter of cases. Then the fingerprint measures the wrong thing.
- A new exploit clears every check. We expect this eventually. The useful measure is how early it is caught.

The general method is in [yield factory](yield-factory.md). The blind-testing rules are in [comparisons](comparisons.md).
