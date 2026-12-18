# -*- coding: utf-8 -*-
"""TauSoundEngine — генерация коротких PCM/WAV-звуков и пул воспроизведения."""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path
from typing import Dict, Optional

try:
    import numpy as np
except Exception:  # pragma: no cover
    np = None  # type: ignore


class TauSoundEngine:
    """Единый звуковой движок Tau (синтез на numpy или чистом Python + сохранение WAV)."""

    _instance: Optional["TauSoundEngine"] = None

    def __init__(self) -> None:
        self.enabled: bool = True
        self.volume: float = 0.5
        self._pcm_cache: Dict[str, bytes] = {}
        self._active_sinks: list = []

    @classmethod
    def instance(cls) -> "TauSoundEngine":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @staticmethod
    def synthesize_pcm(
        freq_hz: float = 520.0,
        duration_s: float = 0.09,
        sample_rate: int = 44100,
        waveform: str = "sine",
        volume: float = 0.45,
    ) -> bytes:
        n_samples = max(1, int(sample_rate * duration_s))
        if np is not None:
            t = np.linspace(0.0, duration_s, n_samples, endpoint=False)
            if waveform == "triangle":
                raw = 2.0 * np.abs(2.0 * (t * freq_hz - np.floor(t * freq_hz + 0.5))) - 1.0
            elif waveform == "square":
                raw = np.sign(np.sin(2.0 * np.pi * freq_hz * t))
            else:
                raw = np.sin(2.0 * np.pi * freq_hz * t)
            env = np.hanning(n_samples)
            samples = np.clip(raw * env * volume, -1.0, 1.0)
            return (samples * 32767.0).astype(np.int16).tobytes()

        # Фоллбэк на чистом Python без numpy
        out = bytearray()
        for i in range(n_samples):
            t = i / sample_rate
            s = math.sin(2.0 * math.pi * freq_hz * t)
            env = 0.5 * (1.0 - math.cos(2.0 * math.pi * i / max(1, n_samples - 1)))
            val = max(-32767, min(32767, int(s * env * volume * 32767)))
            out.extend(struct.pack("<h", val))
        return bytes(out)

    @classmethod
    def save_wav(
        cls,
        path: Path | str,
        freq_hz: float = 520.0,
        duration_s: float = 0.09,
        sample_rate: int = 44100,
        waveform: str = "sine",
        volume: float = 0.45,
    ) -> Path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        pcm = cls.synthesize_pcm(freq_hz, duration_s, sample_rate, waveform, volume)
        with wave.open(str(p), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(pcm)
        return p

    def play_tone(self, freq_hz: float = 520.0, duration_s: float = 0.08, waveform: str = "sine") -> bool:
        if not self.enabled or self.volume <= 0.0:
            return False
        try:
            from PyQt6.QtCore import QBuffer, QByteArray, QIODevice
            from PyQt6.QtMultimedia import QAudioFormat, QAudioSink

            key = f"{freq_hz:.1f}:{duration_s:.3f}:{waveform}:{self.volume:.2f}"
            pcm = self._pcm_cache.get(key)
            if pcm is None:
                pcm = self.synthesize_pcm(freq_hz, duration_s, 44100, waveform, self.volume)
                self._pcm_cache[key] = pcm

            fmt = QAudioFormat()
            fmt.setSampleRate(44100)
            fmt.setChannelCount(1)
            fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)

            buf = QBuffer()
            buf.setData(QByteArray(pcm))
            buf.open(QIODevice.OpenModeFlag.ReadOnly)
            sink = QAudioSink(fmt)
            self._active_sinks = self._active_sinks[-4:] + [(sink, buf)]
            sink.start(buf)
            return True
        except Exception:
            return False


class TauCompositor:
    """Миксин/фасад слоя 3 (строго от object) для озвучки событий виджета."""

    _PRESET_TONES = {
        "click": (540.0, 0.055, "sine"),
        "expand": (640.0, 0.08, "triangle"),
        "collapse": (390.0, 0.08, "triangle"),
        "success": (760.0, 0.11, "sine"),
        "error": (220.0, 0.14, "square"),
    }

    def play_tau_sound(self, event_name: str = "click") -> bool:
        freq, dur, wf = self._PRESET_TONES.get(event_name, self._PRESET_TONES["click"])
        return TauSoundEngine.instance().play_tone(freq, dur, wf)
