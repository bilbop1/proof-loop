---
name: video-editing-taste
description: Use when cutting video, before blind judging, or when asked to "check the flow" or "fix the pacing" across shots.
---

# Video editing taste

Watch the move through the cut. Pick a point to follow, such as the rim of a cup. Keep a change only if the move reads better on the next uninterrupted play.

## Pacing & Story

| Edit | What breaks if removed | Why it works | When to skip | How to spot the flaw |
| --- | --- | --- | --- | --- |
| #01 Trim dead steps. Keep the hero object in place across angles. | The trip drags or the object vanishes. | A fixed target lets the eye skip the trip. | The missing step teaches the move. | Track the rim. Did you have to find the cup again? |
| #02 Cut early. Land the action on the beat. | The hit feels late. | The incoming shot needs time to wind up. | A late reaction is the joke. | Mark contact and tap along. Does the cut take the beat meant for contact? |
| #03 Establish a rhythm, then break it at the payoff. | The punchline feels like another setup. | A held look or an early hit upsets a prediction. | The audience is still learning the pattern. | Tap through the reveal. Could it pass for one more repeat? |
| #04 Cut the pause, then restore it if meaning changes. | A decision sounds automatic. | Silence can show doubt. | The gap only covers a breath or a load. | Play both versions. Does "yes" still sound reluctant? |
| #05 End each beat on a need the next one answers. | Good shots feel shuffled. | An unfinished gesture or question pulls us forward. | Give a resolved ending room. | Swap two shots. If nothing changes, what made the second necessary? |

## Motion & Visual Focus Across Cuts

| Edit | What breaks if removed | Why it works | When to skip | How to spot the flaw |
| --- | --- | --- | --- | --- |
| #06 Let a sound cue lead the pan. | The camera hunts for no reason. | A knock directs attention before the turn. | The source must surprise us. | Does the camera move before we hear a reason to look? |
| #07 Match the hero silhouette in the same frame zone on fast cuts. | The eye chases every new shape. | Overlapping outlines make a match cut legible. | The search is deliberate. | Overlay the boundary frames. Did the strongest edge jump? |
| #08 Match direction and screen velocity across speed ramps. | A continuous move stalls or kicks. | The eye predicts the next position. | An actual collision changes speed. | Step three frames each side. Compare distance per frame at the seam. |
| #09 Leave the subject faintly visible through a flash. | White erases the move. | A trace of the edge keeps a tracking point. | A blackout or time jump is intended. | At peak brightness can you still trace the leading edge? |
| #10 Preserve pose and silhouette across a before/after cut. | A transformation looks like a replacement. | A common contour isolates what changed. | A new stance is the result. | Toggle frames. Do shoulders shift more than the feature being revealed? |
| #11 Mute competing colors around the hero. | The background wins the glance. | Relative saturation directs attention. | Background color carries a warning. | At phone size, what catches your eye first? |

## Sound Design Across Cuts

| Edit | What breaks if removed | Why it works | When to skip | How to spot the flaw |
| --- | --- | --- | --- | --- |
| #12 Solo-SFX Test. Mute voice and music. Strip effects fighting the action. | Sweeteners bury the real hit. | Each sound has to explain a visible event. | Keep an offscreen cue that motivates a turn. | Eyes closed, can you place contact? Bypass each suspect layer. |
| #13 Drop-the-Music Rule. Cut the score at impact when world sound can carry it. | The biggest moment feels small. | The exposed hit gains contrast. | The live track is weak or the song is the payoff. | Compare at matched levels. Is the strike clearer in the gap? |
| #14 Keep a steady pulse under uneven cuts. | Short inserts stumble. | A stable clock lets picture lengths vary. | The rhythm break signals danger. | Tap with the sound alone. Does the pulse restart on an insert? |
| #15 Tail-Only Reverb. Keep the attack dry and send the decay to the room. | The transient smears. | The first edge locates the hit. The tail supplies scale. | The sound is meant to feel distant. | Bypass the return. Does the attack suddenly sharpen? |
| #16 Unbroken Sound Bridges. Run one continuous sound across 2-3 angles of one move. | Each angle restarts the action. | One evolving pitch makes elapsed time believable. | Time or listener position truly jumps. | Listen without picture for a second start, pitch reset or missing tail. |

## Pre-Judge Flow Audit Checklist

- [ ] Pin the export hash and timecodes. Watch the whole cut at normal speed with sound at phone size. Mark every lost target, late hit or unexplained shot.
- [ ] Replay muted. Follow one edge through each angle change. Compare the last and first frames at each suspect seam.
- [ ] Solo effects, then listen to the full mix without picture. Count impacts and match each to the picture. Check the lead, attack and tail.
- [ ] For each suspect cut, log timecode, rule number, what broke and the result of bypassing one edit. Keep deliberate exceptions with a reason.
- [ ] Hold blind judging for any unresolved break or missing pass. Record unavailable audio or playback as NOT CHECKED. `python scripts/verify_proof_loop.py check-audio EXPORT.wav` measures missing or leaking sound when nobody can listen. Stills cannot prove flow. After changes, replay the full new export and tie the verdict to its hash.
