---
name: deep-concept-bootstrap
description: Ground creative work in real constraints. Use for "start a project", "reboot this concept", "live-yap" across content, video, music and games, and every new platform launch, distribution channel or cross-post rollout.
---

# Anti-gacha domain-first concept bootstrap

Use this when starting or rebooting a creative project, including a game mod,
a song, a series or a single short. Apply all six stages to every new platform
launch, distribution channel or cross-post rollout, even for existing work.
Never blind-fire onto X, TikTok, YouTube, Instagram, Facebook or any other
destination. Research the exact niche separately on each platform. Record
which accounts, posts and conversations support each choice in the brief.
Preserve the creator's exact aim and latest correction. Work within current
permissions. An idea alone grants no production, spending or publishing rights.

## Fast live-yap mode

For high-speed voice dictation and live brainstorming, use a fast high-context model tier.
Choose the fastest available in scope. Keep the speaker's vivid phrases, rhythm and changes
of mind. Echo the strongest line back briefly. Separate decisions from riffs and
flag uncertainties without interrupting the flow. Once the burst ends, run
stages 1-6 in order before committing production resources.

## 1. Name the cliche trap first

Ban gacha-rolling. Never go straight from a vague idea to tropes, thumbnails,
art or code. List 5-8 obvious derivative cliches for this genre and explicitly
ban them for this pass. For an explorer story, the "sepia, astrolabes, and
cartography" trap also includes parchment edges and a compass rose. Strip them
away and state what the audience should still feel or be able to do.

## 2. Ground the idea in a non-art domain

Before art direction, find a real-world constraint outside the genre. Observe
it or cite a primary source. Record the evidence, what remains an assumption,
and a prediction that would change the design. Pick the domain for the problem.

- For a camera mod, test optics and wrist biomechanics against the framing.
- For a crash film, use highway sight lines and stopping distance to work out
  when a driver could first see the hazard in the simulation.
- For a game tutorial, watch where muscle memory sends a player's thumb.
- For a plush short, check hand-puppet anatomy against the comic pause.
- For a song, mark where a singer actually needs breath in a dry take.

## 3. Write the universe and product bible

Answer each question in a sentence. If an answer depends on a guess, mark it
for testing. Resolve every load-bearing question before locking the direction.

- Why does this deserve to exist beside what people already have?
- What hidden rules govern this world, and what can never happen here?
- Which audience tension does it resolve? Name the moment of relief.
- How do technical mechanics and creative taste reinforce each other?
- What can scale or vary without breaking the premise or the budget?

## 4. Debate and prune against real competition

Compare three genuinely distinct approaches to the same tension. Change the
mechanism behind the result. Give each its strongest case and strongest
objection. Run a coldwater check from first principles. Show the limiting
quantity, units, feasible capacity and cost per repeat. Cut gimmicks and
fragile options. Explain why the survivor beats the runner-up, or reject all.

Identify the strongest real competitor for this audience. Record the work,
performance evidence and specific beat that sets the 8/10 market floor.
Name the observable difference that could earn 11/10. These are ambitions,
never measured scores. If evidence is missing, leave the comparison open.
Then study one master from outside the niche who holds attention through
conviction. Name the mechanics to borrow, such as the cold open, the uneven
rhythm or the stated opinion, and leave their voice, likeness and footage alone.
Vary the structure across a batch so nobody can predict the next beat. See
`references/attention-os.md` in the proof-loop folder. For any channel, stream or
video, also read `references/motivated-humanization.md` there.
The Rival Studio CEO Gate still requires independent blind review of the whole
piece in both orders against that rival. Would the rival's chief proudly
publish it on their main channel? A concept win cannot answer that question.

## 5. Lock art direction and technical spec

Only now map each surviving world rule to a feature and a check. Specify
visual focus, camera position and motion, audio cues and silence, and
engineering limits with tolerances. Ban code-gen graphics/HUD overlays,
inline SVG art and synth music (`scripts/visual_slop_gate.py`). Use
video-editing-taste for sound and cut continuity on video. Mark irrelevant
dimensions as such. Remove every feature that cannot be traced to a rule or
the audience's need.

## 6. Run the cheapest falsifier before scaling

Name the riskiest assumption. Set a failure threshold in advance, then run
the smallest real-world test that could disprove it. Record the sample,
observation, evidence location and decision. If it fails, drop the assumption
and revisit the affected stage. If blocked or inconclusive, hold production
and say what is missing. Scale only after a pass and within existing authority.
For videos and streams, run the Anti-Self-Validation Protocol in
`references/motivated-humanization.md`. Cold strangers decide, never a 1-10 score.

Suppose a tutorial needs to break a player's habit of hitting the old binding.
Show one rough cue before the input, then remove it. Have a returning player
try the action on the actual controller without coaching. One press of the
old binding on that first attempt rules out relying on the cue alone.
A successful attempt warrants a wider trial. It tells you little about other players.

### Platform research during stages 2-6

For each destination, write down what you observed and how it changes the plan.
The check rejects a single repeated answer or a cloned set of five answers.

- `warmup_and_humanization` covers cold-account spam filters and normal
  activity. Establish a real human voice and cadence before links or promos.
- `niche_engagement_position` names active accounts and conversations. Explain
  what useful contribution earns a place in that community.
- `native_entry_format` specifies the feed format and opening hook that held
  attention there. Never dump recycled copy from another app.
- `sustainment_metric` names a daily or weekly measure and the cutoffs for
  dropping a format or doubling down.
- `platform_falsifier` gives the smallest real test and its stop condition.
  Pass it on that platform before increasing posting frequency or automation.

### Check the brief before testing

Save one JSON object. Use descriptive strings for answers and list items.
Include these top-level fields.

- `banned_cliches` lists at least five distinct genre shortcuts ruled out.
- `non_art_constraint` and `primary_evidence` give the limit and its source
  or direct observation.
- `universe_bible` answers stage 3 in an object keyed by `why_exist`,
  `hidden_rules`, `audience_tension`, `mechanics_and_taste` and `scalability`.
- `debate` contains a list of at least three distinct `mechanisms` and a
  `real_rival` object with `work` and `evidence` of its performance.
- `cheapest_falsifier` and `failure_threshold` state the test and cutoff.
- `platforms` maps each destination name to an object with all five research
  fields above. Use `{}` only for a concept without a distribution rollout.

From the proof-loop folder run
`python scripts/verify_proof_loop.py check-bootstrap --input brief.json`.
Stop on failure. A pass checks structure and common filler only. Verify the
sources, compare the destinations with the rollout plan and record the real
test results before scaling. Passing never authorizes a post.
