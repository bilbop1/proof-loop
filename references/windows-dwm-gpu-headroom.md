# Windows DWM & Background GPU Headroom Fix

Use this when a Windows workstation (especially a high-refresh 144-280 Hz desktop) drops to 20-40 fps, drags windows in stuttery steps, or develops cursor lag while background 3D renders, game-engine automation, video encodes, or coding agents run.

This guide records the real debugging history (including every false lead we ruled out by measurement) and the complete six-layer fix that keeps the desktop smooth while heavy background work runs.

## Why single tweaks keep failing

Windows Desktop Window Manager (`dwm.exe`) is effectively single-threaded on the compositor path, and Windows process isolation has several silent traps:

- Assigning a render process spawned by a launcher or agent into a **single shared** CPU-cap Job Object silently fails with `ERROR_ACCESS_DENIED` (error 5) because the process is already inside the launcher's outer Job Object. A governor can log `configured: true` while `0` workers are actually capped.
- Putting two unrelated workers into the **same nested** Job Object drags the second worker into the first worker's `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` ancestry, killing healthy renders when an unrelated launcher exits.
- Running `8` concurrent workers drops DWM composition to ~21 fps with `111` cursor freezes even when every worker is at `Idle` priority. Even `2` Normal-priority background tasks (such as video-decoding QA gates or heavy `git` runs) on desktop cores produce `78` compositor stalls over 20 ms and `28` cursor freezes (`87 ms` worst).
- Desktop apps and mouse hooks spawned from an agent or Task Scheduler inherit `BelowNormal` priority (Task Scheduler default priority 7) or a confined render CPU mask and stay trapped there even after the launcher exits.
- Background leaks in tray-hidden WinUI 3 Task Manager, hidden Chromium new-tab processes, browser video-capture services, and high-frequency overlay widgets quietly drive `dwm.exe` to 90-107% of a core even when GPU usage looks low.

## False leads ruled out by measurement

Do not waste time repeating tweaks that failed interleaved A/B measurements:

| Suspect | Measured result | Keep or skip |
| --- | --- | --- |
| Switching `Balanced` to `High Performance` power plan | Interleaved A/B (5 runs each): `53 fps` vs `63 fps` compositor; no improvement. | Keep `Balanced` (especially on modern AMD X3D / hybrid CPUs). |
| Removing the render Job Object CPU cap | Interleaved A/B (6 runs each): uncapped was slightly worse; 45% cap cut Normal-thread wake p99 from `11 ms` to `6 ms` (worst stall `80 -> 48 ms`). | Keep hard CPU caps, applied via per-PID nested jobs. |
| Disabling HAGS or G-SYNC globally, or swapping display cables | Did not eliminate stalls under CPU/DWM contention. Keep fullscreen-only G-SYNC defaults and HAGS enabled. | Skip unless diagnosing a separate driver crash. |
| Removing `OverlayTestMode = 5` (re-enabling MPO) on high-refresh 4K DSC displays | Removing it triggered 90+ periodic 2-second black-screen resets (`reason=10`) every 5-10 minutes on 4K 240 Hz DSC. | Keep `OverlayTestMode = 5` if your display exhibits MPO black-screen resets. |
| Adding a software cursor overlay (`DwmFlush`-paced layered window) | Ties cursor cadence to DWM frame pacing under GPU load and can leave the native cursor invisible while `CURSOR_SHOWING` still reads `1`. | Keep the native Windows hardware cursor plane. |
| Trusting `"configured": true` or a cursor handle alone | Missed `0 / 25` actual Job Object members and missed an invisible pointer. | Always read back live job membership and measure actual desktop motion. |

## The six-layer permanent fix

Apply all six layers together. Fixing only CPU priority without nested job caps, core partitioning, single-GPU admission, or leak guards leaves residual 20-40 fps drops.

### Layer 1: Per-worker nested Windows Job Objects (with kill-on-close isolation)

Never rely on one shared Job Object for processes spawned by coding agents, shells, or orchestrators.

1. **Discover workers fast (`~360 ms` loop):** Watch known renderers (3D engines, headless Blender, heavy `ffmpeg` NVENC/x264/filter jobs, render harnesses) plus unclassified console Python processes exceeding `5%` of whole-machine CPU. Always exclude the foreground PID and live audio/screen-capture paths.
2. **Create one fresh nested Job Object per worker PID (`Local\ChildCap_<pid>`):**
   - Open the worker with `PROCESS_SET_QUOTA | PROCESS_TERMINATE | PROCESS_QUERY_LIMITED`.
   - Call `CreateJobObjectW(None, name)`. If `GetLastError() == 183` (`ERROR_ALREADY_EXISTS`) on a PID not already tracked as a member, close the handle and refuse (protects against reused PID collisions).
   - Set `JobObjectCpuRateControlInformation` (class `15`) with `ControlFlags = 0x1 | 0x4` (`CPU_RATE_ENABLE | CPU_RATE_HARD_CAP = 5`) and `CpuRate = 2500` (`25%` hard cap per worker group while the user is at the desk).
   - Call `AssignProcessToJobObject(job, proc_handle)`.
3. **Verify readback every time:** Confirm both `IsProcessInJob(proc, job) == True` and `QueryInformationJobObject(job, 15, ...)` matches the requested `ControlFlags` and `CpuRate`. Expose `nested_verified` alongside `workers` in governor state so a silent `0 / N` failure is impossible to miss.
4. **Never share a nested job across unrelated PIDs:** Reuse an existing nested job *only* if `IsProcessInJob` confirms the process is already inside it (such as a child of the first member). Never assign an unrelated Process B into Process A's nested job, or Process B inherits Process A's `KILL_ON_JOB_CLOSE` outer job and dies when A exits.
5. **Retire empty job handles:** Periodically query `JobObjectBasicAccountingInformation` (class `1`); when `ActiveProcesses == 0`, close the governor's handle.

### Layer 2: Hard core partitioning + priority and I/O separation

Single-threaded `dwm.exe` and input hooks need uncontested logical CPUs.

- **Reserve desktop cores (scale proportionally to CPU thread count; example below is a 16-thread CPU):**
  - `ACTIVE` (user input within 10 minutes or interactive stream client running): confine render trees and agent trees to logical CPUs `8-13`, leaving `0-7` completely clear for DWM, mouse/input hooks, browsers, and foreground apps.
  - `AWAY` (idle >= 10 minutes, no game active): still keep `0-3` clear (`4-15` for background trees) so the desktop stays responsive on the very first mouse move back.
  - `STREAM` / exclusive gaming: `0` GPU slots; confine any surviving CPU work to `10-13` at `Idle` (`30%` cap).
- **Split render trees vs. agent trees:**
  - **Render trees** (3D sims, Blender, heavy `ffmpeg`, headless Chromium video workers, render scripts): `IDLE_PRIORITY_CLASS`, `IOPRIO_VERYLOW` while `ACTIVE`, `ProcessMemoryPriority = 2` (`SetProcessInformation(..., 0, ...)`), and per-PID `25%` nested CPU cap. (Note: headless browser frame-rendering workers that must stay ahead of sibling compiler/agent steps can run `BELOW_NORMAL` on the same confined worker cores so they do not time out.)
  - **Agent trees** (coding agent CLIs, shells, video-decoding QA gates, SSH worker children): `BELOW_NORMAL_PRIORITY_CLASS` on the exact same confined worker core mask. Re-apply the mask on every `AWAY -> ACTIVE` transition because long-lived processes otherwise stay on all cores.
- **Watchdog thread boost inside `Idle` workers:** If a render controller runs a latency-sensitive audio or safety watchdog thread inside an `Idle`-class Python process, boost that thread with `SetThreadPriority(GetCurrentThread(), 15)` (`THREAD_PRIORITY_TIME_CRITICAL`, typing `GetCurrentThread.restype = c_void_p` so the 64-bit pseudo-handle is not truncated!) and lower Python's GIL switch interval (`sys.setswitchinterval(0.0005)`).

### Layer 3: Single-GPU-slot queue + interactive desktop & input priority floor

- **Strict 1-GPU-slot machine queue:** Run every GPU workload (3D sim captures, Blender renders, NVENC encodes, CUDA/ANGLE renders, and video-decoding QA gates that use >1 core) through one local FIFO queue enforcing **`1` active GPU slot** (`0` when an exclusive fullscreen game or capture player is running). Overlapping two GPU renders dropped measured DWM composition from `73/s` to `27/s` (`115 ms` max stall).
- **Do not let background chat/clips encoders hold the queue:** Detect chat-app video encoding only as telemetry to raise that chat app's own priority to `ABOVE_NORMAL` while encoding; never let it flip the machine into gaming/hold mode.
- **Explicit `PROTECTED_DESKTOP` exclusion + priority floor + EcoQoS OFF:**
  - Never allow `dwm.exe`, `explorer.exe`, desktop browsers (`chrome.exe` or other Chromium/Gecko browser executables), mouse/cursor hooks, KVM bridges, hotkeys, screen recorders, or audio engines (`audiodg.exe`, mixers) into render/agent trees or any CPU-cap Job Object. Set `JOB_OBJECT_LIMIT_BREAKAWAY_OK` on any shared render job.
  - Raise latency-critical input daemons (mouse hooks, KVM bridges, push-to-talk/hotkey helpers) to `HIGH_PRIORITY_CLASS` or `ABOVE_NORMAL_PRIORITY_CLASS`. Task Scheduler defaults to priority `7` (`BelowNormal`), which causes 1-4 s input delays under load.
  - **Heal inherited affinity masks:** On every pass, check protected desktop processes and desktop browser executables; if their CPU affinity matches one of the governor's confined worker masks, restore them to **all logical CPUs**.
  - **Disable Windows EcoQoS execution-speed throttling** on input and desktop helpers via `SetProcessInformation(handle, 4, POWER_THROTTLING(Version=1, ControlMask=0x1, StateMask=0), sizeof)` so Windows does not park input hooks onto slow states.
  - **Floor idle browser helpers:** Chromium-based browsers drop background tabs and extension service workers (such as browser automation extensions) to `Idle` + EcoQoS. Raise `Idle` browser processes to `BelowNormal` without touching `Normal+` tabs.

### Layer 4: Hardware cursor plane, windowed `HWND_BOTTOM` renders, and headless tasks

- **Native hardware cursor only:** Keep Windows on its stock hardware cursor plane during heavy GPU runs (`CURSOR_SHOWING = 1`, `MouseTrails = 0`). Retire any `DwmFlush`-paced layered cursor overlay that hides the hardware cursor; reload with `SPI_SETCURSORS` if a crashed overlay ever blanks the arrow.
- **Windowed `HWND_BOTTOM` for background 3D engines:** Configure automated 3D engines / game renders to launch strictly in **Windowed mode** on the primary display, never exclusive fullscreen (which fights DWM/VRR and steals focus) and never spilling across secondary monitors. Launch with `SW_SHOWNOACTIVATE` (`4`) and maintain a lightweight `150 ms` guard calling `SetWindowPos(hwnd, HWND_BOTTOM, ..., SWP_NOACTIVATE)` + stripping `WS_EX_TOPMOST`.
- **Zero console window flashes:** Run persistent Python governors with `pythonw.exe` and scheduled PowerShell tasks via `conhost.exe --headless powershell.exe -NoProfile -ExecutionPolicy Bypass -File ...`. Windows Terminal ignores `-WindowStyle Hidden` and flashes/steals focus.
- **Windows Game Mode & GameDVR off:** Set `HKCU\Software\Microsoft\GameBar\AutoGameModeEnabled = 0` and `HKCU\System\GameConfigStore\GameDVR_Enabled = 0` so Windows does not demote desktop responsiveness whenever a background 3D engine launches.
- **Keep `OverlayTestMode = 5` when high-refresh DSC resets occur:** In `HKLM\SOFTWARE\Microsoft\Windows\Dwm`, `OverlayTestMode = 5` (DWORD) disables Multiplane Overlays (MPO). Only change this with an explicit reboot/verification plan if you see periodic black-screen blinks on high-refresh 4K DSC panels.

### Layer 5: Kill the four silent DWM & handle leaks

Even with perfect CPU/GPU scheduling, these four leaks quietly push `dwm.exe` to 90-107% of one core:

1. **Tray-hidden WinUI 3 `Taskmgr.exe`:** Minimizing Task Manager to the system tray for days leaks `300-800 MB` RAM and `3,000-5,600+` handles. Run a lightweight guard that closes `Taskmgr.exe` *only* when hidden (`MainWindowHandle == 0`) and exceeding `250 MB` working set or `2,200` handles.
2. **Browser hidden `--ntp-process` and `VideoCaptureService`:** A hidden Chromium `--ntp-process` renderer can leak past `1.5 GB` RAM (driving `dwm.exe` to `77%` CPU and causing DXGI scanout stalls), and `VideoCaptureService` can leak `20,000-135,000` handles. Terminate *only* `--type=renderer --ntp-process` above `1.5 GB` RSS or `--type=utility videocaptureservice` above `8,000` handles (never touch user tabs).
3. **Display-rate ambient widgets and debug mod logging:** Cap ambient dashboard animations/canvases to a `20 fps` timer instead of display-rate `requestAnimationFrame` (cuts WebView GPU-process CPU by ~3x on 240 Hz monitors), and disable debug logging on taskbar mods.
4. **High-frequency HDR / monitor polling:** Never call Windows display-config / `SDR_WHITE_LEVEL` APIs every 1-2 seconds; move polling to 30-second intervals (or display-change events) so `DisplayEnhancementService` stops leaking thousands of handles per hour.
5. **Avoid blind `dwm.exe` restarts:** Never kill `dwm.exe` on a short timer (it flashes every monitor). Use a high-water memory guard (`> 1.2 GB` private bytes) strictly as a last-resort circuit breaker while the upstream leaks stay fixed.

### Layer 6: Agent rollout and falsifiable verification checklist

When applying this fix to a new Windows machine, follow this exact order and prove every step with readback — never assume a setting took effect:

1. **Inventory first (read-only):** Record logical CPU count, active GPU(s) and monitor refresh rates, running background render/agent tools, current `AutoGameModeEnabled`, `GameDVR_Enabled`, `OverlayTestMode`, and whether `Taskmgr.exe`, browser helpers, or `dwm.exe` already show elevated CPU/handles/RAM.
2. **Install a user-level governor (`pythonw.exe` logon task, restart on failure, single-instance mutex):** Implement Layer 1 (`nested()` per-PID Job Objects + `retire_empty()`), Layer 2 (core masks scaled to the machine's CPU count), Layer 3 (`PROTECTED_DESKTOP`, input priority floor, EcoQoS OFF, browser affinity repair, `Idle -> BelowNormal` browser floor), and Layer 5 (`--ntp-process` + `VideoCaptureService` guards). Write live JSON state showing `mode`, `render_cpu`, and `worker_cpu` (`workers`, `nested_verified`, `errors`, `group_pct`).
3. **Wire single-GPU-slot admission + `HWND_BOTTOM` windowed launch** in any local 3D engine / Blender / FFmpeg automation harness, plus a hidden scheduled guard for tray-leaking `Taskmgr.exe`.
4. **Prove every invariant with real tests (not vibes):**
   - **Live nested-cap isolation test:** Spawn two disposable sleeper processes A and B, put A in an outer `KILL_ON_JOB_CLOSE` job, cap both via `nested(pid, 25)`, verify `IsProcessInJob` and `QueryInformationJobObject(15)` readback for both, then terminate A's outer job and assert **A exits while B stays alive and capped**.
   - **Priority & affinity recovery test:** Temporarily demote a protected input helper (or run an offline unit test) and confirm the governor restores `HIGH`/`ABOVE_NORMAL`, full CPU affinity, and EcoQoS OFF within one pass while keeping background workers at `IDLE` on the worker core slice.
   - **Live load verification:** Under a real background 3D render or encode, confirm:
     - `worker_cpu.nested_verified == worker_cpu.workers` (zero silent error-5 drops) and `errors == 0`.
     - Desktop cores (`0-7` on 16 threads) retain idle headroom while worker cores carry the render.
     - Window motion and cursor responsiveness stay smooth (`DCompositionGetTargetStatistics` / `DwmGetCompositionTimingInfo` and visual inspection of real window dragging and mouse movement on the high-refresh primary monitor), with zero focus steals, zero console flashes, and zero MPO black-screen resets.
