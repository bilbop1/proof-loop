# Install and verify Proof Loop

## Prerequisites

Use Git and Python 3.11 or newer. Run `git --version` and `python --version` in a terminal. Use `python3` in place of `python` if that is the compatible interpreter. No service account or network access is needed for the self-check.

## Install

Start in the folder containing this guide. Keep the checkout intact. Run `python -B scripts/verify_proof_loop.py` before copying anything. To install for an agent, copy the complete verified tree except Git metadata and caches into its user skills directory under `proof-loop`. If a copy already exists, compare files and preserve local changes before replacing anything. Point the agent at the installed SKILL.md.

## Verify

From the installed folder run `python -B scripts/verify_proof_loop.py` again. Require exit zero and `PRIVACY_HITS: 0`. Run `python -B -m unittest discover -s tests` in a scratch copy. Ask the agent for a read-only First Win walkthrough. Confirm it stays within the selected folder.

## Recovery

If Python fails, locate a compatible installed interpreter and retry with its full path. For broken links or missing scripts, compare the installed tree against the verified source, restore missing files and rerun both checks. If failures persist, restore the previous copy and report the failing command and redacted diagnostic. Never bypass a failed check or install system packages silently.
