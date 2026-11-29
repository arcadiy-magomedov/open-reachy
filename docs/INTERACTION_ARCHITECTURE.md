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

## 5. Physical & Hardware Safety Reminders
- Add non-slip silicone desk pads + `~150–200 g` ballast inside `ParametricFoot` to prevent tip-over if a cord is tugged.
- Keep `FEETECH SCS0009` torque limits conservative (`60°/s`, `90°/s²` yaw; gentle head limits) so exposed Stewart neck rods stall harmlessly on finger contact.
- Use ReSpeaker Lite's onboard RGB LED (or rear status LED) as an unmistakable active-listening indicator.
