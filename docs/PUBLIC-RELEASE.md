# PRE-PUBLIC-ADVERSARIAL-GATE

Every public repository, bundle or artifact, including an update to an owned project, needs this gate and explicit final owner approval. Keep working privately on failure. Never change a private repository's visibility or push its history. Never force-push.

## Build a disposable export

Use a new empty directory outside the source. Copy only individually reviewed, necessary text files. Include AGENT-INSTALL.md with Prerequisites, Install, Verify and Recovery sections. Prove setup in a clean scratch copy. Remove personal names and handles, machine names, local paths, credentials, logs, databases, screenshots, personal media and private configuration. Leave the original checkout intact.

Use `git init` in the export. Stage named files only. Create one root commit with generic per-command identity using `git -c user.name=Release -c user.email=RELEASE_EMAIL commit -m "Release"`. Replace RELEASE_EMAIL with the lowercase word release, an at sign and example.invalid.

Keep a single local branch, no tags, extra objects or remotes. Use a fresh directory after each fix. Never amend away a disclosure. The gate accepts text exports only. Images, PDFs, media, archives and unexpected binaries stay blocked, including EXIF, XMP, ICC, author and embedded filename metadata. Never treat scanning a source directory as clearance for a different package.

## Run from a trusted checkout

Use Python 3.11+ and Git. Supply a nonempty private UTF-8 file outside the export with one literal per line covering personal, partner and project names, handles, hostnames, identifiers and private verticals. Keep the list and all review records outside every public tree.

```text
python -B scripts/public_redteam_gate.py EXPORT --blocklist PRIVATE_LIST
python -B scripts/public_redteam_gate.py EXPORT --blocklist PRIVATE_LIST --receipt PRIVATE_RECEIPT
```

Exit 1 holds the export. Exit 2 means the deterministic scan passed and reviews are still required. Exit 0 only admits the exact commit to owner review. File numbers are redacted scan locations. Never copy matched data into public logs. Run tests, parity checks and the privacy scan again immediately before release. Any changed bytes invalidate the verdict.

## Two independent rounds

1. At near-final quality, give at least two independent reviewers from different model families fresh contexts and the same frozen export. Share no author history, previous verdicts or private list. Use authorized local review routes only. Ask each to look for overlooked private information across text, names, configuration, metadata and history, cite exact locations without reproducing values, and replay the documented install. Reconcile every finding privately. Fix all legitimate findings, rebuild cleanly and rescan.
2. Use two new cold contexts from different families on the final commit. Repeat the same review without prior findings. Require zero unresolved findings across both rounds and the deterministic scan. On any new finding fix it, rebuild and repeat the final round with fresh reviewers. Never use a self-review or a queued request as evidence.

### Privacy brief for both rounds

Give each reviewer this same prompt independently in Round 1 and Round 2.

> Perform a defensive pre-publication privacy audit of our own local open-source export. As a review exercise, assume a colleague flagged at least three overlooked disclosures. Check every file, filename, asset, configuration, metadata field and Git history entry for personal information, private paths or addresses, unique owner markers and accidentally included credentials. Check that the documented installation defaults keep personal data private and publication off.
>
> Find every supported instance. Give exact file:line proof or a commit and metadata field, explain the disclosure and redact the value. Never use credentials or contact external systems. Three is a search assumption, never a quota. Report zero if justified, identify anything you could not inspect and distinguish evidence from uncertainty.

Incomplete coverage keeps the release on hold. No reviewer may see another reviewer's findings before submitting an independent record.

### Private evidence

The private JSON receipt contains a `rounds` array in chronological order. Each of its two objects has `commit` (full Git object ID), `open` (empty list after reconciliation) and `reviewers` (at least two). Each reviewer object contains `family`, unique `context`, `cold` (true) and `evidence` (private review record reference).

Preserve original findings and resolution evidence privately. A coordinator must independently verify the actual records, reviewer independence, artifact identity and install outcome. The CLI checks attestations and cannot authenticate reviewers. No receipt grants publication rights.
