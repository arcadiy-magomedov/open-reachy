"""Configuration schema for Open Reachy's polyglot interaction & parent controls."""
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class InteractionConfig:
    robot_names: tuple[str, ...] = ("reachy", "ричи", "riči", "rechy")
    age_level: int = 8
    supported_languages: tuple[str, ...] = ("ru", "cs", "en")
    default_language: str = "ru"
    school_language: str = "cs"

    # Layer D timing windows (seconds)
    active_turn_window_s: float = 25.0
    auto_sleep_timeout_s: float = 300.0

    # Layer B camera desk-presence gate
    use_camera_presence_gate: bool = True

    # Parent bedtime schedule (24h local time: start -> end; wraps midnight cleanly)
    bedtime_enabled: bool = True
    bedtime_start_hm: tuple[int, int] = (20, 30)
    bedtime_end_hm: tuple[int, int] = (7, 0)

    # On-device Piper TTS voice model names per language
    piper_voices: dict[str, str] = field(
        default_factory=lambda: {
            "ru": "ru_RU-irina-medium",
            "cs": "cs_CZ-jirka-medium",
            "en": "en_US-lessac-medium",
        }
    )
    chirps_enabled: bool = True

    # Privacy-first parent topic log (topics & flags only — NEVER raw audio/video!)
    parent_topic_log: Path | None = None

    def is_bedtime(self, hour: int, minute: int) -> bool:
        if not self.bedtime_enabled:
            return False
        now_m = hour * 60 + minute
        start_m = self.bedtime_start_hm[0] * 60 + self.bedtime_start_hm[1]
        end_m = self.bedtime_end_hm[0] * 60 + self.bedtime_end_hm[1]
        if start_m > end_m:
            return now_m >= start_m or now_m < end_m
        return start_m <= now_m < end_m
