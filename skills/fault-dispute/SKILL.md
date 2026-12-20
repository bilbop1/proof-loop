---
name: fault-dispute
description: Investigate "whose fault was this?" after a real regression, repeated miss or owner fault callout. Skip trivial typos.
---

# Find the cause and prevent a repeat

1. **Collect blind testimony.** Save each account independently before either side sees the other's statement. The coordinator quotes the exact prompt or charter sent and identifies what it missed. The worker quotes the exact brief received and identifies where execution drifted or a gap blocked it. Each cites evidence and chooses a root cause. Reject apology filler from either side.
2. **Resolve differences.** If the accounts disagree or both claim 100% blame without evidence (sycophancy collapse), dispatch a cold third-party referee using a fast high-context reviewer. Give the referee ONLY the literal sent prompt and raw tool/git trace. Withhold testimony and proposed verdicts. Require a cited ruling. Recollect invalid testimony blind and retain the referral requirement.
3. **Close with one permanent fix.** Land and verify one regression test, gate, skill update or code correction. Report the cause, evidence and exact change. An apology cannot close the case.

## Private case record

Run `python scripts/verify_proof_loop.py check-dispute --input case.json` from the repository. Keep the packet local. Exit 2 means hold. Check the source records yourself for accuracy and independence.

- Use distinct `coordinator_id` and `worker_id`. Both `coordinator` and `worker` objects require `blind: true`, literal `prompt`, a factual `finding`, `evidence` and `bucket`. Cite the sent prompt for the coordinator and raw trace for the worker using `file:line` or `git:commit-hash`.
- Set `needs_referee` to true for any disagreement or earlier collapse, otherwise false. Different prompts or buckets always require review. Include distinct `referee_id`, `referee_cold: true`, `referee_evidence` and `referee_bucket` for a ruling.
- Final `bucket` must match the ruling or both accounts. Use only `coordinator_brief_gap`, `worker_execution_miss` or `harness_or_gate_bug`. Give one `fix_type` (`test`, `gate`, `skill` or `code`) and the specific `fix_target` changed.
