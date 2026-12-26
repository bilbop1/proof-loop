# Beauty-Intent & Tactile UX Craft

## Why Models Miss Beauty-Intent

When someone asks for a UI, UX, or GUI interaction -- say, *"hover a voice chip for 500 ms to show a scrollable transcript popover with a loading wheel"* -- most models treat the ask like a bare functional ticket. They ship the minimum code that passes a unit test: flat wording (`"Hold to transcribe..."`), a constant-speed linear spinner, and a box that snaps onto the screen with zero motion. Every assertion turns green, and the product still feels lifeless.

That gap is **Compliance Without Amplification**.

People almost never spell out spring curves, overshoot damping, optical alignment, hover-bridge grace zones, or bounded scroll ergonomics in a quick request. They name the *mechanism* and trust the builder to bring taste. A strong craftsperson hears `"loading wheel"` and builds an expressive, tactile, ease-in-out micro-interaction that clicks into place like physical hardware. A default model emits the flattest boilerplate in its training distribution.

Good interactive craft is not extra chrome or flashy effects. It is **amplified intent**:

1. **Physical honesty:** Real objects do not move at constant linear velocity or teleport between states. Motion should accelerate with purpose, settle with a subtle tactile pop where state locks, and unwind gracefully if interrupted mid-flight.
2. **Self-evident affordance:** Short 2-4 word human cues appear right where the user's eye already sits (`"Hover to transcribe"`, `"Convert to text"`), never robotic status dumps.
3. **Quiet frame, poppy hero moment:** Resting surfaces stay calm and matte so the active micro-interaction feels unmistakable and alive.
4. **Dignity on edge cases:** Long content scrolls smoothly inside a capped surface, moving the pointer from trigger to popover never causes flicker-close, both dark and light themes feel native, and touch/keyboard users get an equally first-class path.

## Seven Rules for Every UI, UX, or GUI Change

1. **Name the felt target first.** Write one line describing how the interaction should *feel* (`"poppy, spring-settled, self-evident, zero-jitter, scrollable"`) before writing markup or CSS.
2. **Use human physics, never linear mechanics.** Ban bare constant-rate spinners and instant `0 -> 1` pop-ins. Use tactile spring overshoot (`cubic-bezier(0.34, 1.56, 0.64, 1)`) for pop-ins and lock moments, crisp deceleration (`cubic-bezier(0.22, 1, 0.36, 1)`) for settles, expressive ease-in-out SVG rings for dwell/loading, subtle press detents (`scale(0.97)`), and clean mid-flight unwind on pointer leave.
3. **Write human affordance copy.** Two to four plain words naming the action (`"Hover to transcribe"`, `"Convert to text"`). No jargon or verbose instruction strings.
4. **Keep resting chrome quiet.** Clean matte depth, subtle `1px` edge separation, balanced optical padding, and zero neon glow, border soup, or stacked badge clutter.
5. **Bound overflow and bridge hover.** Cap floating surfaces with `max-height` + `overflow-y: auto` + smooth scrolling, keep a hover-bridge/leave-grace window so users can move into the popover to scroll or click, clamp to viewport bounds, keep `CLS = 0`, and check dark and light themes.
6. **Support every input and reduced motion.** Pair hover shortcuts with direct tap/click/keyboard paths (`:focus-visible` intact), and degrade spring travel cleanly under `prefers-reduced-motion: reduce`.
7. **Run Additive-Subtractive Forge plus real-browser visual proof.** Push motion and clarity (`+Pop`), strip competing chrome (`-Noise`), then inspect real rendered screenshots across idle, dwell/loading, long-scroll overflow, and dark/light modes with your own eyes before presenting the work.

Use this alongside [Additive-Subtractive Forge](additive-subtractive-forge.md) on every interactive UI, UX, desktop app, widget, or web surface.
