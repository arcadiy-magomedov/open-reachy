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

## 3. Polyglot On-Device Voice & WALL-E Chirps (`interaction/voice.py`)
- **Instant `<20 ms` Reaction Chirps:** Procedurally synthesized musical WALL-E/EVE chirps (`wake`, `sleep`, `curious`, `happy`, `thinking`, `oops`) play immediately on the Pi 4 to mask LLM latency.
- **On-Device Polyglot Piper TTS (pluggable `TTSBackend`):**
  - `ru` → `ru_RU-irina-medium`
  - `cs` → `cs_CZ-jirka-medium`
  - `en` → `en_US-lessac-medium`
- Cloud neural voices (Azure `AnaNeural`, OpenAI `gpt-4o-mini-tts`, ElevenLabs) can be dropped in later via the same `TTSBackend` protocol without changing state-machine or safety code.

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
- **60% Calm Stillness:** Base organic breathing + automatic `3.5 s` Pico 2 eye blinking only.
- **16% Subtle Emotion / Micro-Tilt:** Gentle curious head roll (`±6–10°`) with coordinated eye gaze shift.
- **16% Environmental Glance:** Slow, smooth look left/right/up as if noticing something in the room (`±15°` head yaw, coordinated blue eye gaze).
- **8% Playful Mini-Wiggle:** Brief cheerful nod or happy eye squint.
- **Hard Suppression Rules:**
  - **100% disabled** in `STANDBY` and `BEDTIME` (head stays drooped, motors relaxed/low-power).
  - **Instant `<50 ms` freeze** the moment local Silero VAD hears speech—idle fidgeting stops immediately and Open Reachy locks into attentive `listening` eyes + face tracking.

### B. Voice-Envelope Speech Head-Bobs
- As Piper TTS streams `16 kHz` PCM audio to the ReSpeaker Lite / Visaton speaker, a lightweight 50 Hz envelope follower computes smoothed RMS loudness (`0.0–1.0`) and modulates subtle, natural pitch nods (`±4°`) and micro-roll (`±2°`) synced to spoken syllables—so Open Reachy moves naturally while speaking in Russian, Czech, or English without pre-scripted animations.

### C. Coordinated Blue 8×8 Eye Reflexes
- The Pico 2 (`firmware/eyes/main.py`) runs autonomous `3.5 s` natural blinks and `3 s` safety idle fallback locally, while the Pi 4 streams JSON gaze coordinates synced directly to face-tracking targets and idle glance angles.

---

## 6. Software Implementation Status & Pi 4 Integration Roadmap

| Module | Status | Location / Notes |
|---|---|---|
| **Pico 2 Blue 8×8 Eye Firmware** (7 expressions, gaze, auto-blink, watchdog) | **Built & Host-Tested** | `firmware/eyes/` (12 pytest tests passing; hardware bench test pending) |
| **50 Hz C² Smooth Motion Planner & MuJoCo Backend** | **Built & Sim-Tested** | `robot_runtime/` & `simulation/cad_v2_sim.py` (`0.34 ms` mean cycle) |
| **Polyglot Standby/Wake State Machine, Layers A+B+D, Socratic & Dual Safety Guard** | **Built & Unit-Tested** | `interaction/` (`tests/test_interaction.py`, 46/46 total pytest passing) |
| **On-Device Piper TTS Wrapper (RU/CS/EN) & WALL-E Chirp Synth** | **Built & Unit-Tested** | `interaction/voice.py` (pluggable `TTSBackend` for future cloud TTS) |
| **Weighted Idle Curiosity Engine** (60/16/16/8% micro-behaviors + VAD freeze) | **Planned (v1 Pi Runtime)** | Plugs into `robot_runtime/planner.py` additive layer |
| **Speech Audio-Envelope Head-Bob Follower** (50 Hz RMS → pitch/roll nods) | **Planned (v1 Pi Runtime)** | Consumes Piper WAV/PCM playback frames in real time |
| **Live Silero VAD + Multilingual STT Stream** (`whisper.cpp` / LAN `faster-whisper`) | **Planned (v1 Pi Runtime)** | Feeds `SpeechEvent` into `interaction.InteractionEngine` |
| **Pi Camera v1.3 Face Tracker** (2–5 FPS OpenCV/MediaPipe) | **Planned (v1 Pi Runtime)** | Supplies Layer B `face_present` + smooth eye-contact gaze target |
| **FEETECH SCS0009 Unified Serial Driver** (IDs 1–7 via Waveshare Adapter A) | **Planned (v1 Hardware)** | Enforces `±60°` yaw, `60°/s`, `90°/s²`, compact `25 mm` arm IK & thermal/drag limits |
| **Copilot SDK Tutor Agent + Offline Kiwix Wikipedia (`cs`/`ru`/`en`)** | **Planned (v1 Pi Runtime)** | Uses `SocraticTutorPolicy.copilot_tool_schemas()` decoupled from 50 Hz loop |

---

## 7. Physical & Hardware Safety Reminders
- Add non-slip silicone desk pads + `~150–200 g` ballast inside `ParametricFoot` to prevent tip-over if a cord is tugged.
- Keep `FEETECH SCS0009` torque limits conservative (`60°/s`, `90°/s²` yaw; gentle head limits) so exposed Stewart neck rods stall harmlessly on finger contact.
- Use ReSpeaker Lite's onboard RGB LED (or rear status LED) as an unmistakable active-listening indicator.
