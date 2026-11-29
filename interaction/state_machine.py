"""Deterministic Standby / Awake / Listening / Thinking / Speaking state machine
with Layers A + B + D focus & background-chatter filtering (RU / CS / EN)."""
from dataclasses import dataclass
from enum import Enum
import re
from typing import Callable, Protocol

from interaction.config import InteractionConfig
from interaction.safety import SafetyFilter, SocraticTutorPolicy, TopicLogger, detect_language


class RobotState(str, Enum):
    STANDBY = "standby"
    BEDTIME = "bedtime"
    AWAKE = "awake"
    LISTENING = "listening"
    THINKING = "thinking"
    SPEAKING = "speaking"


class IntentDecision(str, Enum):
    WAKE = "wake"
    STANDBY = "standby"
    RESPOND = "respond"
    WAIT_MORE = "wait_more"
    IGNORE = "ignore"


@dataclass(frozen=True)
class SpeechEvent:
    transcript: str
    timestamp_s: float
    lang: str | None = None            # Optional STT-detected language ('ru', 'cs', 'en')
    face_present: bool = True          # Layer B: Pi Camera v1.3 desk face-presence check
    near_field_ok: bool = True         # Layer A: ReSpeaker Lite proximity / SNR gate
    local_hm: tuple[int, int] | None = None  # Optional (hour, minute) for bedtime check


@dataclass(frozen=True)
class RobotAction:
    state: RobotState
    decision: IntentDecision
    lang: str
    eye_expression: str
    gesture: str | None = None
    chirp: str | None = None
    reply_text: str | None = None
    tutor_mode: str = "none"           # 'none', 'encyclopedia', 'socratic_homework', 'safety_redirect'
    safety_flag: str = "ok"


class IntentClassifier(Protocol):
    """Optional fast LLM / Copilot SDK classifier hook for ambiguous phrasing."""
    def classify(self, transcript: str, state: RobotState, face_present: bool, in_turn_window: bool) -> IntentDecision: ...


class RuleIntentClassifier:
    """Fast (<1 ms) zero-cost polyglot (RU / CS / EN) intent classifier for Wake, Sleep,
    Wait-More pauses, and Background-Chatter filtering."""

    _SLEEP_PATTERNS = re.compile(
        r"\b(go to sleep|goodnight|good night|standby|take a nap|sleep mode|quiet now|bye reachy|"
        r"спокойной ночи|иди спать|поспи|режим сна|выключись|хватит на сегодня|пока ричи|засыпай|"
        r"dobrou noc|jdi spát|spi|pohotovostní režim|vypni se|stačí pro dnešek|ahoj reachy)\b",
        re.IGNORECASE,
    )
    _WAKE_PATTERNS = re.compile(
        r"\b(wake up|hey reachy|hi reachy|hello reachy|rise and shine|time to learn|are you awake|"
        r"просыпайся|проснулся|привет ричи|эй ричи|ричи вставай|пора учиться|ричи ты тут|"
        r"vzbuď se|vstávej|ahoj reachy|hej reachy|čau reachy|jdeme se učit|jsi vzhůru)\b",
        re.IGNORECASE,
    )
    _WAIT_PATTERNS = re.compile(
        r"(^\s*(um+|uh+|hmm+|wait|let me think|эээ+|ммм+|подожди|дай подумать|секунду|počkej|hmm+|moment|nech mě přemýšlet)\s*\.{0,3}\s*$)",
        re.IGNORECASE,
    )
    _OTHER_PERSON_ADDRESS = re.compile(
        r"^\s*(mom|mum|dad|mama|papa|мама|мам|папа|пап|mami|maminko|tati|tatínku)\b",
        re.IGNORECASE,
    )
    _QUESTION_CUE = re.compile(
        r"(\?|^\s*(why|how|what|who|when|where|can you|explain|tell me|"
        r"почему|как|что|кто|когда|где|объясни|расскажи|сколько|"
        r"proč|jak|co|kdo|kdy|kde|vysvětli|řekni|kolik)\b)",
        re.IGNORECASE,
    )

    def __init__(self, robot_names: tuple[str, ...]):
        self.robot_names = tuple(n.lower() for n in robot_names)

    def mentions_robot(self, text: str) -> bool:
        low = text.lower()
        return any(name in low for name in self.robot_names)

    def classify(
        self, transcript: str, state: RobotState, face_present: bool, in_turn_window: bool
    ) -> IntentDecision:
        t = transcript.strip()
        if not t:
            return IntentDecision.IGNORE

        # Standby / Bedtime only accepts clear wake intent!
        if state in (RobotState.STANDBY, RobotState.BEDTIME):
            if self._WAKE_PATTERNS.search(t) or (self.mentions_robot(t) and not self._SLEEP_PATTERNS.search(t)):
                return IntentDecision.WAKE
            return IntentDecision.IGNORE

        # Active states: check explicit sleep intent first
        if self._SLEEP_PATTERNS.search(t):
            return IntentDecision.STANDBY

        # Mid-thought pause ("wait...", "подожди...", "počkej...") -> hold listening, don't interrupt!
        if self._WAIT_PATTERNS.search(t):
            return IntentDecision.WAIT_MORE

        # Explicitly addressing Mom/Dad ("Мам, можно яблоко?", "Mami, kde mám boty?") -> IGNORE!
        if self._OTHER_PERSON_ADDRESS.search(t) and not self.mentions_robot(t):
            return IntentDecision.IGNORE

        # Directly mentions Reachy -> always respond
        if self.mentions_robot(t):
            return IntentDecision.RESPOND

        # Layer B + D: if inside the 25s multi-turn window AND at the desk -> natural follow-up!
        if in_turn_window and face_present:
            return IntentDecision.RESPOND

        # Outside the 25s turn window: require BOTH desk presence AND a clear question/tutoring cue
        if face_present and self._QUESTION_CUE.search(t):
            return IntentDecision.RESPOND

        return IntentDecision.IGNORE


# Type for pluggable tutor response generator: (transcript, lang, is_homework, age_level) -> (reply_text, topic_tag)
ReplyGenerator = Callable[[str, str, bool, int], tuple[str, str]]


def _default_stub_reply(transcript: str, lang: str, is_homework: bool, age_level: int) -> tuple[str, str]:
    """Offline fallback reply generator for CLI testing without an API key."""
    if is_homework:
        replies = {
            "ru": "Отличная задачка! Давай решим её вместе шаг за шагом. Какой первый маленький шаг ты бы сделала сама?",
            "cs": "Skvělý úkol! Pojďme na to společně krok za krokem. Jaký první malý krok bys zkusila sama?",
            "en": "Great homework challenge! Let's solve it together step by step. What's the very first small step you'd try?",
        }
        return replies.get(lang, replies["en"]), "homework_socratic_hint"
    replies = {
        "ru": "Интересный вопрос! (Подключи Copilot SDK / Kiwix для живого ответа энциклопедии.)",
        "cs": "Zajímavá otázka! (Připoj Copilot SDK / Kiwix pro živou odpověď encyklopedie.)",
        "en": "Cool question! (Connect Copilot SDK / Kiwix for live encyclopedia answers.)",
    }
    return replies.get(lang, replies["en"]), "encyclopedia_curiosity"


class InteractionEngine:
    """Core Open Reachy interaction orchestrator enforcing Standby, Bedtime, Physical Mute,
    Layers A+B+D focus gating, Socratic homework rules, and Dual Child Safety."""

    def __init__(
        self,
        config: InteractionConfig | None = None,
        classifier: IntentClassifier | None = None,
        reply_generator: ReplyGenerator | None = None,
    ):
        self.config = config or InteractionConfig()
        self.classifier = classifier or RuleIntentClassifier(self.config.robot_names)
        self.safety = SafetyFilter()
        self.tutor = SocraticTutorPolicy()
        self.logger = TopicLogger(self.config.parent_topic_log)
        self.reply_generator = reply_generator or _default_stub_reply

        self.state: RobotState = RobotState.STANDBY
        self.physical_mute: bool = False
        self.last_interaction_s: float = -1e9
        self.last_lang: str = self.config.default_language

    def set_physical_mute(self, muted: bool) -> RobotAction:
        """Hard parent/kid mute override: immediately drops to STANDBY and ignores everything."""
        self.physical_mute = muted
        if muted:
            self.state = RobotState.STANDBY
            return RobotAction(RobotState.STANDBY, IntentDecision.STANDBY, self.last_lang, "sleepy", "sleep_droop", "sleep")
        return RobotAction(self.state, IntentDecision.IGNORE, self.last_lang, "sleepy")

    def tick_idle(self, now_s: float, local_hm: tuple[int, int] | None = None) -> RobotAction | None:
        """Periodic check for bedtime schedule and Layer D 5-minute auto-sleep."""
        if local_hm is not None and self.config.is_bedtime(*local_hm):
            if self.state != RobotState.BEDTIME:
                self.state = RobotState.BEDTIME
                return RobotAction(RobotState.BEDTIME, IntentDecision.STANDBY, self.last_lang, "sleepy", "sleep_droop", "sleep")
            return None
        if self.state == RobotState.BEDTIME and local_hm is not None and not self.config.is_bedtime(*local_hm):
            self.state = RobotState.STANDBY
            return None
        if self.state == RobotState.AWAKE and (now_s - self.last_interaction_s) >= self.config.auto_sleep_timeout_s:
            self.state = RobotState.STANDBY
            return RobotAction(RobotState.STANDBY, IntentDecision.STANDBY, self.last_lang, "sleepy", "sleep_droop", "sleep")
        return None

    def handle_speech(self, event: SpeechEvent) -> RobotAction:
        lang = event.lang or detect_language(event.transcript, default=self.last_lang)
        if lang not in self.config.supported_languages:
            lang = self.config.default_language

        # 1. Hard overrides: physical mute & bedtime schedule ALWAYS ignore everything!
        if self.physical_mute:
            return RobotAction(RobotState.STANDBY, IntentDecision.IGNORE, lang, "sleepy")
        if event.local_hm is not None and self.config.is_bedtime(*event.local_hm):
            self.state = RobotState.BEDTIME
            return RobotAction(RobotState.BEDTIME, IntentDecision.IGNORE, lang, "sleepy")

        # 2. Layer A proximity gate: ignore very distant faint background audio
        if not event.near_field_ok:
            return RobotAction(self.state, IntentDecision.IGNORE, lang, "sleepy" if self.state == RobotState.STANDBY else "idle")

        # Check Layer D auto-sleep before classifying
        if self.state == RobotState.AWAKE and (event.timestamp_s - self.last_interaction_s) >= self.config.auto_sleep_timeout_s:
            self.state = RobotState.STANDBY

        in_turn_window = (event.timestamp_s - self.last_interaction_s) <= self.config.active_turn_window_s
        face_ok = event.face_present if self.config.use_camera_presence_gate else True
        decision = self.classifier.classify(event.transcript, self.state, face_ok, in_turn_window)

        if decision == IntentDecision.IGNORE:
            eye = "sleepy" if self.state in (RobotState.STANDBY, RobotState.BEDTIME) else "idle"
            return RobotAction(self.state, IntentDecision.IGNORE, lang, eye)

        if decision == IntentDecision.WAKE:
            self.state = RobotState.AWAKE
            self.last_interaction_s = event.timestamp_s
            self.last_lang = lang
            greetings = {
                "ru": "Привет! Я проснулся. Что нового изучим сегодня?",
                "cs": "Ahoj! Už jsem vzhůru. Co nového dnes objevíme?",
                "en": "Hi! I'm awake. What shall we explore today?",
            }
            return RobotAction(
                state=RobotState.AWAKE,
                decision=IntentDecision.WAKE,
                lang=lang,
                eye_expression="happy",
                gesture="happy_greet",
                chirp="wake",
                reply_text=greetings.get(lang, greetings["en"]),
            )

        if decision == IntentDecision.STANDBY:
            self.state = RobotState.STANDBY
            self.last_lang = lang
            goodnights = {
                "ru": "Спокойной ночи! Позови меня, когда захочешь снова поиграть и поучиться.",
                "cs": "Dobrou noc! Zavolej mě, až si zase budeš chtít povídat a učit se.",
                "en": "Goodnight! Just call me whenever you're ready to explore again.",
            }
            return RobotAction(
                state=RobotState.STANDBY,
                decision=IntentDecision.STANDBY,
                lang=lang,
                eye_expression="sleepy",
                gesture="sleep_droop",
                chirp="sleep",
                reply_text=goodnights.get(lang, goodnights["en"]),
            )

        if decision == IntentDecision.WAIT_MORE:
            self.last_interaction_s = event.timestamp_s
            self.last_lang = lang
            return RobotAction(
                state=RobotState.AWAKE,
                decision=IntentDecision.WAIT_MORE,
                lang=lang,
                eye_expression="listening",
                gesture="curious_tilt",
                chirp="curious",
            )

        # decision == IntentDecision.RESPOND
        self.last_interaction_s = event.timestamp_s
        self.last_lang = lang

        # Input safety pre-check
        in_safe = self.safety.check_text(event.transcript, lang)
        if not in_safe.safe:
            self.logger.record(lang=lang, mode="safety_redirect", topic_tag=in_safe.reason, safety_flag=in_safe.reason)
            return RobotAction(
                state=RobotState.AWAKE,
                decision=IntentDecision.RESPOND,
                lang=lang,
                eye_expression="curious",
                gesture="curious_tilt",
                chirp="curious",
                reply_text=in_safe.replacement_text,
                tutor_mode="safety_redirect",
                safety_flag=in_safe.reason,
            )

        is_hw = self.tutor.is_homework_request(event.transcript)
        raw_reply, topic_tag = self.reply_generator(event.transcript, lang, is_hw, self.config.age_level)

        # Independent Layer-2 pre-TTS output safety check (blocks LLM drift/manipulation!)
        out_safe = self.safety.check_text(raw_reply, lang)
        if not out_safe.safe:
            self.logger.record(lang=lang, mode="safety_redirect", topic_tag=out_safe.reason, safety_flag=out_safe.reason)
            return RobotAction(
                state=RobotState.AWAKE,
                decision=IntentDecision.RESPOND,
                lang=lang,
                eye_expression="curious",
                gesture="curious_tilt",
                chirp="oops",
                reply_text=out_safe.replacement_text,
                tutor_mode="safety_redirect",
                safety_flag=out_safe.reason,
            )

        mode = "socratic_homework" if is_hw else "encyclopedia"
        self.logger.record(lang=lang, mode=mode, topic_tag=topic_tag, safety_flag="ok")
        return RobotAction(
            state=RobotState.AWAKE,
            decision=IntentDecision.RESPOND,
            lang=lang,
            eye_expression="curious" if is_hw else "happy",
            gesture="curious_tilt" if is_hw else "nod",
            chirp="thinking" if is_hw else "happy",
            reply_text=raw_reply,
            tutor_mode=mode,
            safety_flag="ok",
        )
