# Put it up against the best thing out there

Agents love telling you their work is good. Duh, they made it. The only score I trust anymore is ours against the strongest real alternative, judged blind by somebody who made neither, with both sides allowed to lose.

The bar I set for my own stuff: "11 out of 10 versus our competitors' 9 out of 10." Matching the leader is the floor.

Before you look at any scores, decide what would make you keep the old version and what would make you just use the competitor instead.

## Pick the right opponent

| What you're claiming | Test it against | The catch |
| --- | --- | --- |
| The fix works | The last version that still has the bug | A test that also passes on the broken version proves nothing. |
| It's faster | What people actually use, same input, same hardware | Match first run to first run. Warm or cached runs get their own number. |
| It's easier to follow | A strong example for the same audience and task | Have a fresh person actually do the task. A preference vote can't prove they understood it. |
| It beats the competition | The best relevant thing you can legally look at | Same audience, format, budget and viewing conditions. Can't get the best one? Shrink the claim to what you actually tested. |
| This new rule is worth it | The same task without the rule, same tools | Check which rules each agent actually loaded. A copy in another file can sneak back in. |

For a competitive test, keep both your current best and a real outside reference. Find the thing your actual audience would pick instead of you. Write down where it came from and why it's a fair match. The top video in your niche at the same length, or the importer everybody already uses on the same messy files, gives you something concrete to beat. Popularity helps you pick the opponent. It doesn't decide the test.

If the best opponent is off limits, say so. If nothing comparable exists, test against what you had before and call the outside comparison untested. A weak stand-in, or a rival the maker invented, can't give you a win.

Before the first result, pick one outcome, the smallest difference that would matter and anything that isn't allowed to get worse. A hard requirement can veto a great average.

Save enough budget to retest the winner on something fresh. Count the failed tries and the review cost too. Don't spend money or send private stuff to an outside reviewer without permission.

## Run it

1. **Keep both versions.** Save enough to rerun the deciding check on the same input. Use a normal case, a known failure and, when it matters, a fresh case you don't touch until the change is ready.
2. **Change one thing** when you need to know what caused the difference. If several things changed at once, report what the bundle did.
3. **Make sure the test can fail.** A parser test needs broken input and a weird-but-valid example. A detector needs a convincing lookalike it should ignore. A "fix" can clear every reported miss by flagging everything.
4. **Run both orders** whenever caching, load or position could matter. Keep the misses. Explain anything you threw out. With only a few runs, show every result and skip the promises about typical performance.
5. **Fix the specific problem, then rerun against the same opponent.** Keep a separate fresh case for confirmation. Once you've tuned on it, it's not fresh anymore.

For code, the result has to land where the user needs it. Run the old version, the new one and the strongest comparable tool on the same files. Check the saved output against an answer somebody verified independently. Throw in a valid edge case and an invalid row. An importer that silently drops both can win on speed. Time it from the user's click to usable output.

## The day identical code beat itself

Before timing a rewrite of a database audit, we ran the original program under both labels. Same code, same snapshot, same results. Medians in milliseconds from one eight-pair control:

| Order | P | Q | Fake savings for P |
| --- | ---: | ---: | ---: |
| P first | 1,528 | 1,598 | 4.4% |
| Q first | 1,325 | 1,955 | 32.2% |
| Combined | 1,414 | 1,677 | 15.7% |

P won six of eight pairs. Our proposed rule would've accepted it. The entire "gain" came from a test where the code never changed.

We kept that embarrassing run. From then on a rewrite had to show real savings in each order, backed up by process CPU time. We repeated the unchanged control and neither label qualified. The right margin for you depends on your normal noise, how often the code runs and what a wrong call costs.

**Try it yourself.** Put your original behind two labels and run both orders on the same inputs. If your rule picks a winner, fix the experiment before you touch the code. Keep the failed control in the report.

## When it's about taste

Judges who didn't make the work. Different model families where you can get them. One candidate against one real opponent at a time. Hide who made it, filenames, view counts, the maker's reasoning, old scores and which answer you're hoping for. Keep the answer key outside the review. If the work itself gives away the source, say so.

For a video opening, play the same length of each real clip with sound at the size people will actually watch it. Give the judges only the audience and the choice they'd face:

> Which one would you keep watching? Pick either, call it a tie, or reject both. Point to the moment that decided it and say what happened there.

Randomize the first order, then reverse it in a fresh session for each judge family. Lock every decision before decoding the labels. A win means the same entry wins in both orders, and that counts as one pair. Splits, ties and "reject both" stay in the denominator. Repeat views and copied votes don't count as new.

My bar: at least 60% of complete pairs, plus a separate win against the single strongest opponent. Show the counts per opponent and per judge family. A tiny sample supports a local call, nothing more. A preference test can't tell you how it'll do in public.

Check what each judge actually received. A file hash proves the version, and `ffprobe` plus Layer-1 checks on the exact encoded judging copy catch silent proxy downgrades (`1080p60 -> 720p30`) or loudness normalization burying an impact.
Neither one proves a multimodal judge heard the audio instead of hallucinating sound from visuals, so calibrate judges on a paired same-picture audio perturbation control (intact vs muted-payoff, ambient-only, or delayed-payoff audio in both orders) before counting any audio vote, and parse raw structured ballots with a deterministic script (`verifier != writer`) that fails closed on `1-1` order splits or any vetoed critical dimension. Rerun failed deliveries under the same conditions and keep the failed record. A disappointing vote is still a real result.

That script ships here: `python scripts/verify_proof_loop.py check-blind --input RECEIPT.json` recounts the raw ballots by these rules and exits 2 when the claim is not supported.

Metric scripts are not eyes. A render can clear every number and still have obvious color, exposure or camera glitches, so always play the real frames beside the real reference before calling it clean. See [offline green is not done](zoom-out.md#offline-green-is-not-done).

Keep defect checks separate from votes. A sound dropout at 0:41 is a bug even if the clip wins. Working solo with no outside judge? Use a task or a fault you can measure, call your taste what it is, and say the independent review didn't happen.

Running a YouTube channel? [youtube-creative.md](youtube-creative.md) shows how to calibrate cheap judges on your own known hit and flop before you trust them on an unreleased cut.

## Keep the wins, question the setup

Save the best checked version before every change. Pick a loss the user would actually notice and predict what your fix will change. Test against the same opponents under the same conditions. Keep the change only if it clears the agreed margin and nothing required got worse. You can beat your own old version and still lose to the outside rival. Say both.

When the same failure survives tweak after tweak, go back to basics. What actually has to happen for the user? Which constraints are real? Which choices did the maker freeze without noticing?

**Example.** A face keeps disappearing against a bright window. Cranking brightness washes out the room. Those exposure settings failed for that pose and that camera angle, nothing more. If the goal is a readable face, turn the subject toward the light or move the camera. Compare that against the saved best and the same rival at real viewing size. If the user insists on that exact framing, keep it and test something else they'll allow.

Stop when the target holds up on fresh evidence, the budget runs out or there's nothing new left to test. Keep the best result and the strongest failure. Report what beat your old version, whether it beat the outside rival and what still fails. Permission to publish is a separate question.

When a correction keeps coming up, [turn it into a patched rule](zoom-out.md#every-screwup-patches-a-rule).
