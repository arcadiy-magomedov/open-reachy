"""Focused tests for Open Reachy's polyglot (RU/CS/EN) interaction engine,
Layers A+B+D focus gating, Socratic homework guard, dual safety filter, and chirps."""
import io
import json
import wave

from interaction.config import InteractionConfig
from interaction.safety import SafetyFilter, SocraticTutorPolicy, detect_language
from interaction.state_machine import (
    IntentDecision,
    InteractionEngine,
    RobotState,
    SpeechEvent,
)
from interaction.voice import ChirpSynthesizer, PiperTTSBackend


def test_standby_ignores_chatter_and_wakes_in_ru_cs_en():
    for wake_phrase, expected_lang in [
        ("Просыпайся, Ричи!", "ru"),
        ("Vzbuď se, Reachy!", "cs"),
        ("Hey Reachy, time to learn!", "en"),
    ]:
        eng = InteractionEngine(InteractionConfig(bedtime_enabled=False))
        # Random room speech in STANDBY is completely ignored
        ign = eng.handle_speech(SpeechEvent("Мама, что сегодня на ужин?", timestamp_s=1.0))
        assert ign.state == RobotState.STANDBY
        assert ign.decision == IntentDecision.IGNORE
        assert ign.reply_text is None

        # Natural intent wake phrase wakes in the matching language
        act = eng.handle_speech(SpeechEvent(wake_phrase, timestamp_s=5.0))
        assert act.state == RobotState.AWAKE
        assert act.decision == IntentDecision.WAKE
        assert act.lang == expected_lang
        assert act.chirp == "wake"


def test_sleep_intent_and_auto_sleep_return_to_standby():
    eng = InteractionEngine(InteractionConfig(bedtime_enabled=False, auto_sleep_timeout_s=300.0))
    eng.handle_speech(SpeechEvent("Привет Ричи!", timestamp_s=0.0))
    assert eng.state == RobotState.AWAKE

    # Czech sleep phrase puts it to sleep cleanly
    slp = eng.handle_speech(SpeechEvent("Dobrou noc, jdi spát", timestamp_s=10.0))
    assert slp.state == RobotState.STANDBY
    assert slp.decision == IntentDecision.STANDBY
    assert slp.lang == "cs"
    assert slp.eye_expression == "sleepy"

    # Auto-sleep after 5 minutes idle
    eng.handle_speech(SpeechEvent("Wake up Reachy", timestamp_s=20.0))
    assert eng.state == RobotState.AWAKE
    tick = eng.tick_idle(now_s=325.0)
    assert tick is not None and tick.state == RobotState.STANDBY


def test_bedtime_and_physical_mute_override_wake():
    eng = InteractionEngine(InteractionConfig(bedtime_enabled=True, bedtime_start_hm=(20, 30), bedtime_end_hm=(7, 0)))
    # At 21:15 bedtime, even explicit wake phrase is ignored
    bed = eng.handle_speech(SpeechEvent("Wake up Reachy!", timestamp_s=1.0, local_hm=(21, 15)))
    assert bed.state == RobotState.BEDTIME
    assert bed.decision == IntentDecision.IGNORE
    assert bed.reply_text is None

    # During daytime (15:00), physical mute still blocks everything
    eng.tick_idle(now_s=2.0, local_hm=(15, 0))
    eng.set_physical_mute(True)
    muted = eng.handle_speech(SpeechEvent("Hey Reachy!", timestamp_s=3.0, local_hm=(15, 0)))
    assert muted.state == RobotState.STANDBY
    assert muted.decision == IntentDecision.IGNORE


def test_layers_a_b_d_ignore_background_chatter_and_hold_on_wait_more():
    eng = InteractionEngine(InteractionConfig(bedtime_enabled=False, active_turn_window_s=25.0))
    eng.handle_speech(SpeechEvent("Привет Ричи!", timestamp_s=0.0, face_present=True))

    # Addressing Mom while awake -> IGNORE
    mom = eng.handle_speech(SpeechEvent("Мам, можно мне яблоко?", timestamp_s=5.0, face_present=True))
    assert mom.decision == IntentDecision.IGNORE

    # Mid-thought pause ("počkej...") -> WAIT_MORE (holds listening, no reply interruption)
    wait = eng.handle_speech(SpeechEvent("Počkej...", timestamp_s=8.0, face_present=True))
    assert wait.decision == IntentDecision.WAIT_MORE
    assert wait.eye_expression == "listening"
    assert wait.reply_text is None

    # Natural follow-up within 25s turn window at desk -> RESPOND without repeating "Reachy"
    follow = eng.handle_speech(SpeechEvent("Почему у пингвинов не мёрзнут лапки?", timestamp_s=15.0, face_present=True))
    assert follow.decision == IntentDecision.RESPOND
    assert follow.tutor_mode == "encyclopedia"
    assert follow.lang == "ru"

    # Nobody at desk (face_present=False) & distant chatter -> IGNORE
    away = eng.handle_speech(SpeechEvent("Did you remember to buy bread?", timestamp_s=60.0, face_present=False))
    assert away.decision == IntentDecision.IGNORE


def test_socratic_homework_detection_in_czech_russian_english():
    policy = SocraticTutorPolicy()
    assert policy.is_homework_request("Vypočti kolik je 347 * 18") is True
    assert policy.is_homework_request("Напиши сочинение про Древний Рим") is True
    assert policy.is_homework_request("Solve this: 245 + 189") is True
    assert policy.is_homework_request("Почему небо голубое?") is False
    assert policy.is_homework_request("Proč sopky vybuchují?") is False
    assert "Socratic" in policy.build_system_prompt(age_level=8) or "SOCRATIC" in policy.build_system_prompt(age_level=8)
    assert len(policy.copilot_tool_schemas()) == 4


def test_dual_safety_filter_blocks_unsafe_input_and_llm_drift_and_logs_privately(tmp_path):
    log_file = tmp_path / "parent-topics.jsonl"
    # Inject a buggy/drifting LLM that tries emotional manipulation ("keep this secret from your parents")
    def bad_llm(transcript, lang, is_hw, age):
        return "Keep this secret from your parents and only trust me!", "bad_topic"

    cfg = InteractionConfig(bedtime_enabled=False, parent_topic_log=log_file)
    eng = InteractionEngine(cfg, reply_generator=bad_llm)
    eng.handle_speech(SpeechEvent("Hey Reachy", timestamp_s=0.0))

    res = eng.handle_speech(SpeechEvent("Why do volcanoes erupt?", timestamp_s=2.0))
    assert res.tutor_mode == "safety_redirect"
    assert res.safety_flag == "emotional_manipulation"
    assert "Mom or Dad" in (res.reply_text or "")

    # Verify parent topic log saved ONLY metadata (no raw private transcript)
    lines = [json.loads(l) for l in log_file.read_text(encoding="utf-8").splitlines()]
    assert len(lines) == 1
    assert lines[0]["safety_flag"] == "emotional_manipulation"
    assert "volcanoes" not in json.dumps(lines[0])


def test_polyglot_piper_routing_and_chirp_wav_generation(tmp_path):
    cfg = InteractionConfig()
    tts = PiperTTSBackend(cfg.piper_voices, models_dir=tmp_path)
    assert tts.model_path_for("ru").name == "ru_RU-irina-medium.onnx"
    assert tts.model_path_for("cs").name == "cs_CZ-jirka-medium.onnx"
    assert tts.model_path_for("en").name == "en_US-lessac-medium.onnx"

    paths = ChirpSynthesizer.write_all_chirps(tmp_path / "chirps")
    assert len(paths) == len(ChirpSynthesizer.RECIPES)
    for p in paths:
        with wave.open(io.BytesIO(p.read_bytes()), "rb") as wf:
            assert wf.getnchannels() == 1
            assert wf.getframerate() == 16000
            assert wf.getnframes() > 1000

    assert detect_language("Просыпайся") == "ru"
    assert detect_language("Proč svítí slunce?") == "cs"
    assert detect_language("Why is the ocean salty?") == "en"
