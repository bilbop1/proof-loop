# Hard Ban on Vibe-Gen and Code-Gen Graphics (Visual Slop Gate)

Never ship code-generated graphics, programmatic HUD boxes, or stock LLM
document layouts in any video, thumbnail, chart, title card, B-roll graphic,
media kit, or creator deliverable. Downstream channels and viewers spot
vibe-gen slop on frame 1 and click away.

## 1. Hard-Banned Visual Paradigms (Fail Closed)

Every item below is permanently banned across all channels, videos, decks,
and visual deliverables:

- **Programmatic HTML/CSS/Browser video overlays:** Headless browser
  screenshots (Playwright, Puppeteer, Selenium, Chromium) of dark-slate
  rounded cards, glass pills, Tailwind panels, or synthetic progress bars
  stamped onto video frames.
- **Code-drawn bitmap graphics and HUD overlays:** Raw `PIL.ImageDraw` boxes,
  `cv2.rectangle` bright frames, `matplotlib` charts dropped raw into videos, or
  FFmpeg `drawbox`/`drawtext` HUD cards pretending to be motion graphics.
- **Hand-coded LLM inline SVG "illustrations":** Multi-path inline `<svg>`
  cartoons, icons, mascots, or diagram art generated from model weights
  instead of real raster art, photography, or proven icon packs.
- **Fake 3D primitives over real scans or footage:** Code-generated cubes,
  slabs, benches, or cartoon props pasted over real 3D captures or video.
- **The stock AI document/PDF aesthetic:** Warm parchment/beige backgrounds
  (`#FAF7F2`, `#F5F0E8`) paired with serif italic display headlines, tiny
  all-caps monospace eyebrows (`PORTFOLIO // 2026`), 1px hairline grids,
  floating KPI chips, and heavy black footer bars.
- **Code-generated synthetic music:** Python/NumPy/MIDI/oscillator filler
  audio replacing real licensed tracks, real recordings, or native game audio.

## 2. Required Standard: Human-Motivated Studio Craft

Choose the real craft path that fits the medium and beats the top real human
competitor in that exact niche:

1. **Video overlays, title cards, and thumbnails:** Real captured footage or
   real photography with clean optical defocus + flat broadcast grotesque
   typography, OR purpose-built raster art / image-generation passes iterated
   through honest multi-round blind review against top real channels in the
   niche. Never bake HTML/CSS HUD cards onto video.
2. **PDFs, media kits, and pitch decks:** Clean modern editorial software
   craft (Figma / Canva / InDesign feel): crisp white `#FFFFFF` or intentional
   studio palette, clean human sans-serif typography, real high-DPI photos
   dominating the page, natural human filenames (never `V2` or `final_v4`).
3. **Interactive apps and web UIs:** Battle-tested open-source component kits
   first (`shadcn/ui`, Radix, Lucide, Motion) customized for the exact workflow,
   never hand-rolled pre-training dark-box CSS slop.

## 3. Deterministic Gate + Cold Rival Studio Verification

Run the fail-closed local gate BEFORE rendering a master or shipping visual
assets:

```bash
python scripts/visual_slop_gate.py PATH_TO_SCRIPT_OR_DIR
python scripts/verify_proof_loop.py check-visual-slop PATH_TO_SCRIPT_OR_DIR
```

- Exit `0`: Zero banned code-gen visual patterns found.
- Exit `2`: Banned vibe-gen/code-gen graphics pattern detected (`CODEGEN_VIDEO_OVERLAY_SLOP`,
  `CLAUDE_DOC_AESTHETIC_SLOP`, `RAW_LLM_SVG_ILLUSTRATION`,
  `CODEGEN_SYNTH_AUDIO_SLOP`). Stop, delete the code-gen path, and rebuild on
  a real visual craft paradigm.

A clean script exit `0` is necessary, never sufficient. Follow it with a cold
cross-family Rival Studio CEO Gate (`verifier != writer`) inspecting the actual
rendered frames or PDF pages side-by-side against the top real human channel
or media kit, requiring explicit `looks_codegen_or_ai_slop: false`.
