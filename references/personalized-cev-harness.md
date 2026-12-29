# Personalized CEV, Capability-Absorption Harnesses, and Frontier Model Upgrades

When a stronger frontier model lands, most teams either rebuild from scratch
or let the new model drift over bloated old prompts and break working systems.
This guide defines the model-agnostic architecture for capturing an owner's
real intent (Coherent Extrapolated Volition, or personalized CEV), keeping
parallel lanes pre-wired as capability-absorption harnesses, and executing a
safe, proof-backed Day-0 upgrade whenever a stronger model drops.

## 1. Explicit Value Profiles Beat Guessing From Raw Logs

Passive preference inference from raw chat history degrades under context rot
and blends reactive frustration with deliberate strategy (published evaluations
show explicit structured value profiles outperform passive log guessing by
roughly 28 percentage points, ~72.6% vs ~44.7%).

Pin a short, explicit **Root Value Profile** per lane containing:

1. **Objective function:** What real-world outcome wins (views, retention,
   revenue, shipped builds, bug payouts), not internal checklist scores.
2. **Named top real benchmark:** The strongest real human competitor or master
   in that lane.
3. **Explicit trade-off weights:** Which quality floor never bends, which
   resource stays protected for priority #1, and what counts as noise.
4. **Hard external approval walls:** Separate local execution from the five
   locked external walls (spending real money, live public posting or sending
   to people, account or billing changes, exposing private machines to the
   internet, and genuine business or creative forks).

Inside authorized local work, extrapolate and execute downstream steps without
stopping to ask permission (Zero-Ask Local Action Law). Never treat helpful
local docs, fixes, or test upgrades as external approval walls.

## 2. Capability-Absorption Harnesses (Multi-Lane Convexity)

Textbook advice tells solo builders to kill 4 of 5 projects to stay focused.
When baseline overhead is already covered and agents do the heavy execution,
each pre-wired lane (live accounts, clean distribution pipes, deterministic
negative controls, and verbatim failure history) acts as an asymmetric
**capability-absorption harness**.

- **Protect priority #1 resources:** Keep primary GPU or scarce compute locked
  to the flagship milestone so side lanes never stall #1.
- **Keep wired lanes warm, not dead:** Maintain each lane's clean manifest,
  tests, and pipes so the moment a stronger frontier model crosses a
  capability overhang, every lane can ignite cleanly on an isolated branch
  instead of starting from zero.

## 3. Per-Lane Wake-Up Manifest (`WAKEUP-MANIFEST.json`)

Every active lane maintains one compact, conflict-free manifest checked by
`scripts/wakeup_manifest.py` so a new frontier model reads exact truth instead
of stale chat summaries:

```bash
python scripts/wakeup_manifest.py validate path/to/WAKEUP-MANIFEST.json
```

Required top-level fields:

- `lane_id` and `priority_rank` (integer >= 1)
- `root_value_profile`: `objective`, `competitor_benchmark`,
  `tradeoff_weights`, and `external_walls` (non-empty list)
- `wired_pipes`: `endpoints`, `storage_rules`, and `health_probe_cmd`
- `negative_controls_and_kills`: `killed_concepts_ref`, `rejected_hashes`,
  and `regression_cmd`
- `corpus_recall`: `fts_query_filter` and `include_voice_transcripts` (boolean)
  so verbatim spoken and typed corrections load without summary loss
- `backup_baseline`: `backup_dir`, `manifest_sha256`, and `rollback_cmd`
- `ignition_protocol`: `branch_prefix`, `speedrun_cmd`,
  `blind_council_min_score` (>= 8.5), and `verifier_diff_family` (`true`)

Exit codes: `0` valid manifest, `2` missing required fields or weak guardrails.

## 4. Backup-First Day-0 Frontier Upgrade Protocol (Zero-LARP)

Run these four steps in exact order whenever a stronger frontier model lands:

### Step 1: Backup-First Baseline (Before Touching Production)

Snapshot every active repo (`git bundle` + baseline tag), every SQLite or
state database (online backup API, never raw mid-write copies), configs, and
scheduled tasks into a timestamped backup directory with a verified
`MANIFEST.sha256` and tested rollback command. Zero lines of live production
code change until the backup manifest verifies clean.

### Step 2: Fanned-Out Live Surface Click-Through Audit

Never trust a code diff or summary note claiming a surface is "fixed." Fan out
fast, low-cost verifier subagents across every live web UI, mobile app, and
output surface paired against the owner's verbatim frustrated-prompt corpus:

- Open the actual running app and click every sidebar item, tab, filter,
  button, thumbnail, timestamp, and audio/video control.
- Capture real rendered screenshots (`1440px` desktop + `390px` mobile +
  connected phone screen proof where applicable) and inspect them directly.
- Log every duplicate old/new version, broken image, missing timestamp, wrong
  sort order, or dead input stream as a hard P0 defect to fix on an isolated
  branch and re-verify visually.

### Step 3: Negative-Control Replay and Cold Blind Cutover

1. Replay historical failure escapes against the upgraded branch. Every known
   bad input MUST fail closed (exit non-zero).
2. Run a cold cross-family blind council (`verifier != writer`, both viewing
   orders, both options allowed to lose) pitting the upgraded branch against
   the backed-up baseline and top real rival (`>= 9.0/10` or outright #1).
3. Cut over one lane at a time with automated health verification, keeping the
   verified backup intact for instant rollback.

### Step 4: Proof-Backed Day-0 Executive Brief (Anti-Sycophancy)

Have the upgraded model produce one plain-English 1-month, 3-month, and
12-month intent and execution brief (passing `scripts/voice_gate.py` and
`scripts/visual_slop_gate.py` if rendered as a PDF or deck):

- State what the model understands the owner's real vision, constraints, and
  trade-offs to be, challenging hype or fragile assumptions directly.
- Pair every claimed fix with its executed test receipt, backup SHA-256, or
  verified live screenshot path.
- Mark anything not yet executed in real runtime as `UNVERIFIED` instead of
  promising it as done.

## 5. Anti-Sycophancy Guarantee

An upgraded model is still vulnerable to flattery and self-grading bias. Only
four checks cannot flatter you: deterministic negative controls that exit
non-zero on past bugs, real rendered surface inspections, cold cross-family
blind comparisons where both sides can lose, and real external metrics.
