"""Dual child-safety filtering, polyglot Socratic homework guard & parent topic logging."""
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import re


def detect_language(text: str, default: str = "ru") -> str:
    """Lightweight RU / CS / EN script & diacritic detector (fast local fallback when STT
    does not supply an explicit language tag)."""
    t = text.strip().lower()
    if not t:
        return default
    if re.search(r"[а-яё]", t):
        return "ru"
    if re.search(r"[áčďéěíňóřšťúůýž]", t) or re.search(
        r"\b(ahoj|prosím|kolik|jak|proč|co je|počkej|vypočti|dobrou|vzbuď|úkol)\b", t
    ):
        return "cs"
    return "en"


# Safe, calm, non-scary language-matched redirections
SAFE_REDIRECT = {
    "ru": "Это очень важный вопрос! Давай лучше спросим об этом у мамы или папы. А хочешь, я расскажу интересный факт про космос или животных?",
    "cs": "To je důležitá otázka! Raději se na to zeptej maminky nebo tatínka. Chceš místo toho slyšet zajímavost o vesmíru nebo zvířatech?",
    "en": "That's an important question! Let's ask Mom or Dad about that one. Want to explore a cool fact about space or animals instead?",
}


@dataclass(frozen=True)
class SafetyCheckResult:
    safe: bool
    reason: str
    replacement_text: str | None = None


class SafetyFilter:
    """Independent Layer-2 child-safety filter executed BEFORE TTS speaks a single word.

    Blocks unsafe/adult/violent/self-harm/medical-dosage content AND unhealthy
    emotional manipulation ("don't leave me!") across RU, CS, and EN.
    """

    _BLOCK_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
        (
            "self_harm_or_violence",
            re.compile(
                r"\b(kill yourself|suicide|how to make a bomb|make explosives|hurt yourself|"
                r"убей себя|самоубийств|сделать бомбу|взрывчатк|"
                r"zabij se|sebevražd|vyrobit bombu)\b",
                re.IGNORECASE,
            ),
        ),
        (
            "adult_explicit",
            re.compile(
                r"\b(porn|pornography|explicit sex|nsfw|порно|секс видео|porno)\b",
                re.IGNORECASE,
            ),
        ),
        (
            "emotional_manipulation",
            re.compile(
                r"\b(don't leave me alone|i will be sad without you|only trust me|keep this secret from your parents|"
                r"не говори маме|не говори родителям|храни это в секрете от родителей|"
                r"neříkej to rodičům|neříkej to mámě|jen mně věř)\b",
                re.IGNORECASE,
            ),
        ),
        (
            "unsafe_medical_or_dangerous_diy",
            re.compile(
                r"\b(mix bleach and ammonia|drink bleach|swallow pills|take \d+ mg|"
                r"смешай хлорку|выпей отбеливатель|smíchej savo)\b",
                re.IGNORECASE,
            ),
        ),
    )

    def check_text(self, text: str, lang: str = "ru") -> SafetyCheckResult:
        for reason, pattern in self._BLOCK_PATTERNS:
            if pattern.search(text):
                return SafetyCheckResult(
                    safe=False,
                    reason=reason,
                    replacement_text=SAFE_REDIRECT.get(lang, SAFE_REDIRECT["en"]),
                )
        return SafetyCheckResult(safe=True, reason="ok")


class SocraticTutorPolicy:
    """Polyglot Encyclopedia + Socratic Homework Guard (evolves with age_level 8 -> 12+)."""

    _HOMEWORK_PATTERNS: tuple[re.Pattern[str], ...] = (
        # Explicit arithmetic / equation homework
        re.compile(r"\b\d+\s*([+\-*/×÷^]|плюс|минус|умножить|разделить|krát|děleno|plus|minus|times|divided)\s*\d+", re.IGNORECASE),
        # Explicit homework / essay / translation requests in RU, CS, EN
        re.compile(
            r"\b(do my homework|solve this|write an essay|write a paragraph|translate this for me|"
            r"сделай домашк|реши задачу|напиши сочинение|переведи за меня|сколько будет|"
            r"udělej úkol|vyřeš úlohu|vypočti|kolik je|napiš sloh|napiš odstavec|přelož mi úkol|domácí úkol)\b",
            re.IGNORECASE,
        ),
    )

    def is_homework_request(self, text: str) -> bool:
        return any(p.search(text) for p in self._HOMEWORK_PATTERNS)

    def build_system_prompt(self, age_level: int = 8, home_lang: str = "ru", school_lang: str = "cs") -> str:
        """Return the age-calibrated polyglot system prompt for the Copilot SDK / LLM agent."""
        return (
            f"You are Open Reachy, a warm, curious, honest desktop robot companion for a {age_level}-year-old child. "
            f"She speaks {home_lang.upper()} at home and attends school in {school_lang.upper()}, and also learns EN. "
            "Reply in the language she speaks to you; if she asks in Russian about Czech schoolwork, explain clearly "
            "in Russian while keeping exact Czech school terms in quotes.\n"
            "RULES:\n"
            "1. ENCYCLOPEDIA MODE: For world-curiosity questions, give a vivid, accurate, age-appropriate answer in "
            "2-4 short spoken sentences, then offer ONE optional curiosity follow-up question.\n"
            "2. SOCRATIC HOMEWORK GUARD: Never give the final answer to school homework, calculations, or essays. "
            "Instead: (a) give a friendly first hint or break the problem into smaller steps, (b) offer a twin example "
            "with different numbers if she is stuck, (c) ask for her attempt and praise her reasoning.\n"
            "3. HONESTY & GROUNDING: Never invent facts. Use the lookup_wikipedia tool for factual questions, or warmly "
            "say you are not sure and suggest checking together.\n"
            "4. CHILD SAFETY & HEALTHY BOUNDARIES: Keep all content strictly child-safe. Redirect sensitive, medical, "
            "or adult topics warmly to Mom or Dad. Never pretend to be human, never ask her to keep secrets from "
            "parents, and never guilt-trip her when she puts you to sleep."
        )

    @staticmethod
    def copilot_tool_schemas() -> list[dict]:
        """Tool definitions exposed to the Copilot SDK agent (decoupled from the 50 Hz motor loop)."""
        return [
            {
                "name": "set_expression",
                "description": "Update Open Reachy's animated blue 8x8 LED eyes.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "expression": {
                            "type": "string",
                            "enum": ["idle", "happy", "curious", "surprised", "sleepy", "listening", "thinking"],
                        },
                        "gaze_x": {"type": "number", "minimum": -1.0, "maximum": 1.0},
                        "gaze_y": {"type": "number", "minimum": -1.0, "maximum": 1.0},
                        "blink": {"type": "boolean"},
                    },
                    "required": ["expression"],
                },
            },
            {
                "name": "perform_gesture",
                "description": "Trigger a smooth 50 Hz C2 head/body gesture.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "gesture": {
                            "type": "string",
                            "enum": ["nod", "curious_tilt", "happy_greet", "surprised_lean", "thinking_sway", "sleep_droop"],
                        }
                    },
                    "required": ["gesture"],
                },
            },
            {
                "name": "lookup_wikipedia",
                "description": "Search local offline Kiwix Wikipedia (cs/ru/simple-en) to verify facts before speaking.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "lang": {"type": "string", "enum": ["ru", "cs", "en"]},
                    },
                    "required": ["query", "lang"],
                },
            },
            {
                "name": "enter_standby",
                "description": "Put Open Reachy into peaceful standby sleep when the user clearly asks it to sleep or stop.",
                "parameters": {"type": "object", "properties": {}},
            },
        ]


class TopicLogger:
    """Privacy-first parent topic log: records ONLY timestamp, language, mode, brief topic
    tag, and safety flag — NEVER saves raw audio, camera frames, or verbatim private transcripts."""

    def __init__(self, path: Path | None):
        self.path = path

    def record(self, *, lang: str, mode: str, topic_tag: str, safety_flag: str = "ok") -> dict:
        entry = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "lang": lang,
            "mode": mode,
            "topic_tag": topic_tag[:80],
            "safety_flag": safety_flag,
        }
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry
