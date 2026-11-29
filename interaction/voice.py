"""On-device polyglot Piper TTS wrapper (RU / CS / EN) + instant WALL-E/EVE chirp synthesizer.

Clean TTSBackend protocol lets cloud voices (Azure AnaNeural, OpenAI gpt-4o-mini-tts,
ElevenLabs) plug in later without touching the interaction state machine or safety code.
"""
import io
import math
from pathlib import Path
import shutil
import struct
import subprocess
from typing import Protocol
import wave


class TTSBackend(Protocol):
    """Pluggable Text-to-Speech interface (local Piper default; cloud drop-in later)."""
    def synthesize_to_wav(self, text: str, lang: str, out_wav: Path) -> Path: ...


class PiperTTSBackend:
    """On-device Piper TTS backend routing Russian, Czech, and English to their respective
    local ONNX voice models (<150 ms on Raspberry Pi 4, 100% offline & free)."""

    def __init__(self, voice_models: dict[str, str], models_dir: Path | None = None, piper_bin: str = "piper"):
        self.voice_models = dict(voice_models)
        self.models_dir = models_dir or Path("models/piper")
        self.piper_bin = piper_bin

    def model_path_for(self, lang: str) -> Path:
        model_name = self.voice_models.get(lang) or self.voice_models["en"]
        return self.models_dir / f"{model_name}.onnx"

    def is_available(self, lang: str) -> bool:
        return shutil.which(self.piper_bin) is not None and self.model_path_for(lang).is_file()

    def synthesize_to_wav(self, text: str, lang: str, out_wav: Path) -> Path:
        model = self.model_path_for(lang)
        if shutil.which(self.piper_bin) is None:
            raise FileNotFoundError(f"Piper binary '{self.piper_bin}' not installed on PATH")
        if not model.is_file():
            raise FileNotFoundError(f"Piper voice model not found: {model}")
        out_wav.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [self.piper_bin, "--model", str(model), "--output_file", str(out_wav)],
            input=text.encode("utf-8"),
            check=True,
        )
        return out_wav


class ChirpSynthesizer:
    """Zero-dependency procedural WALL-E / EVE style musical chirp synthesizer (16 kHz mono WAV).
    Plays immediately (<20 ms) when Open Reachy wakes, thinks, celebrates, or yawns to sleep."""

    SAMPLE_RATE = 16000
    # Named chirp recipes: list of (start_hz, end_hz, duration_s) glides
    RECIPES: dict[str, list[tuple[float, float, float]]] = {
        "wake": [(520.0, 880.0, 0.11), (880.0, 1180.0, 0.12)],
        "sleep": [(760.0, 420.0, 0.16), (420.0, 260.0, 0.22)],
        "happy": [(660.0, 990.0, 0.08), (880.0, 1320.0, 0.11)],
        "curious": [(580.0, 920.0, 0.14)],
        "thinking": [(480.0, 540.0, 0.09), (540.0, 500.0, 0.09)],
        "oops": [(620.0, 390.0, 0.12), (440.0, 310.0, 0.12)],
    }

    @classmethod
    def render_wav_bytes(cls, name: str, volume: float = 0.35) -> bytes:
        if name not in cls.RECIPES:
            raise ValueError(f"Unknown chirp '{name}'. Valid: {sorted(cls.RECIPES)}")
        samples: list[int] = []
        phase = 0.0
        for f0, f1, dur in cls.RECIPES[name]:
            n = max(1, int(cls.SAMPLE_RATE * dur))
            for i in range(n):
                u = i / max(1, n - 1)
                freq = f0 + (f1 - f0) * u
                # Smooth Hann fade-in/out envelope prevents speaker clicks
                env = math.sin(math.pi * u) ** 0.6
                phase += 2.0 * math.pi * freq / cls.SAMPLE_RATE
                val = volume * env * (0.75 * math.sin(phase) + 0.25 * math.sin(2.0 * phase))
                samples.append(max(-32767, min(32767, int(val * 32767))))
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(cls.SAMPLE_RATE)
            wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))
        return buf.getvalue()

    @classmethod
    def write_all_chirps(cls, out_dir: Path) -> list[Path]:
        out_dir.mkdir(parents=True, exist_ok=True)
        paths = []
        for name in cls.RECIPES:
            p = out_dir / f"{name}.wav"
            p.write_bytes(cls.render_wav_bytes(name))
            paths.append(p)
        return paths
