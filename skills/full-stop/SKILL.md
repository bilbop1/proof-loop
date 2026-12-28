---
name: full-stop
description: Trigger this if the user says "full stop", "finish this up", "get this ready to merge", or "get this ready to ship" about one scoped task, with or without a project name. Stacks in one sentence with other skills, such as "catch up, then full stop".
---

# Full Stop

Finish one task at a green unmerged PR or checked private draft. Leave final approval to the user.

## Where it runs

Run the steps in the thread that owns the task. From one coordinator chat ("full stop <project>"), the user stays put: hand the task to the owning thread (one writer per repo), check the returned proof yourself, and give the handoff in that one chat. Never send the user to another thread.

## Hard stop at the outside world

- Never merge, enable auto-merge, join a merge queue, or push to the default branch. Disable auto-merge at start and before each push.
- Never publish publicly, send, post, spend money, or change an account without the user's explicit approval for that exact action.
- **Narrow starter setup** (no rule grants local autonomy): ask plainly before the first commit, `git push`, or PR. **Local authority already granted:** commit, rebase and push this branch. Public pushes require the release gate and explicit final owner approval.

## Steps

**Auto-pivot.** Local quality HOLD, NO-SHIP or audit failure locks the reject. Fix or switch approaches and independently retest in the same run. Switch after three misses. Test and remove obsolete local clearance rules within scope.

1. **Pin the scope.** Say in one sentence what done means. If the goal is ambiguous, ask once, recommendation first.
2. **Finish the change.** Branch off if on the default branch. Make the smallest change that solves the goal. Prefer deleting or narrowing code over adding helpers.
3. **Prove it.** Test the actual result. Run a known-bad sample or revert the fix and confirm the check fails.
4. **Get an independent look.** A reviewer who did not build it reads the result. For creative or high-risk work, run a `blind test` without being asked: unlabeled, both orders, against the strongest real alternative, either side allowed to lose.
5. **Stop review creep.** Fix real findings locally. Ask before changing direction. Hitting a round limit is not approval.
6. **Package it.** Code: rebase onto the latest default branch, open a real PR with a short problem and fix summary plus a verification note, and watch checks until green (in T3 Code: `watch_pull_request`). Other work: save a private draft with everything it needs to ship.
7. **Stop at the gate.** Confirm live that the PR is open, mergeable, green, and has auto-merge off, or that the draft is complete and still private. Hand off.

## WIP lock on pushback

If the user disagrees, asks for changes, or questions the result in any way, lock it before investigating or editing:

1. Convert the PR to a draft (`gh pr ready --undo`) and prefix its title with `WIP:`. For non-code work, mark the draft not ready.
2. Confirm auto-merge is off. If it already merged or shipped, stop and report at once.
3. Remove `WIP:` and mark it ready only after the fix is pushed and proven again.

## Handoff

Report the link or path, readiness (ready / waiting on you / blocked), what the negative control caught, the independent verdict, open risks, and a plain confirmation that nothing was merged, published, or spent.
