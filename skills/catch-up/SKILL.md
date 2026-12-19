---
name: catch-up
description: Trigger this if the user says "catch up", "catchup", "catch me up", "where are we on this", or "resume this thread", with or without a project name. Stacks in one sentence with other skills, such as "catch up, then full stop".
---

# Catch Up

Get the user back into old work in 15 seconds, or clear it out if it is dead, without them leaving the chat they are in. Works for code (branches, PRs) and non-code work (renders, cuts, drafts).

## Where it runs

Run the steps in the thread that owns the work. From one coordinator chat ("catch up", "catch up <project>"), the user stays put: find the owning thread or threads, run this skill inside each (one writer per repo), check what comes back yourself, and answer in that one chat. With no project named, sweep every thread gone quiet. Never send the user to another thread.

## Authority

- **Narrow starter setup** (no rule grants local autonomy): look freely. Ask plainly before closing, commenting, force-pushing, deleting, or cancelling anything.
- **Local authority already granted:** "catch up" authorizes closing this work's own PRs and issues, one handoff comment, rebasing its branch, cleaning up what it started, and settling its thread.
- **Always:** never merge, never close someone else's PR, never publish, spend, or contact anyone beyond that one comment.

## 1. Check live reality first

Never answer from chat memory. Fetch the latest remote and read the real state:

- **Code:** Is our PR merged or closed? Does the problem still exist on the default branch? Is someone else's fix further along?
- **Other work:** Does a newer file, cut, or draft replace ours? Did the user approve, reject, or correct it since?
- **Both:** Which schedules, watchers, and processes did this thread start, and are they still running?

Choose **DROP** only on clear evidence. A borderline call is **CONTINUE**.

## 2A. DROP -- close, notify, clean up, settle

1. **Close** our own open PRs and issues with a one-line reason. If someone else's open PR replaces ours, leave the shared issue to theirs and tell that PR once that ours (linked) closed in its favor.
2. **Clean up** only what this task started, by recorded handle (task ID, checked process ID, branch name). Never by port, process name, or pattern. Leave the user's uncommitted files alone and list them.
3. **Cancel stale schedules.** Disable every recurring job, cron, reminder, and PR watch scoped to this thread and confirm each is gone. A settled thread must never wake itself up.
4. **Settle** the thread last (in T3 Code: `unwatch_pull_request`, then `t3_thread_organize` with `settle`) and give a two-line receipt. If any step failed, report it and leave the thread open.

## 2B. CONTINUE -- refresh the idea, then summarize

1. **Check drift in meaning, not just in files.** Read what changed on the base branch since we split, and the user's latest correction. A changed API or goal can break work that still rebases cleanly.
2. If the goal holds but the approach no longer fits, stop before pushing and put the smallest credible rewrite in the summary.
3. Otherwise bring it current. Code: rebase onto the fresh base, compare with `git range-diff`, run focused checks, and push with `--force-with-lease`. Other work: reconcile it against the current files and re-run its check.
4. Keep useful PR watches alive.

Reply with exactly four short bullets per live piece of work, recommendation first, no wall of text. From a coordinator chat, add one line per thread dropped and settled.

- **What this is:** one sentence on the goal and why it still matters.
- **Where it's at:** link or path, what exists, live check and review state.
- **What's left:** one to three real blockers.
- **Next step:** one action or one decision.
