---
name: blast-radius
description: Trigger this if the user says "blast radius", "what could this break" or "unslop". Trace risky changes, prove the behavior that must survive and trim the diff. Stacks with "full stop".
---

# Blast radius

Start with the diff and the promise a caller depends on. Keep the current permissions. A review alone never authorizes edits or a release.

## Check the scope

From the project root, preflight a path or command with [edit_guard.py](../../scripts/edit_guard.py).

```sh
python scripts/edit_guard.py check-edit --allow-root src --target src/order.py
python scripts/edit_guard.py check-cmd --cmd "git diff --stat"
```

Both print JSON. Stop on exit 2. Repeat `--allow-root` for more folders. Use `--allow-scratch` only for literal delete targets below an existing disposable folder. This is a pattern check. It never executes commands or grants permission. Check shell expansions and aliases separately.

## Follow the failure

Pick the change with the highest cost if wrong. Name who would notice first and what they would lose. Follow the changed value through callers to its first visible effect. Check old data, retries, background jobs and external consumers where relevant. A search for a function name can miss a queued message or a saved file.

Write one testable invariant. For example, if a worker stops after saving an order but before acknowledging the job, replaying that job must leave exactly one order.

## Rate the evidence

Give each important claim the highest rung it actually reached.

1. **Claimed in prose.** No evidence. "Retries are safe" earns no credit.
2. **Cited at `file:line`.** Point to the write and the check that should protect it. A citation tells the next reader where to look.
3. **Traced failure path.** Walk the interruption, retry and second write. Show which branch prevents a duplicate and what happens if the check fails.
4. **Executed real code.** Use an isolated fixture and the real write path. Interrupt, replay, then count stored orders. Show the test catches a known bad case and passes on the candidate. Record the command, revision and observed result.

Hold shipment if a load-bearing invariant falls short of rung 4. Mark missing checks **NOT CHECKED** and name the smallest safe way to run each one.

## Subtract before adding

- Try removing the cause before adding another flag, wrapper or fallback.
- Migrate callers first. Check imports, published contracts and old inputs. Delete a dead API only after proving nothing supported needs it.
- Cut filler, generic praise, canned summaries and comments that narrate the next line. Keep the reason a surprising constraint exists.
- Read the smaller diff again. Rerun the failing case and one unaffected neighbor. Report what could break, the strongest evidence for each risk and what remains open.
