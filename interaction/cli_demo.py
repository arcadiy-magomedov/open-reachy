"""Interactive terminal simulator for testing Open Reachy's polyglot Standby/Wake,
focus/chatter filtering, Socratic homework guard, and dual safety filter on any laptop/Pi."""
import time
from interaction.config import InteractionConfig
from interaction.state_machine import InteractionEngine, SpeechEvent


def main():
    cfg = InteractionConfig(bedtime_enabled=False)
    engine = InteractionEngine(cfg)
    print("Open Reachy Interactive Simulator (RU / CS / EN)")
    print("Commands: /face on|off | /mute on|off | /quit")
    print(f"Starting state: {engine.state.value} (try: 'Просыпайся, Ричи!' or 'Ahoj Reachy!')\n")

    face_present = True
    t0 = time.monotonic()
    while True:
        try:
            line = input("You> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not line or line == "/quit":
            break
        if line.startswith("/face "):
            face_present = line.split()[1].lower() == "on"
            print(f"[camera] face_present={face_present}")
            continue
        if line.startswith("/mute "):
            act = engine.set_physical_mute(line.split()[1].lower() == "on")
            print(f"[mute] state={act.state.value} eyes={act.eye_expression}")
            continue

        ev = SpeechEvent(transcript=line, timestamp_s=time.monotonic() - t0, face_present=face_present)
        act = engine.handle_speech(ev)
        print(
            f"Reachy [{act.state.value} | {act.decision.value} | lang={act.lang} | "
            f"eyes={act.eye_expression} | chirp={act.chirp} | mode={act.tutor_mode}]: "
            f"{act.reply_text or '(silent)'}"
        )


if __name__ == "__main__":
    main()
