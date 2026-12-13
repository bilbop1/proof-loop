# Compare against the strongest alternative

What result would make you keep the old version? What would convince you to use a competitor instead? Decide before seeing the scores.

## Pick the right opponent

Choose the control that would change the decision.

| Claim | Control | Catch |
| --- | --- | --- |
| The fix works | The last version that reproduces the bug | A test that also succeeds on the broken version teaches you little. |
| This is faster | The version people actually use, on the same input and hardware | Match first use to first use. Measure warmed or cached requests separately. |
| This is easier to follow | A strong example for the same audience and task | Ask a fresh reader to complete the task. A preference vote cannot establish comprehension. |
| This beats the competition | The strongest relevant external example you can legally inspect | Match the audience, format, budget and viewing conditions. If the best example is inaccessible, narrow the claim to the examples reviewed. |
| This new instruction earns its cost | The original request with the same tools and ordinary context | Verify which instructions each worker actually received. Removing a copy from one file may leave another loaded. |

For a competitive challenge, keep **both** the current best version and a real outside reference. Look for the alternative the intended user would actually choose. Record its source, version and the evidence that makes it a strong match. A top-performing opening for the same audience or a widely used importer that handles the same format gives you something concrete to beat. Popularity helps select a reference. It doesn't decide the test.

If the best reference is inaccessible, name the gap. If nothing comparable exists, test the user's actual task against the incumbent and report the external comparison as untested. A weak substitute or a rival invented by the maker can't establish a win.

Before the first result, choose one outcome, the minimum useful difference and any behavior that cannot regress. Respect the user's threshold. Label any working threshold you choose. A hard requirement can veto an attractive average.

Reserve enough of the available quota to retest the best candidate on fresh evidence. Count failed attempts and review costs. If nobody set a quota, pick a small set of distinct causes you can test with the resources already available. Don't spend money or send private material to a reviewer without authority.

## Run the comparison

1. Preserve both versions. Record enough to rerun the decisive check with the same input. Choose an ordinary case, a known failure and, where it matters, a new case you will leave untouched until the change is ready.
2. Change one thing when you need to identify a cause. If several things change together, report what the combination did. Keep setup, retries, review and recovery costs visible.
3. Ensure the test can fail. For a parser, include malformed input and an unusual but valid example. For a detector, check a convincing lookalike where intervention would be wrong. A fix can eliminate every reported miss by flagging everything.
4. Run candidates in both orders when caching, load or position could matter. Keep the misses. Explain exclusions. With few runs, show individual results and avoid promises about typical or worst-case performance.
5. Fix the specific defect, then repeat against the same control. Keep a separate fresh example for confirmation. If you tune on the fresh example, count it as development evidence from then on.

### Code has to deliver the result

For an importer, run the incumbent, candidate and strongest comparable tool on the same permitted files. Compare the saved records against an independently checked answer. Include a valid quoted line break and an invalid row. An importer that drops both can win on speed. Time from the user's action until the saved records are usable. If the outside tool only exposes a parser, compare parsing separately and limit the claim.

For transcription, waking a worker sooner might be a real improvement. Start a second clock when the user requests a transcript. Stop it when the complete, correctly ordered text arrives. If the worker wakes immediately but the user still waits for recognition, keep the wake measurement and investigate the remaining wait. [See what a first-request experiment actually measured](first-copy.md).

## The day identical code beat itself

Before timing a rewrite of a database audit, we put the original program behind both labels. Both sides read the same snapshot and returned the same results. The following times are medians in milliseconds from one eight-pair control.

| Order | P | Q | Apparent saving for P |
| --- | ---: | ---: | ---: |
| P first | 1,528 | 1,598 | 4.4% |
| Q first | 1,325 | 1,955 | 32.2% |
| Combined | 1,414 | 1,677 | 15.7% |

P won six pairs. Our proposed rule would have accepted it. The entire apparent gain came from a test in which the code never changed.

We kept that failed run. Before scoring a rewrite we required a material saving in each order and corroboration from process CPU time. We repeated the unchanged control. Neither label qualified. That narrowed one source of error. The right margin for your task depends on normal variability, how often the code runs and how much a mistake costs.

**Try it.** Hide the original behind two labels. Run both orders on the same inputs. If your rule selects a winner, fix the experiment before optimizing the code. Keep the failed control in your report.

## When taste matters

Use judges who didn't make the work. Where available, use different model families. Compare one candidate with one real opponent at a time. Hide authorship, filenames, popularity, the maker's rationale, prior scores and the user's preferred answer. Keep the identity key outside the review. If the work itself gives away the source, disclose the limit.

For an opening, play the same length of each actual clip with sound at the intended viewing size. Give reviewers only the audience and the decision they would face.

> Which would you keep watching? Pick either, tie, or reject both. Point to the moment that decided it and say what happened there.

Randomize the first order. Reverse it in a fresh session within each judge family. Keep the task and material otherwise identical. Lock the decisions before decoding labels. A win requires the same entry to win in both orders. Count that as one pair. Keep splits, ties and rejections in the denominator and report them separately. Never count copied votes or repeated views as new examples.

Use the threshold set up front. For example, a creative team might require wins in at least 60% of complete pairs overall and a separate win against the strongest opponent. Give the counts for each opponent and judge family. A tiny sample supports a local choice at most. A preference test cannot establish public performance.

Verify what each reviewer actually received. A file fingerprint identifies a version. It cannot tell you whether a reviewer heard the audio, watched continuous motion or saw a handful of frames. If one reader lacked sound, remove the audio judgment. Keep a valid comparison of still details if that was a separate question. Replace failed deliveries under the original conditions and retain the failed record. A disappointing vote is a valid result.

Keep defect checks separate from votes. A sound dropout at a specific instant can be reproduced even if the clip wins. With one agent, use a reproducible task or measurable fault. Label your taste as judgment and the independent review as unavailable.

## Keep wins and question the design

Save the best verified version before each change. Pick a loss that matters to the user and predict what a fix will change. Test against the same opponents under the same conditions. Keep it only if the gain clears the agreed margin over the incumbent and preserves required behavior. An internal gain can be worth keeping while the outside opponent still wins.

When the same failure survives repeated tweaks, return to first principles. What has to happen for the user? Which constraints are real requirements? Which choices did the maker quietly freeze? Test a change to one of those choices before claiming a physical limit.

**Example.** A face disappears against a window. Raising brightness washes out the room. The tested exposure settings failed for that pose and camera angle. If the goal is a readable expression, turn the subject toward the light or change the camera angle. Compare the new shot with the saved best and the same reference at viewing size. If the user requires that exact framing, preserve it and test another permitted variable. A failed setup establishes a limit only for the conditions tested.

Stop when the target holds on fresh evidence, the available budget runs out or no distinct check remains within scope. Preserve the best result and the strongest failure. Report what beat the incumbent, whether it beat the outside reference and what still fails. Keep approval to release separate.

## When a correction deserves to stick

Find the smallest change that would have prevented the mistake.

- **A fact changed.** Update the current record and reopen only the decisions that relied on it.
- **A rule can be checked.** Put the check at the point of failure if editing that system is in scope. An error that points to the right recovery step may replace a paragraph loaded into every task.
- **A judgment keeps going wrong.** Try one short instruction against the original on fresh cases. Include a case where leaving the request alone is correct. Score what the agent actually returns. A clearer prompt can still cause a worse answer.
- **The correction is local.** Apply it to this task. Leave shared defaults alone.

Retire a proposed instruction if it adds work without a repeatable benefit, hides the answer or creates a new failure. Preserve the user's explicit constraints even when a small experiment fails to show their value.
