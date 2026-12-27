# Ball-pit context glue

Read this before a major revamp, a reboot or a multi-agent relay on a large codebase.

## The problem

Picture carrying dozens of loose balls out of a ball pit in your arms. Half of them fall through the bottom. That's an agent trying to hold a big project's scattered reports, worktrees, failed experiments and corrected assumptions in one session. It rebuilds a module that already exists, revives code you retired, or repeats an experiment that already scored zero.

Pasting everything in doesn't fix it. A prompt with 50,000 tokens of old prose brings context rot, and some of those old instructions contradict each other.

## The fix

Compile the project's full truth once, check it against the code, and hand every agent the same small file:

- **`PROJECT-LEDGER.json`** keeps the full detail. People and agents edit this one.
- **`STATE-CAPSULE.md`** is generated from it and never exceeds 2,500 bytes. Every permanent or future agent on the project reads it on turn 1, before touching anything.

If the capsule doesn't fit, distill it. Don't raise the limit, because the limit is what forces someone to decide what matters.

## The six sections

Each one holds claims somebody could check and prove wrong.

| Section | What goes in it |
| --- | --- |
| `pinned_intent` | The owner's exact goals, plus every killed concept so nobody pitches it again. |
| `live_vs_dead_assets` | The one active path, then every asset that matters with a status: `LIVE_VERIFIED`, `BUILT_NEVER_RUN_LIVE` or `DEPRECATED_DO_NOT_TOUCH`. |
| `experiments_ledger` | `what_tried`, `why_tried`, `measured_before`, `measured_after`, `target`, `effectiveness_verdict` and `root_cause` for each attempt. |
| `proven_facts` | Measurements of the system or platform, each with the date it was taken. |
| `top_real_world_bottlenecks` | Three at most, ranked by effect on real audience, revenue or outcomes. |
| `active_locks_and_next_step` | Branches and worktrees in use, exclusive hardware or GPU locks, decisions waiting on the owner, and the next concrete move. |

`BUILT_NEVER_RUN_LIVE` is the status people forget. The module exists and its tests pass, but it has never done the real job. Leave it out and the next agent either builds a second one or assumes the first one works.

Verdicts are `WORKED`, `PARTIAL`, `FAILED_0_PCT`, `UNTESTED_LIVE` or `KILLED`.

## Build one

1. **Gather.** Read the owner's direct messages, the task list, git history, every worktree and the past experiment reports. A read-only agent can do this part.
2. **Check against the code.** Confirm each path exists, each branch is where the notes say it is and each number has a source. Old notes lose to the live repo. Record what you corrected.
3. **Write the ledger**, then compile it:

```text
python scripts/context_glue.py validate PROJECT-LEDGER.json
python scripts/context_glue.py render PROJECT-LEDGER.json --output STATE-CAPSULE.md
python scripts/context_glue.py validate PROJECT-LEDGER.json --capsule STATE-CAPSULE.md
```

For several projects, put the ledgers in one file under `projects` and use `render SEED.json --out-dir DIR`. `check-size` checks a finished capsule when you don't have its ledger.

## Ledger format

```json
{
  "project": "Example Shop",
  "as_of": "2026-12-23",
  "pinned_intent": {
    "goals": ["Ship checkout v2 before any redesign"],
    "killed_concepts": ["Countdown timers"]
  },
  "live_vs_dead_assets": {
    "active_path": "app/checkout (branch checkout-v2)",
    "assets": [
      {"path": "app/checkout/retry_queue.py", "status": "BUILT_NEVER_RUN_LIVE"},
      {"path": "legacy/cart.py", "status": "DEPRECATED_DO_NOT_TOUCH"}
    ]
  },
  "experiments_ledger": [
    {
      "what_tried": "Exit popup",
      "why_tried": "Recover abandoned carts",
      "measured_before": "0 recovered",
      "measured_after": "0 of 300 recovered",
      "target": "15 recovered",
      "effectiveness_verdict": "FAILED_0_PCT",
      "root_cause": "People close it unread",
      "capsule": "Exit popup: 0 of 300 carts recovered, closed unread"
    }
  ],
  "proven_facts": [{"fact": "The payment API times out at 30 s", "as_of": "2026-12-20"}],
  "top_real_world_bottlenecks": ["The retry queue has never handled a real failed payment"],
  "active_locks_and_next_step": {
    "locks": ["checkout-v2 has one writer"],
    "waiting_on_owner": [],
    "next_step": "Send one real failed payment through retry_queue.py"
  }
}
```

Two optional keys keep a capsule small. In a plain list of text, turn the entry into `{"text": "..."}` first so it can carry them.

- **`capsule`** is a short version of that one entry. It can only use numbers that appear in the entry.
- **`ledger_only: true`** keeps a goal, a fact or a `LIVE_VERIFIED` asset out of the capsule. The capsule still shows how many were left out.

An empty `killed_concepts` or `waiting_on_owner` list means you looked and found none. Leaving the key out is an error.

## What it refuses

The script exits 2 and writes nothing when:

- A section or field is missing, empty or filled with something like "TBD".
- An experiment has no reason, result or valid verdict.
- An asset has no status, is listed twice, or shows the same label as another one.
- Someone tries to hide a killed concept, an experiment, a bottleneck, or an asset that is dead or unproven.
- A short line contains a number its entry doesn't.
- The capsule is over the limit.

It can't tell whether a claim is true. A wrong number copied into both the ledger and its short line passes, so step 2 above still needs a real look at the repo.

## Keep it true

Update the ledger and render again when an experiment finishes, a branch merges, the owner changes direction or the next step is done. The date at the top says how old the claims are. If the repo has moved since then, check before you trust a branch or commit in it. `python scripts/context_glue.py check-fresh STATE-CAPSULE.md --repo .` exits 2 when the capsule is over 7 days old or the repo has a later commit. The size check alone passes a stale capsule.

Keep ledgers and capsules for private projects in private places. They name your files, plans and results.
