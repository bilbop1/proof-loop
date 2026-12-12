# Give the old version a fair chance

Open this when someone says a change is better. First ask what observation would make you keep the old version. If the answer is “nothing,” the comparison cannot settle the choice.

## Pick the right opponent

Choose the control that would change the decision.

| Claim | Control | Catch |
| --- | --- | --- |
| The fix works | The last version that reproduces the bug | A test that also succeeds on the broken version teaches you little. |
| This is faster | The version people actually use, on the same input and hardware | Match first use to first use. Measure warmed or cached requests separately. |
| This is easier to follow | A strong example for the same audience and task | Ask a fresh reader to complete the task. A preference vote cannot establish comprehension. |
| This beats the competition | The strongest relevant external example you can legally inspect | Match the audience, format, budget and viewing conditions. If the best example is inaccessible, narrow the claim to the examples reviewed. |
| This new instruction earns its cost | The original request with the same tools and ordinary context | Verify which instructions each worker actually received. Removing a copy from one file may leave another loaded. |

Before the first result, choose one outcome, the minimum useful difference and any behavior that cannot regress. Respect the user's own threshold. If you choose a working threshold, label it as your assumption. A hard requirement can veto an attractive average.

## Run the comparison

1. Preserve both versions. Record enough to rerun the decisive check with the same input. Choose an ordinary case, a known failure and, where it matters, a new case you will leave untouched until the change is ready.
2. Change one thing when you need to identify a cause. If several things change together, report what the combination did. Keep setup, retries, review and recovery costs visible.
3. Ensure the test can fail. For a parser, include malformed input and an unusual but valid example. For a detector, check a convincing lookalike where intervention would be wrong. A fix can eliminate every reported miss by flagging everything.
4. Run candidates in both orders when caching, load or position could matter. Keep the misses. Explain exclusions. With few runs, show individual results and avoid promises about typical or worst-case performance.
5. Fix the specific defect, then repeat against the same control. Keep a separate fresh example for confirmation. If you tune on the fresh example, count it as development evidence from then on.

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

If independent review is available and permitted, hide authorship, proposed fixes and prior scores. Give reviewers the same task, artifacts and conditions. Let them prefer either version, call a tie or reject both. Ask for the exact spot that decided the choice and what the user would notice there.

Swap order in a fresh review. Decode labels after both decisions are recorded. A reviewer who picks the left side twice has given inconsistent evidence. Report the split. Two reviews of the same example are still one example. Related models can share the same blind spot.

Verify what each reviewer actually received. A file fingerprint identifies a version. It cannot tell you whether a reviewer heard the audio, watched continuous motion or saw a handful of frames. If one reader lacked sound, remove the audio judgment. Keep a valid comparison of still details if that was a separate question. Replace failed deliveries under the original conditions and retain the failed record. A disappointing vote is a valid result.

With one agent, use a reproducible task or measurable fault. Call your own aesthetic preference a judgment. Avoid staging a panel by asking one session to adopt different names.

## When a correction deserves to stick

Find the smallest change that would have prevented the mistake.

- **A fact changed.** Update the current record and reopen only the decisions that relied on it.
- **A rule can be checked.** Put the check at the point of failure if editing that system is in scope. An error that points to the right recovery step may replace a paragraph loaded into every task.
- **A judgment keeps going wrong.** Try one short instruction against the original on fresh cases. Include a case where leaving the request alone is correct. Score what the agent actually returns. A clearer prompt can still cause a worse answer.
- **The correction is local.** Apply it to this task. Leave shared defaults alone.

Retire a proposed instruction if it adds work without a repeatable benefit, hides the answer or creates a new failure. Preserve the user's explicit constraints even when a small experiment fails to show their value.
