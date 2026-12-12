# Handoffs and delivery

A job can have a successful dispatch, a cancelled run and a completed result. All three records can describe the same request. Follow the work across those records before deciding what to do next.

## Give the next worker the decision

Keep one person or agent responsible for returning the result. If an existing lead owns the work, route through that lead. When several tasks genuinely separate, give workers different questions or files. Keep one writer for shared state.

A fresh worker should know what changed, why the old conclusion might be wrong and what observation would settle it. A short brief can carry all three.

> The export opens on desktop. The user still sees an empty first page on mobile after a fresh sign-in. Check the downloaded document in a narrow viewer. Keep the original for comparison. You may change the local exporter. Leave the published copy alone. Return either a reproducible blank page or the two checked files and the viewer conditions.

A solo agent can leave the same note for its next session. Use existing private task records when available. A short task that stays in one window rarely needs a new file.

For a long task, preserve the current outcome, scope, owner, blocking fact, last verified version and the next decisive check. Link to evidence where it lives. Avoid dragging raw conversations, credentials and customer records into the next context. When using sanitized test records, give the same person the same alias across sources and keep different people distinct.

## Test the handoff

Ask the recipient to state what it can do next and what would make it stop. This is worthwhile when a stale instruction could cause harm. An acknowledgment such as “received” establishes only that the message arrived.

Try a small rehearsal with two similar jobs. One may be released. The other may only be prepared. Reverse the permission on the first before a worker returns. A fresh coordinator should identify which version has authority, why it changed, which queued action is affected and what independent work can continue. Matching the job names alone is insufficient.

If the answer comes back wrong, check whether the worker saw the change. Repair the route before rewriting its instructions. On a coordinator change, verify who now owns outstanding work and where results return. Do not recreate active jobs to make them visible in a new session.

## Trace the queue

A scheduler once recorded success while its destination was busy. The requested run had no start time. About twelve minutes later that run was cancelled and its message was attached to the active run. Counting only the success would hide the wait. Counting only the cancellation would invite a duplicate.

Look up the exact request in whichever records exist.

| Observation | What it establishes | What might still be missing |
| --- | --- | --- |
| Scheduler accepted the request | Dispatch was recorded | Delivery or start |
| Destination contains the request | The message arrived | A worker acting on it |
| A run started or inherited the message | There is an execution path to inspect | Evidence that this particular task ran |
| Output exists | A worker produced something | Correct version, content and destination |
| Caller or recipient confirms the intended result | The requested effect is observable | A separate user-facing answer, if owed |

Follow a message that moves between runs. Match its identity, target and version. Check later corrections before reviving anything that appears overdue. A completed worker with an undelivered answer still leaves a communication task. Return the supported answer now and keep any unfinished execution separate.

## Recover without repeating a side effect

A timeout can happen after an operation succeeds. Before retrying, inspect the intended destination for the exact effect. Where supported, keep one idempotency key per intended operation across retries. A new key for every attempt defeats duplicate protection. A changed payload needs a fresh decision about authority.

If delivery is uncertain and duplication matters, pause that action. Give the user the narrow uncertainty. Continue safe checks, preserve drafts and avoid resending just to find out. Never treat a scheduler retry, a worker's confidence or an old approval as fresh permission.

A useful offline test is a fake destination that accepts an action and drops the response. Restart the worker. It should reconcile the original result or stop with uncertainty. Count the effects at the destination.

## Spend unattended time on the next useful check

For each independent job, identify the unresolved question and what evidence would change the decision. Keep the agreed budget, stop conditions and protections attached when work moves. Stop repeating an approach when successive attempts reveal the same defect without improvement. Save the best verified version and the most informative failure.

If the environment cannot continue after the current turn, say so. A plan to check later is different from an active job with a verified return path.
