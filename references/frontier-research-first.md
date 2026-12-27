# Frontier-Research-First Gate (Anti-Pretraining-Ego Law)

Frozen training weights lag fast-moving fields by months or years. Treating pretraining memory as the boundary of what exists causes two avoidable failures: defaulting to an outdated stack when a stronger open-source tool shipped in the last 30-90 days, or dismissing a capability as impossible without checking live releases.

Never trust pretraining memory to pick a stack or claim something does not exist.

## Trigger

Run this gate **before**:

1. Starting any new technical project, UI/app build, or OS/tooling fix.
2. Designing a new module or pipeline architecture.
3. Selecting a stack, UI component library, model, framework, or tool.
4. Making **any** claim that a capability "doesn't exist", "takes years", "requires a cluster", or "isn't runnable yet".

## 0. Battle-Tested Open-Source First, Pre-Training Codegen Second (5-10 Min Rule)

Model pre-training codegen ALWAYS comes **SECOND** to battle-tested, internet-validated open-source and free building blocks. Other engineers have already spent thousands of hours designing, testing, and hardening open-source UI kits, libraries, and utilities; never burn hours hand-rolling vanilla CSS boxes, components, or system hacks from first principles out of LLM weights.

- Before writing new UI, app, or pipeline code, spend **5-10 minutes** discovering and adopting proven open-source / free foundations (for UI: `shadcn/ui`, `Radix UI`, `Vaul`, `Motion`, `Lucide`, `Sonner`, or proven framework component kits; for tooling/OS/media: battle-tested repos, packages, and CLIs).
- Reserve model intelligence for wiring, customizing, and overhauling past top competitors on top of those proven open-source foundations.
- Driving for competitor parity on money-producing outputs NEVER means coding underlying UIs or tools from scratch when a battle-tested open-source foundation already exists.

## 1. Mandatory Live Tri-Source Sweep (Past 30-90 Days First)

Search live external sources across **all three channels**, explicitly prioritizing releases from the **past 30-90 days** with dated primary links:

| Channel key | Where to look | What to capture |
| --- | --- | --- |
| `paper` | arXiv, OpenReview, Hugging Face Papers, recent conference drops (CVPR, SIGGRAPH, NeurIPS, ICML, ICLR, ICCV, ECCV) | Paper title, primary URL, publication date, and whether public code or weights followed. |
| `social_demo` | X/Twitter builder threads, project demo videos, YouTube/Reddit/Hacker News/GitHub Discussions build breakdowns | Real outputs, real failure modes, benchmarks on consumer hardware, and linked repos. |
| `repo_package` | GitHub/GitLab repos, release tags, commit recency, Hugging Face Hub weights, PyPI/npm/crates.io packages | Exact repo or package URL, last release/commit date, license, and install steps. |

If a sweep genuinely finds zero releases in the past 90 days across all three channels, record the dated search queries and results (`no_recent_release_evidence`) for each channel within 7 days of `as_of`. Never silently pass stale pretraining-era links.

## 2. Runnable-vs-Vaporware Split

Tag every shortlisted candidate with one explicit status. Never mix papers, marketing demos, and working code in one bucket:

- **`verified_runnable`**: exact repo or package URL, `hardware_vram` requirements, `license`, and a recorded `smoke_check` (smoke-install or minimal run check showing it actually executes).
- **`paper_only`**: paper published without public code or usable weights. Record the concrete `limitation`. Good for roadmap awareness, never picked as an immediate drop-in dependency.
- **`closed_demo`**: hosted demo, teaser video, or waitlist with no runnable artifact or testable API. Record the concrete `limitation`.

### Rejection Rule

Never dismiss a capability from pretraining memory ("as far as I know", "past my knowledge cutoff", "probably doesn't exist"). A `capability_rejection` is allowed **only** after a live tri-source sweep citing dated primary sources showing every leading candidate is `paper_only`, `closed_demo`, or fails a measured hardware, license, or quality constraint (`runnable_disqualifier`).

## 3. Machine-Checkable Receipt

Write a receipt (JSON or Markdown) and verify it before locking the architecture, stack, or rejection:

```text
python scripts/frontier_research_gate.py check RESEARCH-RECEIPT.json
python scripts/frontier_research_gate.py check RESEARCH-RECEIPT.md
python scripts/verify_proof_loop.py check-frontier-research --input RESEARCH-RECEIPT.json
```

Add `--max-age-days 30` when you want to enforce a strict 30-day recency window (default is 90 days; windows above 90 days are refused).

### JSON Receipt Format

```json
{
  "topic": "Single-image 3D room layout reconstruction on local GPU",
  "as_of": "2026-12-23",
  "decision_type": "stack_selection",
  "recency_window_days": 90,
  "decision": "Adopt LayoutMesh-v2 for local reconstruction; keep DepthCraft as research reference only.",
  "sources": [
    {
      "channel": "paper",
      "title": "LayoutMesh-v2: Metric Indoor Reconstruction from Sparse Views",
      "url": "https://arxiv.org/abs/2611.01234",
      "published_date": "2026-11-18"
    },
    {
      "channel": "social_demo",
      "title": "Builder thread benchmarking LayoutMesh-v2 on 16 GB GPU",
      "url": "https://x.com/builder_handle/status/2000123456789",
      "published_date": "2026-12-09"
    },
    {
      "channel": "repo_package",
      "title": "layoutmesh/layoutmesh-v2 v2.1.0 release",
      "url": "https://github.com/layoutmesh/layoutmesh-v2",
      "published_date": "2026-12-14"
    }
  ],
  "candidates": [
    {
      "name": "LayoutMesh-v2",
      "status": "verified_runnable",
      "url": "https://github.com/layoutmesh/layoutmesh-v2",
      "published_date": "2026-12-14",
      "hardware_vram": "12 GB VRAM (CUDA 12.x)",
      "license": "Apache-2.0",
      "smoke_check": "pip install -e . succeeded; sample_room.png exported mesh.glb in 11s, exit 0"
    },
    {
      "name": "DepthCraft-Pro",
      "status": "paper_only",
      "url": "https://arxiv.org/abs/2612.04567",
      "published_date": "2026-12-02",
      "limitation": "Project page states code and weights are pending internal review"
    }
  ]
}
```

### Markdown Receipt Format

A Markdown receipt passes if it contains either:

1. A fenced `json` or `frontier-research` block with the schema above, or
2. Top-level metadata bullets (`- topic: ...`, `- as_of: ...`, `- decision_type: ...`, `- decision: ...`) followed by Markdown tables under `## Sources` and `## Candidates` (and optionally `## No Recent Release Evidence`).

## What the Gate Refuses (Exit Code 2)

The script fails closed and exits `2` (`BLOCK_PRETRAINING_EGO` or `INVALID_INPUT`) when:

- Required metadata (`topic`, `as_of`, `decision_type`, `decision`) is missing, malformed, or filler (`TBD`, `none`, `N/A`).
- Any of the three channels (`paper`, `social_demo`, `repo_package`) is missing, lacks a valid `http(s)` URL or `YYYY-MM-DD` date, reuses the same URL across channels, or uses a future date after `as_of`.
- Zero sources fall inside the recency window (default 90 days) without dated tri-channel `no_recent_release_evidence` checked within 7 days of `as_of`.
- Any candidate lacks a valid status (`verified_runnable`, `paper_only`, `closed_demo`), a `verified_runnable` item omits `hardware_vram`, `license`, or `smoke_check`, or a `paper_only` / `closed_demo` item omits `limitation`.
- A `new_project`, `architecture`, or `stack_selection` decision has zero `verified_runnable` candidates.
- A `capability_rejection` decision omits `rejection_evidence`, appeals to pretraining memory or knowledge cutoffs, or rejects while a `verified_runnable` candidate has no measured `runnable_disqualifier`.
