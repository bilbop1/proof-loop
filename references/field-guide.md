# Pick the check that could change your mind

Copy one prompt into the task you already have. Replace anything in brackets. If the check settles the question, skip the rest.

## Get the first useful answer

### When the agent keeps investigating

> Answer the part you can establish right now. Point to the observation that settles it. Then check the one remaining uncertainty most likely to change what I should do.

**Trap.** A package appears in the catalog. The local copy is disabled. Reporting either fact alone leaves the user guessing whether they can use it.

### When a bug keeps coming back

> Find the shortest route from my action to the failure. Show that the check catches the original bug. Fix it within scope, then run that same check from the entry point I use.

**Trap.** The replacement parser handles an empty file. The import button still sends empty files to the old parser.

### When a title promises too much

> Read the finished piece. Find the strongest claim a stranger could verify from it and point to the moment that pays it off. Offer a plain title and a sharper one. Drop either if it promises an outcome the piece never demonstrates.

**Trap.** A demo saved time on the second run. A title promising instant setup makes a claim about the first.

## Hand work to someone else

### When the next session has no history

> Leave the next worker enough to continue from the decision. What did we learn, which earlier assumption did it replace, and where can they verify it? Name the next action they may take and the one they must leave alone.

**Trap.** A handoff says the new count is correct. It omits that duplicate records were merged. The next worker restores the duplicates.

### When parallel work might collide

> Divide this only where the answers can be checked separately. Give each shared output one writer. Let the other workers return findings against the same starting version. Have the lead resolve conflicts before changing that version.

**Trap.** One worker updates a report while another regenerates it from yesterday's data. Both report success.

### When a scheduled job looks finished

> Trace the exact request from dispatch to the worker that actually received it. Check where its result landed and whether the intended caller can use it. Follow any reassignment before recommending another run.

**Trap.** A busy worker inherits the message. Its queued copy is cancelled. Replaying the cancelled entry could do the work twice.

## Decide which evidence to trust

### When two models disagree

> Check what each model actually received. Match the versions, tools and evidence needed for this decision. If a required input was missing, repeat only the affected check when permitted. Keep any valid observations separate.

**Trap.** One reviewer saw stills and a waveform. Its confident opinion about dialogue timing gets counted alongside a review of the full clip with sound.

### When a claim is everywhere

> Follow the strongest claim back through quotes and reposts. Find the earliest source you can verify, then look for a correction by the same author. Separate what they measured from what later writers added. Tell me what remains unverified.

**Trap.** Five posts describe a speedup. All five cite the same demo, whose author later disclosed the examples were selected.

### When an independent reviewer would help

> Give an uninvolved reviewer the task, the artifact and the original constraints. Withhold the proposed verdict. Ask for a reproducible failure and the smallest example that would expose it. Let them report that they found none.

**Trap.** A reviewer told to find three defects can fill the quota by inventing preferences. A failure anyone can reproduce carries more weight.

### When the winner looks obvious

> Hide the labels and compare the strongest available alternatives under the same conditions. Reverse the order in a fresh review if available. Keep ties, inconsistent choices and cases where neither works. Show which specific defect affected the decision.

**Trap.** Two reviewers both choose the first option. Once the order flips, their votes support opposite versions.

## Keep control of longer work

### When you want useful progress while away

> Within [budget], work on [outcome]. Save the best verified result before trying another change. Only spend the next attempt on a distinct failure you can test. Stop at [acceptance condition], the budget limit or a point where the next attempt would repeat the same guess. Leave a checkable result and the first unresolved issue.

**Trap.** A worker counts only the final successful attempt. Discarded candidates and repeated reviews still consumed the budget.

### When an approval may have gone stale

> Match the current action, destination and exact version to the latest approval. Check for a later restriction and any action already in flight. If they conflict, hold the affected step and continue independent work. Do not replay an uncertain delivery.

**Trap.** The user approved sending a draft. A later edit added a new attachment. The old approval never covered that attachment.

### When you ask what you missed

> Review [time window] across [authorized sources]. Find direct questions, commitments and decisions still waiting for me. Check later replies, corrections and completed work before listing them. Separate what I owe from what the agent owes. Flag any source you could not inspect. Make no changes.

**Trap.** A proposed price appears in an unsent application. A summary treats it as a paid offer from someone waiting for an answer. Check who wrote it and which way it traveled.

### When the agent wants to add another permanent rule

> Try the proposed instruction against the current one on a fresh task. Include a case where doing nothing is right. Verify which instructions each run actually loaded. Compare the delivered work and recommend keeping, narrowing or dropping the change.

**Trap.** The old rule still loads from a parent folder. Both runs use it, even though the experiment calls one version minimal.
