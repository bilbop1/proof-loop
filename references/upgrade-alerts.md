# Recurring human decision

Run check-upgrades after pulling and at session end. For context-codification-fts5-v1,
ask whether to ENABLE or DECLINE a private searchable local prompt index. Explain
that it stores authorized prompt text locally and refreshes project notes. Silence
means pending. Do not collect anything before explicit acceptance.

Only after the human decides, run python scripts/verify_proof_loop.py check-upgrades
--project PATH --context-decision accepted (or declined). This records the choice
and timestamp in .proof-loop/upgrade-decisions.json. Keep it local. Acknowledgment
is insufficient. Acceptance does not itself install a collector. Follow the
context-codification guide and validate the private outputs separately.
