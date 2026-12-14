# Open Reachy — Polyglot Interaction & Learning Architecture

## 1. Goal & Guiding Principles
Open Reachy is a safe, curious, polyglot (**Russian / Czech / English**) desktop learning companion designed to evolve with a child from **age 8 into her teens**:
- **Encyclopedia Britannica in robot form:** Answers genuine curiosity vividly in 2–4 short spoken sentences, followed by one optional curiosity hook.
- **Socratic Tutor, never a homework machine:** Recognizes Czech/Russian/English school homework and walks a 3-step ladder (*hint → parallel twin example → check her attempt*) instead of blurting out final answers.
- **Polyglot code-switching:** Speaks Russian at home, supports Czech school subjects with accurate Czech terminology, and handles English seamlessly—even explaining tricky Czech school concepts in Russian when helpful.
- **Strict child safety & privacy:** Dual independent safety filtering (persona policy + pre-TTS output filter), offline Kiwix Wikipedia fact-grounding, ephemeral audio/video (never saved), physical active-mic indicator, parent topic log, and bedtime schedule.

---

## 2. State Machine & 3-Layer Focus Gate (`interaction/state_machine.py`)

```text
          ┌──────────────────────────────────────────────────────────┐
          │                BEDTIME / PHYSICAL MUTE                   │
          │  (Hard override: head drooped, eyes off, zero reaction)  │
          └───────────────────────────▲──────────────────────────────┘
                                      │ schedule / physical switch
                                      ▼
┌─────────────────────┐  RU/CS/EN wake intent   ┌──────────────────────────┐
│      STANDBY        │ ──────────────────────► │     AWAKE / IDLE         │
│ Head drooped, dim   │                         │ Upright breathing,       │
│ sleepy eyes, ZERO   │ ◄────────────────────── │ bright eyes, 25s active  │
│ cloud traffic       │  sleep intent / 5m idle │ multi-turn window        │
└─────────────────────┘                         └───────────┬──────────────┘
                                                            │ Silero VAD +
                                                            │ Layers A+B+D
                                                            ▼
                                                ┌──────────────────────────┐
                                                │ LISTENING → THINKING →   │
                                                │ SPEAKING (Piper + Chirp) │
                                                └──────────────────────────┘
```

### Focus & Background-Chatter Stack (Layers A + B + D)
- **Layer A — Audio & Intent Gate:** ReSpeaker Lite XMOS hardware AEC cancels Reachy's own speaker output; local **Silero VAD** filters knocks/clicks; multilingual STT (`whisper.cpp` on Pi 4 or `faster-whisper-large-v3-turbo` on LAN home server for optimal RU↔CS code-switching) feeds a fast classifier returning `{WAKE, STANDBY, RESPOND, WAIT_MORE, IGNORE}`:
  - `WAIT_MORE`: Child pauses mid-thought (*"подожди..."*, *"počkej..."*, *"wait um..."*) → holds `listening` eyes without interrupting.
  - `IGNORE`: Parent conversation or TV dialogue → stays calmly in idle breathing.
- **Layer B — Desk Face-Presence Check (Pi Camera v1.3, 2–5 FPS local):** When nobody is facing the desk and the active turn window has expired, Open Reachy ignores room chatter unless explicitly addressed by name/wake intent.
- **Layer D — Natural Multi-Turn Window & Auto-Sleep:** Once woken or answered, stays in natural back-and-forth conversation for **25 seconds** without requiring `"Reachy"` every sentence, and smoothly yawns into `STANDBY` after **5 minutes** of silence.

---

## 3. Polyglot Speech-to-Speech & WALL-E Chirps (`interaction/voice.py`)
- **Primary LAN Voice Pipeline — [`huggingface/speech-to-speech`](https://github.com/huggingface/speech-to-speech) *(Roadmap Target)*:**
  - Production open-source conversation backend already powering Reachy Mini robots (`Silero VAD → STT → LLM → TTS`, every stage swappable) exposing the **OpenAI Realtime protocol** over WebSocket/WebRTC (`ws://<lan-host>:8765/v1/realtime`).
  - **Recommended Split Deployment:** Run `speech-to-speech serve --host 0.0.0.0` locally on an Apple Silicon Mac (MLX `Qwen3.5-4B` + `Parakeet TDT` / `mlx-audio-whisper` + `Qwen3-TTS` / `OmniVoice` — 100% offline, zero API fees) while the **Raspberry Pi 4** acts as a lightweight Realtime client streaming ReSpeaker Lite hardware-AEC audio and driving the 50 Hz Stewart head, ±60° yaw, and I2C blue eyes.
  - **Key Native Capabilities for Open Reachy:**
    - Built-in **voice barge-in / interruption** (paired with ReSpeaker Lite hardware AEC).
    - Optional **streaming speaker diarization (`--diarization`)** to separate the child's voice from parents talking nearby (supercharging Layer A chatter filtering).
    - Optional **speech-to-viseme timing (`--enable_visemes`)** to drive synced head-bobs and eye expressions while speaking.
    - **Local Python tool modules (`--tool-module`)** to wire in `SocraticTutorPolicy`, offline Kiwix Wikipedia (`cs`/`ru`/`en`), and `STANDBY`/`AWAKE` robot controls.
- **Instant `<20 ms` Reaction Chirps:** Procedurally synthesized musical WALL-E/EVE chirps (`wake`, `sleep`, `curious`, `happy`, `thinking`, `oops`) play immediately on the Pi 4 to mask inference latency.
- **Standalone On-Device Pi 4 Fallback — Polyglot Piper TTS (pluggable `TTSBackend`):**
  - `ru` → `ru_RU-irina-medium`
  - `cs` → `cs_CZ-jirka-medium`
  - `en` → `en_US-lessac-medium`
  - Runs 100% on Pi 4 when no LAN Mac/GPU `speech-to-speech` host is running; cloud neural voices (Azure `AnaNeural`, OpenAI `gpt-4o-mini-tts`) also drop in via the same `TTSBackend` protocol.

---

## 4. Socratic Tutoring, Safety & Parent Controls (`interaction/safety.py`)
1. **Age Slider (`age_level`, default `8`):** Adjusts vocabulary, analogy complexity, and Socratic scaffolding as she grows (`8 → 12+`).
2. **Homework Ladder:** Detects calculation/essay/translation homework cues across RU/CS/EN and forces Socratic hints + verification rather than direct answers.
3. **Dual Safety Filter:** Even if an LLM drifts or encounters playful prompt-injection, the independent **pre-TTS safety filter** blocks unsafe, scary, medical-advice, or emotionally manipulative (*"don't leave me!"*) lines before speech synthesis, substituting a calm language-matched *"ask Mom or Dad"* response.
4. **Offline Fact-Grounding:** Designed for local **Kiwix Wikipedia ZIM** tools (`wikipedia_cs`, `wikipedia_ru`, `wikipedia_en_simple`) so Reachy checks facts instead of hallucinating.
5. **Privacy & Transparency:** Audio and camera frames stay strictly in RAM (never written to disk); optional parent topic log records only `{timestamp, language, mode, topic_tag, safety_flag}`.

---

## 5. Lifelike Motion Composition & "Illusion of Life" (50 Hz Local Daemon)

Open Reachy achieves natural, expressive companion behavior **without requiring a heavy ML motion model** by layering four lightweight local generators inside the 50 Hz (`20 ms`) Pi 4 motion daemon (`robot_runtime/`):

```text
  [1. Base Breathing Sway]     (continuous slow Z-heave ±2 mm + micro-pitch ±1°)
+ [2. Camera Face Tracking]    (Pi Camera v1.3 @ 2–5 FPS -> smooth yaw/pitch eye contact)
+ [3. Speech-Synced Head-Bobs] (50 Hz RMS loudness envelope of Piper TTS audio -> ±3–6° nods)
+ [4. C² Gesture / Idle Layer] (nods, curious tilts, weighted idle glances, sleep droop)
──────────────────────────────────────────────────────────────────────────────────────────
= Target 6-DOF Head Pose + Body Yaw -> Analytical Stewart IK -> SCS0009 Safety Clamp -> Bus
```

### A. Weighted Idle Curiosity Policy (When `AWAKE` & Quiet)
Inspired by Pollen Robotics' `idle_policy.py` and tuned for Open Reachy's antenna-free eyes and FEETECH SCS0009 thermal duty:
- **60% Calm Stillness:** Base organic breathing + automatic `3.5 s` blue I2C eye blinking only.
- **16% Subtle Emotion / Micro-Tilt:** Gentle curious head roll (`±6–10°`) with coordinated eye gaze shift.
- **16% Environmental Glance:** Slow, smooth look left/right/up as if noticing something in the room (`±15°` head yaw, coordinated blue eye gaze).
- **8% Playful Mini-Wiggle:** Brief cheerful nod or happy eye squint.
- **Hard Suppression Rules:**
  - **100% disabled** in `STANDBY` and `BEDTIME` (head stays drooped, motors relaxed/low-power).
  - **Instant `<50 ms` freeze** the moment local Silero VAD hears speech—idle fidgeting stops immediately and Open Reachy locks into attentive `listening` eyes + face tracking.

### B. Voice-Envelope & Viseme Speech Head-Bobs
- As audio streams from `huggingface/speech-to-speech` (or fallback Piper TTS) to the ReSpeaker Lite / Visaton speaker, a lightweight 50 Hz envelope follower (plus optional `--enable_visemes` timing events) computes smoothed RMS loudness (`0.0–1.0`) and modulates subtle, natural pitch nods (`±4°`) and micro-roll (`±2°`) synced to spoken syllables—so Open Reachy moves naturally while speaking in Russian, Czech, or English without pre-scripted animations.

### C. Coordinated Direct Pi 4 I2C Blue 8×8 Eye Reflexes
- The Pi 4 drives both **Adafruit 959** blue 8×8 HT16K33 I2C matrices (`0x70` / `0x71`, `firmware/eyes/ht16k33.py`) directly over `I2C1` (zero flicker thanks to on-chip HT16K33 display RAM), keeping automatic `3.5 s` natural blinks and gaze coordinates synced directly to face-tracking targets and idle glance angles.

---

## 6. Cross-Platform Companion Display Daemon (Windows & macOS via MCP)

Voice alone struggles with diagrams, math steps, spelling, and maps—yet putting a screen on the robot's face turns it into a tablet instead of a cute desk buddy. Instead, a tiny **background popup daemon** runs silently on the child's **Windows or macOS** computer and turns the monitor into Open Reachy's on-demand shared whiteboard.

```text
┌──────────────────────────────┐   MCP over LAN (HTTP/SSE + Pairing Token)   ┌──────────────────────────────────┐
│  Pi 4 Robot / LAN Voice Core │ ──────────────────────────────────────────► │  Kid's PC Background Daemon      │
│  (speech-to-speech + tools)  │ ◄────────────────────────────────────────── │  (Win/macOS System Tray Service) │
└──────────────────────────────┘   UI Events (quiz click, dismiss, expand)   └────────────────┬─────────────────┘
                                                                                              │ spawns / updates
                                                                                              ▼
                                                                             ┌──────────────────────────────────┐
                                                                             │  Native WebView Popup Window     │
                                                                             │  • Corner Glance Card (non-focus)│
                                                                             │  • Center Socratic Whiteboard    │
                                                                             │  • Visual Focus Timer            │
                                                                             └──────────────────────────────────┘
```

### A. Zero-Clutter "Popup-on-Demand" UX Rules
- **Silent until needed:** No permanent dashboard cluttering the desktop; her computer stays a normal computer until the robot has something visual to show.
- **Named Reusable Window Slots (`card`, `whiteboard`, `timer`):** Updating an existing slot replaces its content cleanly so an LLM can never spawn-bomb dozens of overlapping windows.
- **Non-Focus-Stealing Corner Mode:** Quick facts, trilingual RU/CS/EN word cards, live subtitles, and timers slide in at a screen corner **without stealing keyboard focus** from games or homework, and auto-dismiss or close with `Esc` / `×`.
- **Non-Blocking Bidirectional Communication:** Display commands return immediately so voice conversation and barge-in never stall while the child reads or thinks; a dedicated asynchronous return path feeds screen interactions (quiz selections, widget inputs, timer completion, dismissals) back to the robot to drive both immediate local reflexes (eyes/chirps) and spoken follow-up.
- **Gaze Sync:** Configuring whether the robot sits to the `left` or `right` of the monitor lets the LED eyes glance toward the popup when displaying a visual, then snap back to the child.

### B. Minimal MCP Display Tool Surface
| MCP Tool | Purpose |
|---|---|
| `display_card` | Pop up a concise corner card (trilingual RU/CS/EN vocabulary, syllable breakdown, fact summary). |
| `display_visual` | Render an SVG diagram, Mermaid chart, or step-by-step Socratic math/spelling board (`reveal_step` progression). |
| `display_widget` | Open a sandboxed interactive micro-toy (draggable analog clock, fraction pies, moon-phase slider, curated map pin). |
| `display_quiz` | Show clickable multiple-choice or matching cards and return the child's selection to the robot. |
| `display_timer` | Launch a visual corner countdown (reading / homework rocket) with a completion callback. |
| `dismiss_display` | Gracefully close a named popup slot (`card`, `whiteboard`, `timer`, or `all`). |

### C. Cross-Platform Packaging Options (Windows + macOS)
1. **Fast v1 Prototype — Python Tray Daemon (`FastMCP` + `pywebview`):** Lives directly in this repo (`uv`), uses native OS webviews (`WKWebView` on macOS, `WebView2` on Windows — zero bundled Chromium), runs the GUI loop on the main thread and the LAN MCP HTTP/SSE server on a background thread.
2. **Polished Release — Tauri v2 Tray Daemon (Rust + lightweight HTML/JS):** Compiles to a single `~5–8 MB` native Windows/macOS installer with built-in system tray, multi-window corner positioning, non-focus-stealing window flags, and auto-start at login.

### D. Hard Child-Safety & OS Sandbox Boundary
- **Strictly display-only tools:** The daemon exposes **zero** shell, filesystem, process-control, or arbitrary URL-opening MCP tools—even a malformed LLM tool call can only draw inside a disposable popup window.
- **Strict Content Security Policy (CSP):** Rendered HTML/SVG runs inside a locked-down sandbox (`default-src 'none'; img-src data:; style-src 'unsafe-inline'`) with external network requests blocked (only optional local Kiwix / allowlisted Wikimedia & NASA asset proxy).
- **Zero-Config Safe LAN Pairing:** Auto-discovers via mDNS (`reachy-display.local`), requires a one-time **4-digit on-screen pairing PIN** to issue a local bearer token, and includes a tray-icon **"Pause Popups"** toggle (plus optional PIN-locked parent quiet hours).

---

## 7. Software Implementation Status & Pi 4 Integration Roadmap

| Module | Status | Location / Notes |
|---|---|---|
| **Direct Pi 4 I2C Blue 8×8 Eye Driver** (`HT16K33DualMatrix`, 7 expressions, gaze, safety cap) | **Built & Unit-Tested** | `firmware/eyes/ht16k33.py` & `eye_patterns.py` (hardware bench test pending) |
| **50 Hz C² Smooth Motion Planner & MuJoCo Backend** | **Built & Sim-Tested** | `robot_runtime/` & `simulation/cad_v2_sim.py` (`0.34 ms` mean cycle) |
| **Polyglot Standby/Wake State Machine, Layers A+B+D, Socratic & Dual Safety Guard** | **Built & Unit-Tested** | `interaction/` (`tests/test_interaction.py`, 47/47 total pytest passing) |
| **On-Device Piper TTS Wrapper (RU/CS/EN) & WALL-E Chirp Synth** | **Built & Unit-Tested** | `interaction/voice.py` (standalone Pi 4 fallback + instant `<20 ms` chirps) |
| **[`huggingface/speech-to-speech`](https://github.com/huggingface/speech-to-speech) Realtime Voice Bridge** (`Silero VAD → STT → Qwen3.5-4B → TTS`, OpenAI Realtime WS, `--diarization`, `--enable_visemes`, `--tool-module`) | **Planned (v1 Speech Core)** | Run `speech-to-speech serve` on LAN Apple Silicon Mac / GPU host; Pi 4 streams ReSpeaker Lite audio over `ws://<host>:8765/v1/realtime` with RU/CS/EN STT/TTS selection & pre-TTS child-safety filter |
| **Cross-Platform Companion Display Daemon** (Win/macOS Tray + LAN MCP Server + Native WebView Popups) | **Planned (v1.1 Multimodal)** | `FastMCP` + `pywebview` prototype (or Tauri v2 native tray app) exposing strictly sandboxed `display_*` tools + Gaze Sync |
| **Weighted Idle Curiosity Engine** (60/16/16/8% micro-behaviors + VAD freeze) | **Planned (v1 Pi Runtime)** | Plugs into `robot_runtime/planner.py` additive layer |
| **Speech Audio-Envelope & Viseme Head-Bob Follower** (50 Hz RMS → pitch/roll nods) | **Planned (v1 Pi Runtime)** | Consumes Realtime / Piper PCM playback frames + optional `--enable_visemes` events |
| **Pi Camera v1.3 Face Tracker** (2–5 FPS OpenCV/MediaPipe) | **Planned (v1 Pi Runtime)** | Supplies Layer B `face_present` + smooth eye-contact gaze target |
| **FEETECH SCS0009 Unified Serial Driver** (IDs 1–7 via Waveshare Adapter A + 8-Port Hub) | **Planned (v1 Hardware)** | Enforces `±60°` yaw, `60°/s`, `90°/s²`, compact `25 mm` arm IK & `6.0 V` limits |
| **Socratic Tool Bridge & Offline Kiwix Wikipedia (`cs`/`ru`/`en`)** | **Planned (v1 Pi Runtime)** | Registered via `speech-to-speech --tool-module` (or Copilot SDK agent) using `SocraticTutorPolicy.copilot_tool_schemas()` |

---

## 8. Physical & Hardware Safety Reminders
- Add non-slip silicone desk pads + `~150–200 g` ballast inside `ParametricFoot` to prevent tip-over if a cord is tugged.
- Keep `FEETECH SCS0009` torque limits conservative (`60°/s`, `90°/s²` yaw; gentle head limits) so exposed Stewart neck rods stall harmlessly on finger contact.
- Use ReSpeaker Lite's onboard RGB LED (or rear status LED) as an unmistakable active-listening indicator.
