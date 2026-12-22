# A project wiki that survives a handoff

Use search or retrieval-augmented generation (RAG) for a one-off question or a value that changes every hour. Build a small Markdown wiki when several sessions keep piecing together the same answer from different sources. Start with one recurring question.

## Compile an answer

1. Keep original material in `sources/` within its existing access boundary. Record the source, version, date and precise location. For restricted material, keep an authorized pointer instead of copying it into a shared page.
2. Write one page per question in `wiki/`. Lead with the answer and its scope. Link each factual claim to a source section, line or test result. Date the last check. Label guesses **unverified** and keep them out of instructions.
3. Link related pages both ways. In `wiki/index.md`, group links by the questions people ask. Include a link to `wiki/contradictions.md` and flag pages with unresolved conflicts.
4. When a source changes, follow its incoming links. Mark dependent claims **stale** until checked against the new version. Update the affected pages and index together. A second summary of the same source adds no independent evidence.

## Keep disagreements visible

If a guide says retries last a day and the deployed setting says an hour, record both claims, their dates, versions and links. Flag the conflict on the answer page. Check whether the sources describe different environments. Record who will verify the live behavior and how. Leave the answer open until that check runs. Preserve the resolution, evidence and date so an older guide cannot silently revive the claim.

## Resume after compaction

The [handoff ledger](handoffs.md) tracks current work, decisions, blockers and the next check. Link from the ledger to the wiki for background, and from a wiki decision to its supporting record. On resuming, read the ledger first, follow just the relevant links and recheck changing facts at the source. A wiki entry cannot grant permission, close a blocker or prove a test still passes.
