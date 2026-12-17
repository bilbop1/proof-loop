# YouTube: ship fast, hold the floor, spend little

This one's for anybody running a YouTube channel with agents doing the editing, checking and packaging. Every rule in here came out of real launches and real Studio numbers on my own uploads. There are no lab benchmarks in this file, and your channel's numbers will differ from mine. That's why the last section shows you how to calibrate the whole thing on your own hit and your own flop before you trust any of it.

## The order: Speed > Quality (hard floor) > Cost

When the three fight, that's the order. Speed means time to approved output: total wall-clock time from start to a cut that's truly ready to upload. Quality is a floor you never go under, and once you clear it you stop. Cost comes last, and you only save it in ways that add no waiting.

### 1. Speed: time to approved output

A fast sloppy v1 is slow. It kicks off rework loops, and every loop pays for another full-master encode. The fast path is first-pass convergence: catch each defect in seconds, at the smallest piece that can show it, so the first full master is the one you approve.

- **Test the 60-second opening and changed scenes first.** A scene or a short clip encodes in seconds. Check it before you assemble the full master, so a bad opening never costs you a full-length encode.
- **Run the Layer-1 `$0` gates locally before any model sees a frame.** They finish in seconds at native FPS: 60 fps flashes, cut-entry ghosts, exposure, audio timestamps, privacy.
- **Stage-gated DAG nodes (reuse unchanged segments losslessly).** Keep each stage behind its own artifact and check so a failure re-runs only the failing node, never the full pipeline. Rebuild only the chapters or clips you touched and stitch the rest back in untouched. Never re-render a whole video for one trim.
- **Run independent reviews in parallel.** The forensic check and the visual check don't depend on each other, so never run them back to back.
- **Stop cleanly once the floor and the calibrated opening check pass.** Real YouTube retention data beats another internal perfection loop.

**Anti-finalization scope creep (P0-Only Finalization Lock): P0s block this video, P1/P2 polish ships in the next episode.** Enforce hard loop caps (max 3 retries before pivot), and once an episode enters finalization, freeze the release bar to viewer-breaking P0s only:

- Blown-out or washed-out chapters.
- Whole-frame strobes and corrupted cut frames.
- Audio dropouts or desync.
- Privacy leaks.
- A dead opening hook.

Microscopic sub-frame nitpicks, small spec mismatches no viewer would notice and one-or-two-second polish wishes get logged into the next episode's defaults so P1/P2 polish defers to the next episode. They never trigger another full-master re-encode on the current video. Once the P0s and the calibrated opening check clear, hand the cut to the creator's eyes.

**Upload-Ready-Only Desk Gate (Zero Half-Baked Drops) & Approve = Auto-Draft (Non-Public) / Armed Auto-Schedule.** Never surface an episode, Short, or post into the creator's approval queue until every item of its required upload package is complete, verified, and competition-led + blind-council-argued (`verifier != writer`): final media (no placeholder/guide voice), title, full description/chapters, tags, bespoke high-craft thumbnail (`0` code-drawn vibeslop), category/audience flags, clear music/rights license, exact caption + required first comment (for social posts), and recorded blind-council verdict. Anything missing even one item stays hidden in a quiet `Still cooking` zone with the exact missing checklist -- and the publisher refuses it. Once an item passes the upload-ready gate and the creator clicks Approve (after a brief cancel/undo window), automatically draft it to its connected platform (`Private` / `DRAFT` / inbox) or queue it via persistently opted-in/armed platform auto-schedule (such as a scheduled social post for hands-free publish with cancel window + due-time first comment) with the full API-supported payload (media, title, description, tags, custom thumbnail, metadata); never auto-publish `Public` live without explicit creator approval / arming (`0` unapproved or instant unscheduled live blasts).

### 2. Quality: the floor that never moves

Speed never buys its way past these. Each one is something a viewer sees or hears.

- The first 20 seconds show the thumbnail's promise or obvious incoming tension (rule 2 below).
- Tight pacing from 0:30 to 1:00 with no replay drag (rule 3).
- Zero cut-entry ghost smears, strobes or single-frame flashes.
- Clean audio sync with no gaps or seams.
- Verified acoustic punch and continuous on-screen framing at the first payoff and every major beat -- never buried below surrounding program RMS, never cut off-screen.
- Bespoke cards only. Zero code-drawn boxes.
- Zero privacy leaks on screen.
- A ground-truth calibrated blind opening check against your own best upload and the strongest real rival.

### 3. Cost: spend little without adding waiting

- `$0` local scripts for everything deterministic.
- Fast, high-headroom models for building and iterating.
- Frontier specialists only on narrow release gates and calibrated blind checks.
- A cheap judge that fails calibration is out. Retrying it and hoping wastes the one thing that ranks above cost.

## Four creative rules that real retention taught me

### 1. Separate packaging (CTR) from retention (AVD) before blaming the thumbnail

Compare matched launch windows, Day 1 against Day 1 and Day 4 against Day 4, split by traffic source: Suggested, Browse, End Screens. Strong impressions and a healthy CTR with weak Suggested AVD is an opening or pacing failure. The thumbnail did its job, so leave it alone and fix the first minute.

Then wire End Screens from your top legacy uploads into the new launch. That seeds it with core viewers who already watch you for a long time.

### 2. First-20-Second Hazard / Promise Law

A strong hit doesn't always need the payoff at 0:02. But frame 1 must show the thumbnail's exact promise or unmistakable impending tension. Somebody who clicked a picture of a thing wants to see that thing, or see it about to happen, right now.

- Cut the peaceful, empty lead-in. Nobody clicked for a quiet cruise.
- No subscribe or CTA banners before the first real payoff lands.

### 3. Kill scene-1 replay and aftermath drag (0:30 to 1:00)

Don't spend 60 seconds lingering on one beat's replays and aftermath. Show it, then escalate to fresh action quickly. Done right, relative retention flattens through minute one where it used to collapse.

### 4. Tight endings and bespoke visual craft

- On voice-led tutorials and guides, bridge the end card or CTA over the closing line. Don't park it after the voice stops.
- Hard-chop the dead tail after the last word. Keep it at `<= 0.45s`.
- Ban raw code-drawn boxes and title cards inside videos. Every in-video card is bespoke art, the kind a designer would sign.

## The 4-layer quality-to-cost ladder

Stop burning frontier tokens on mechanical checks. Each layer costs less than the one after it, so every problem gets caught at the cheapest layer that can see it.

### Layer 1: `$0` deterministic gates with real negative controls

Scripts check all of this before any model reviews a single frame:

- Exposure, black floor and white clipping.
- Single-frame flashes and localized glitches at native FPS. Never subsample a 60 fps master down to 20 fps for the check. A one-frame flash hides in the frames you skipped.
- **Cut-entry ghost frames.** At every cut and seam, compare frame `c` against `c+1`. This catches a temporal upscaler bleeding the previous shot into the new one, and the smear from a splice that didn't start on a keyframe (non-IDR).
- Audio by timestamp: PTS gaps, seams and loudness.
- **P0 first-payoff and event-anchored beat gates (acoustic + visual continuity).** Integrated loudness (`-14 LUFS`), silence floors and whole-clip retention averages never certify an opening payoff or individual scenes. Run `$0` event-anchored physics checks at the opening payoff timestamp and across every major beat in the timeline (action impact, music drop, tutorial hook or voice-to-music ratio) to verify: (a) rising pre-payoff buildup, (b) clear acoustic prominence above surrounding program RMS (not just above a quiet local lead-in), (c) spectral transient punch matching real reference hits (calibrated with positive real hits plus negative muted or shifted controls), and (d) continuous visual payoff framing (readable buildup plus visible contact or payoff on screen -- reject cuts that skip the closing action or push the payoff off-screen). Auto-run a real-media muted-contact + `+/-500 ms` shift falsifier on every event-anchored audio gate (zeroing `[contact - 100 ms, contact + 250 ms]` MUST flip `PASS -> FAIL`), and mark visual contact frames blind to the writer's predicted timestamp.
- Privacy crops.

Every gate must fail loudly on an archived broken clip. That clip is its negative control. A gate that has never failed on a known-bad sample hasn't proven it can see anything, so keep the broken clips forever. Keep a tiny append-only golden-baseline regression checkpoint file across commits/cuts (never rely solely on locked-file hashes; never silently lower runtime/quality thresholds).

### Layer 2: independent cross-family specialist QA (`verifier != writer`)

Let a fast, high-headroom model build and iterate. Then, only on release candidates, run two targeted reviews from different model families at the same time: one forensic auditor for bytes and sync, one auditor for visuals and craft. That costs far less than building everything on a frontier model, and it catches the blind spots the builder's own family shares.

### Layer 3: ground-truth calibrated multi-family blind showdown

Never call two ballots from the same model family a blind win. Calibrate your judges first, using [your own hit and flop](#calibrate-judges-on-your-own-hit-and-flop). Then blind-test the unreleased opening, 0:00 to 1:00, against both your own best upload and the strongest real rival in your niche, across independent model families. The blind rules and the win bar live in [comparisons.md](comparisons.md#when-its-about-taste).

- **Separate dimension scores + hard P0 veto + no-split promotion.** Score anticipation/buildup, payoff visibility, payoff audio and sustained retention independently. Any failed critical dimension vetoes clearance -- overall score averages never override a P0 payoff defect. Enforce the cross-family win bar strictly: a single-family `1-1` order-dependent split never clears a stage and remains inconclusive.
- **Judged-copy provenance and post-encode receipt logging.** Archive exact file hashes, `ffprobe` resolution/fps/bitrate, delivered audio measurements, model identity and raw ballots of the *actual* encoded files fed to judges, and re-run deterministic Layer-1 checks on that encoded judging copy itself. That catches silent proxy downgrades (`1080p60 -> 720p30`) or loudness normalization (`loudnorm` burying an impact peak) that a master-only check misses.
- **Deterministic verdict parsing (`verifier != writer`).** Never let the producing or writing agent self-certify or average a blind showdown verdict in prose. A deterministic script must parse raw structured ballots and fail closed on any `1-1` order split, any failed veto dimension (buildup, payoff visibility, payoff audio), any missing same-picture perturbation calibration, or any encoded-copy drift (`ffprobe` mismatch vs master). Verdict parsers must fail closed on missing/empty/malformed packets, enforce strict `bool` (reject `"false"`), reject `NaN`/`Inf`, reject identical media as both entrants, verify non-empty distinct canonical writer/verifier IDs, and have a live production caller (never dead code).

### Layer 4: close the loop against settled Studio retention

Once Day-4+ numbers settle, re-check every gate and every judge against what viewers really did: the retention curve at 0:05, 0:10, 0:20, 0:30 and 1:00, Likes %, and Suggested AVD. When viewers dropped at a spot the agents passed, turn that miss into a permanent Layer-1 deterministic gate, with the offending clip archived as its negative control.

## Calibrate judges on your own hit and flop

A cheap judge is only worth using if it can tell good from bad on videos where you already know the answer.

1. Pick one of your own uploads that is a known real-world hit on retention and one that is a known flop. Studio decides which is which. Your gut doesn't get a vote.
2. Cut the same opening length from each.
3. Show the pair blind to each candidate judge tier (cheap, mid, frontier): `A/B`, then `B/A` in a fresh session, sound on, real phone size, with `both fail` allowed.
4. Disqualify any tier that can't separate the known hit from the known flop in both orders.
5. **Run an independent acoustic discrimination calibration (same-picture control).** Whole-video hit-vs-flop calibration alone does not prove a multimodal judge actually hears audio instead of hallucinating sound from exciting visuals. Before trusting any AI judge's audio scores, run a paired same-picture perturbation control -- identical video paired with intact original audio versus muted-payoff, ambient-only or delayed-payoff audio in both orders (`A/B`, then `B/A`) -- and disqualify any judge that fails to identify the intact audio in both orders.
6. Use the cheapest tier that passed both calibrations on your unreleased cuts. Re-run calibration whenever a judge model changes or Layer 4 shows a miss.

No hit-and-flop pair yet? Still run the same-picture audio control before trusting any audio ballot, say clearly that whole-video retention calibration hasn't happened yet, lean on Layer 1 and Layer 2, ship, and let Studio build your ground truth.

One honest limit: a blind win is a local call. It tells you the opening beat the rival for these judges. Only Layer 4 tells you what the public did.

## Paste this

```text
Read references/youtube-creative.md from https://github.com/bilbop1/proof-loop
and run it on my next upload. Priority is Speed > Quality (hard floor) > Cost.

Check the 60-second opening and any changed scenes first, before the full
master. Run free local event-anchored gates across the opening and every major
beat before any model review, and prove each gate fails on a broken clip.
Calibrate judges on my best and worst retention uploads plus a same-picture
muted-payoff audio control before trusting any audio vote. Blind-test my
opening against my best upload and the strongest rival in my niche with
separate buildup, payoff visibility, payoff audio and retention scores, re-check
the exact encoded judging copy with ffprobe and Layer-1 gates, and parse raw
ballots with a deterministic script that fails closed on 1-1 splits, vetoed
dimensions or proxy drift.

Don't re-render what didn't change. Once we're finalizing, only
viewer-breaking problems block this video, and smaller polish goes on the
list for the next one. Ask me before you publish anything.
```
