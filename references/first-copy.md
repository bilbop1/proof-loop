# The answer came before the question

A transcription tool could copy the last five minutes of a conversation. The request was simple enough. Make the first copy take less than five seconds without losing what people said or who spoke when.

Three things looked like progress. Only one was worth carrying forward.

## 1. The quick repeat

Two consecutive requests can share almost all their audio. An experiment verified 280 seconds of exact overlap and transcribed the remaining 20 seconds again. The three repeat measurements took 10.99, 5.27 and 3.79 seconds.

Picking the last number would have made the feature look finished. The first request still took 22.56 seconds on that conversation. An empty cache has nothing to reuse.

**Decision.** Keep reuse as a separate idea. Start the next experiment with a fresh process every time.

## 2. The faster first request

A new synthetic conversation had 535 words, 60 turns and seven overlapping starts. A microphone track held one voice. A second track carried alternating voices. The recognizer processed the tracks one after the other. Could they run at the same time without changing a single line?

The candidate gave each track one CPU worker using the same local model. It sorted both sets of results using precise start times before displaying whole seconds. A smaller model was also tested once.

| Run order | Seconds | Word edits | Turn starts within two seconds | Reversed pairs |
| --- | ---: | ---: | ---: | ---: |
| Original | 28.41 | 1 | 59 of 60 | 1 |
| Parallel | 20.04 | 1 | 59 of 60 | 1 |
| Smaller model | 16.42 | 2 | 60 of 60 | 0 |
| Parallel | 19.33 | 1 | 59 of 60 | 1 |
| Original | 28.38 | 1 | 59 of 60 | 1 |

The two parallel transcripts matched both original transcripts byte for byte. Mean processing time fell from 28.40 to 19.69 seconds. The tradeoff was about 20% more CPU time and 99 MiB more peak memory. The smaller model improved order but added a word error. That broke the quality constraint.

**Decision.** Keep the parallel prototype for further testing when spare CPU capacity exists. The five-second goal remains open. The tool still puts a reply before a question.

## 3. The correction that looked obvious

The transcript had a single word stranded before a question. The rest of the answer appeared after it. Moving that word next to the rest of the sentence fixed the reversed exchange. A rule developed on an earlier recording also fixed this new conversation.

Then the test changed. Two synthetic conversations were given identical displayed text and timestamps. Only the audio differed. In one recording the first word really belonged with the answer. In the other, the speaker said it early, paused while someone spoke, then finished the sentence.

| Recording | True time of the word | Original display | After correction |
| --- | ---: | ---: | ---: |
| Misplaced word | 10 s | 2 s | 10 s |
| Genuine pause | 2 s | 2 s | 10 s |

The fix repaired an eight-second error and manufactured another one just as large.

A stricter version checked for quiet gaps and listened again through the recognizer around both timestamps. It corrected three misplaced words and left seven controls alone. In one last control a quiet second voice said the word under earlier speech, then the later reply repeated it. The second recognition produced exactly the same words as the clean example. The rule moved the timestamp despite the ambiguity.

**Decision.** Drop automatic retiming. Preserve the original timestamps. If needed, test a review flag that leaves the words alone.

## What someone could report honestly

> The parallel prototype cut first-request processing by about 31% in two comparisons. It used more CPU and memory. The first copy still took about 20 seconds, and the same reply appeared out of order. I rejected automatic retiming because it changed a correctly timed word. The installed tool remains unchanged.

The measurements covered fresh process startup, model loading, recognition and text transfer. They excluded queue wait, the user interface and clipboard delivery. System load varied. Source labels distinguished the tracks. Individual people sharing a track remained unidentified. Two pairs of runs on synthetic audio cannot establish everyday latency or real conversation accuracy.

## What happened on a fresh recording

A second five-minute fixture used continuous noise, two synthetic voices, 60 turns, ten overlaps and two long pauses. Four runs in alternating order produced identical transcripts. Average first-request process time fell from 23.50 to 15.51 seconds. CPU time rose 15.2% and peak memory rose 85.7 MiB.

Both versions still made five edits across 494 words. Both missed the last of six marker phrases. The problem survived a clean replay without the noise. That is a new experiment worth doing. Hold the ending words constant and vary the silence at the cut. If the phrase returns, the next change belongs at the boundary. If it stays absent, inspect recognition itself. Do not claim that the user can copy a transcript in five seconds.

## Recreate the test on another system

Use a new, permitted recording with a known transcript, turn boundaries and overlapping voices. Mark a phrase near the start, middle and end of each track. Freeze the audio and compare the installed path with one candidate in both orders. Count missing and extra words per source, compare turn starts and check whether replies changed places. Include a genuine pause that should stay untouched.

For an end-to-end claim, measure from the user's command until the exact expected text reaches a controlled destination. Keep first and repeat requests separate. If the destination is out of scope, report the processing measurement and stop there.
