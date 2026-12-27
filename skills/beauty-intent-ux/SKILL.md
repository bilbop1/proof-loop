---
name: beauty-intent-ux
description: Trigger on every "ui", "ux", "gui", "app", "widget", "popover", "tooltip", "button", "chip", "spinner", "layout", "web page", or "micro-interaction" request. Amplifies implicit user beauty-intent into tactile, poppy, physically motivated craft with spring ease-in-out motion, clear affordance copy, zero sterile default slop, live interactive FPS/chaos testing, and real-browser visual proof.
---

# Beauty-Intent & Tactile UX Craft

## Why Models Miss Beauty-Intent

Most models treat a UI/UX request like a compliance ticket: flat strings, sterile linear `animate-spin` circles, and instant `display: block` teleports. Every functional test passes, yet the interface feels dead. That failure is **Compliance Without Amplification**.

Humans describe the *mechanism* and assume the craftsperson shares their sense of beauty: Apple Dynamic Island / Linear / Teenage Engineering / Blackmagic Camera tactility, quiet matte restraint, spring ease-in-out motion, bounded scrollability, and zero clutter. Amplify beauty-intent automatically on Turn 1 without waiting to be asked.

## The 7 Non-Negotiable UX Craft Laws

### 1. Name the Felt Target Before Coding
Write a 1-line **Felt Target** first (for example: *"poppy, spring-settled, self-evident, zero-jitter, smoothly scrollable"*) and upgrade every primitive against that bar instead of framework defaults.

### 2. Human Spring & Ease-In-Out Physics (Zero Linear Slop)
- **Hard ban** on constant-speed `linear` spinners (`animate-spin` on a bare border circle) and instant zero-duration popover/tooltip teleports.
- **Tactile spring pop:** entrances use `cubic-bezier(0.34, 1.56, 0.64, 1)` (`180-260 ms`, subtle scale + Y travel); settles use `cubic-bezier(0.22, 1, 0.36, 1)` (`160-240 ms`); `:active` press compresses subtly (`scale(0.97)`).
- **Loading & dwell wheels:** expressive SVG ring with smooth `stroke-dashoffset` sweep, organic ease-in-out rotation, and clean unwind if interrupted mid-dwell.

### 3. Human Affordance Copy & Author Voice
- Use direct 2-4 word human cues (`"Hover to transcribe"`, `"Convert to text"`, `"Copy"`, `"Dismiss"`). Never leak internal state names or developer jargon onto user controls.
- Any user-attributed public copy (bios, taglines, captions, headlines) MUST pass `scripts/voice_gate.py` (`exit 0`) first.

### 4. Material Depth & Quiet Restraint
- Calm neutral resting chrome, crisp `1px` edge definition, grounded multi-layer shadows, and optical padding; let the active interaction carry the pop.
- **Hard ban** on glowy `shadowBlur` cheese, unsolicited violet gradients, heavy glassmorphism mud, stacked pill clutter, and floating KPI HUD overlays.

### 5. Bounded Scroll, Hover-Bridge & Viewport Safety
- Cap scrollable popovers/lists (`max-height` + `overflow-y: auto` + smooth scroll-fade hint), preserve a `120-180 ms` hover-bridge grace window so moving from trigger to popover never collapses it, clamp against viewport edges (`CLS = 0`), and verify BOTH dark and light themes.

### 6. Multi-Input & Reduced-Motion Dignity
- Pair hover interactions with click/tap/keyboard paths (`:focus-visible` rings, `>= 48px` mobile touch targets) and honor `@media (prefers-reduced-motion: reduce)`.

### 7. Mandatory Pre-Addended `V1 -> V2 (+Add) -> V3 (-Cut) -> Live Chaos Drive -> Cold Blind V4` Forge
NEVER ship V1 directly to the user's phone or desktop screen! Every UI, GUI, web app, or mobile terminal build MUST complete this forge before surfacing:
- **Stage 0 -- Top-0.1% Competition Lock:** Benchmark against shipping category leaders (Blackmagic Camera, Halide/Kino, Elgato Prompter, Linear, Teenage Engineering, Apple HIG). **Fail-closed ban on internal dev/agent jargon** (`"Lane A"`, `"Lane B"`, `"Blocker Card"`, `"Tab 1"`, `"Two-Gate"`, `"Pre-Vis Engine"`, `"Compliance Badge"`).
- **Stage 1 -- V1 Baseline (`v1_*.png`):** Save strictly as negative anchor -- never ship V1.
- **Stage 2 -- V2 Forced Additive (`+Add`, `v2_*.png`):** Push hardware tactility, ergonomics, spring motion, and real live data past V1.
- **Stage 3 -- V3 Forced Subtractive (`-Cut`, `v3_*.png`):** Own-eyes inspect V2 and cut 30-40% of visual noise (redundant borders, pill clutter, walls of text, wrapped navs, dead buttons).
- **Stage 4 -- Live Interactive Driving & Runtime FPS Gate:** Static PNGs never certify an interactive app. Actively play/drive every mode in a real browser and fail closed on choppy playback (`rAF < 50 FPS`, `> 3%` dropped frames, `> 100 ms` main-thread stalls, missing HTTP `206` streaming), broken reload persistence, offline crashes, or dead controls.
- **Stage 5 -- Cold Both-Order Rival Design Director Blind Gate (`>= 8.5/10`, `v4_*.png`):** Independent judges from separate model families score anonymized both-order captures (`>= 8.5/10`, `would_ship: true`, `0` P0 across dark + light + mobile/desktop) before deployment.
