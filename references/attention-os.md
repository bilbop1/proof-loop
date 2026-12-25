# Attention OS

Use this when you publish things for people to watch, read or buy, on one channel or several. It is one shared loop: pick what to make, make a lot of it cheaply, keep the best, ship it, then let real viewers correct your checks.

Build it once. Channels differ in topic, format and numbers. They don't each need their own pipeline.

| Stage | Question | You leave with |
| --- | --- | --- |
| 1. Radar | What are people choosing right now, and who holds attention best anywhere? | One rival, one outside master |
| 2. Generate, then select | Which cheap version turned out best? | One winner worth finishing |
| 3. X-ray | Is anything objectively broken? | A clean piece, or a named defect |
| 4. Blind council | Does it beat the rival, and does it feel different from your last few? | A both-order result |
| 5. Platform truth | What did viewers do, and which checks were wrong? | Changed weights, fewer gates |

Work inside your current permissions. Nothing here authorizes a post, a purchase or a new account.

## 1. Look inside your niche and outside it

You need two different things, and one source rarely gives you both.

**Inside the niche: what gets clicked.** Find recent pieces that beat their own channel's normal numbers by a wide margin. Record the link, the date you checked, and the ratio. A huge channel having a normal day tells you very little.

**Outside the niche: what feels real.** Pick someone from another field who holds attention through conviction: an essayist, a documentary maker, a filmmaker, a great teacher. Write down what they do in terms you could build:

- **Conviction.** Where do they commit to an opinion someone could disagree with?
- **Cold open.** What is unresolved in the first few seconds?
- **Uneven rhythm.** Where do they hold longer than is comfortable, and where do they cut early?
- **Framing.** What do they leave out that everyone else explains?

If you only study your niche, you end up copying its template, along with everyone else who studied it. Borrow the mechanics. Leave the person's voice, face, wording and footage alone.

Making videos or streams? [Motivated humanization](motivated-humanization.md) turns this into ten script and edit moves, plus a way to lay out channels around one livestream.

## 2. Generate cheap, then choose

Scripting every beat of one expensive piece is fragile. One bad beat sinks it, and you have already paid for the rest.

1. Fix the premise and the hard limits. Leave the rest loose.
2. Make many rough versions with real differences in event, angle, order or opening. New seeds of the same idea don't count.
3. **Select afterwards.** Watch what actually happened and pick the version with the best natural moment. Then choose the angle, crop and cut that suit it.
4. Spend the expensive render, edit or shoot on that one.

Write the selection rule before you look, and keep a count of everything you made. If you generate 40 and show one, say so. If nothing stands out, change the premise. Polishing the least bad option is how weak work gets expensive.

## 3. Block defects, log taste

Sort every check into one of two piles.

| Hard defect: blocks | Taste signal: logged |
| --- | --- |
| Broken physics or missing parts | Shot length against a target |
| Silent or clipped audio | Loudness shape, music energy |
| Text nobody can read | Color, density, "energy" scores |
| Rights, license or privacy problems | Predicted click or hook scores |
| False claims | Similarity to a favorite reference |

Chaining taste checks as vetoes quietly kills good work. Twelve independent checks that each pass a good piece 90% of the time will pass only `0.90^12`, about 28%, of good pieces. Each check looks reasonable. The stack throws away nearly three out of four.

Give the taste signals to the blind judges as notes after they vote, or keep them for stage 5. See [X-ray before you spend](yield-factory.md#3-x-ray-before-you-spend) for how to prove a hard check works.

## 4. Judge blind, and judge the batch

Compare the whole piece against the strongest rival with fresh judges who made neither, in both orders (`AB` and `BA`). A result that flips with the order isn't a win. "Both fail" is allowed. [Comparisons](comparisons.md) has the full method.

Then look at the batch, because a run of individually good pieces can still be the same piece.

- Label each one with its **grammar**: how it opens, how it escalates, when it pays off and how it ends. Ignore topic, names and colors.
- Don't run the same grammar three times in a row.
- For anything long, ask a cold viewer at the one-minute mark to predict the next beat. If they can keep doing it, vary the structure.

## 5. Ship, then let viewers grade your checks

An internal score is a compass. The platform's numbers are the result.

**Stop after two polish rounds.** Once a piece has no hard defects and holds its own blind, it gets at most two more rounds. After that, ship it if you have approval, or drop it. A third round usually serves the judge, not the viewer.

**Let strangers try to kill it before the main upload.** The [Anti-Self-Validation Protocol](motivated-humanization.md#4-the-anti-self-validation-protocol) uses live chat, cold 30-second cuts and a hidden-label rival comparison. Then it checks those tests against real retention.

Then collect click-through, 30-second retention, average share watched, shares, and revenue. Read them at the same age for every piece, such as 48 hours. Older posts have had longer to collect views.

```text
python scripts/attention_loop.py schema
python scripts/attention_loop.py analyze --input records.json
```

| It reports | Meaning | Do this |
| --- | --- | --- |
| `AI_BLIND_SPOT` | You scored it 8 or higher and viewers left | Find what the judges couldn't see |
| `FORMULA_FATIGUE` | One grammar ran three times in a row, or took over while results fell | Change structure in the next batch |
| `CANDIDATE_GATE_PRUNE` | Failing this gate didn't predict a worse result | Log it without blocking, and compare |
| `INCONCLUSIVE` | The gate's result flips if you drop one item or the killed ideas, or there's no fair comparison | Keep the gate and collect more |
| `UNTESTED_AGAINST_VIEWERS` | It blocks work and you can't tell if it helps | Ship a small, safe holdout that failed it |
| `PRE_LAUNCH_PERFECTIONISM_ALERT` | Lots of rework or gates, no viewers yet | Ship or drop. Add no more gates |
| `PRE_LAUNCH_NO_VIEWER_DATA` | Nothing is published | Say so. Don't fill in numbers |
| `PUBLISHED_NO_TELEMETRY` | It's live and nobody collected the numbers | Collect them before changing anything |

Rules that keep this honest:

- **A missing number stays missing.** Null is an answer. An estimate that looks measured is worse than a gap.
- **Name hard gates `hard:...`** The script never suggests removing them. A popular post can still have a rights problem.
- **A killed idea stays killed.** Mark it `retired`. It stays in the history, and its old views never bring it back.
- **Relax one gate at a time.** Small samples, topic, timing and reach all move the numbers. Treat each flag as something to test, and put the gate back if results fall.

If you have run the loop for a month and never removed or relaxed a check, look harder. Some of them are only there because nobody asked.

## Start a project with this

```text
Set this project up with references/attention-os.md.

Find one recent piece in my niche that far outperformed its own channel, and one
person outside my niche who holds attention through conviction. Tell me exactly
what each does that we can build.

Sort our existing checks into hard defects and taste. Stop the taste ones from
blocking. Then collect the real platform numbers for what we have published, run
scripts/attention_loop.py, and tell me where our scores were wrong. If nothing
is published yet, say so and tell me the fastest honest way to ship one.
```

For the production line itself, including recipes, clone checks and yield, use the [yield factory](yield-factory.md).
