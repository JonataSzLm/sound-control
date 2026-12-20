"""Alarme: som (beep padrão ou arquivo), volume, dispositivo de saída e mensagem do aviso."""
from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, QUrl
from PySide6.QtMultimedia import QAudioOutput, QMediaDevices, QMediaPlayer

from .config import CONFIG_DIR, Config
from .toast import Toast

MAX_SECONDS = 10  # corta áudios longos


def beep_file() -> Path:
    """Beep padrão (tom curto com fade), gerado uma vez."""
    path = CONFIG_DIR / "beep.wav"
    if not path.exists():
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        rate, dur, freq = 44100, 0.18, 1000
        n = int(rate * dur)
        frames = b"".join(
            struct.pack("<h", int(32767 * 0.8 * math.sin(2 * math.pi * freq * i / rate)
                                  * min(1, i / 400, (n - i) / 400)))
            for i in range(n))
        with wave.open(str(path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(frames)
    return path


def output_devices() -> list[str]:
    names: list[str] = []
    for d in QMediaDevices.audioOutputs():
        if d.description() not in names:
            names.append(d.description())
    return names


class Alarm(QObject):
    def __init__(self, cfg: Config, toast: Toast) -> None:
        super().__init__()
        self.cfg, self.toast = cfg, toast
        self.last_error = ""
        self._out = QAudioOutput(self)
        self._player = QMediaPlayer(self)
        self._player.setAudioOutput(self._out)
        self._player.errorOccurred.connect(lambda _e, msg: setattr(self, "last_error", msg))
        self._stop = QTimer(self, singleShot=True)
        self._stop.timeout.connect(self._player.stop)
        self.reload()

    def reload(self) -> None:
        a = self.cfg["alarm"]
        self._out.setVolume(a["volume"] / 100)
        device = next((d for d in QMediaDevices.audioOutputs()
                       if d.description() == a["output"]), None)
        self._out.setDevice(device or QMediaDevices.defaultAudioOutput())

    def message(self, level: float, limit: float) -> tuple[str, str]:
        a = self.cfg["alarm"]
        fill = {"nivel": f"{level:.0f}", "limite": f"{limit:.0f}"}

        def fmt(text: str) -> str:
            try:
                return text.format(**fill)
            except (KeyError, IndexError, ValueError):  # chaves inválidas: mostra como digitado
                return text
        return fmt(a["title"]), fmt(a["message"])

    def play(self) -> None:
        self.reload()
        sound = self.cfg["alarm"]["sound"]
        path = Path(sound) if sound and Path(sound).exists() else beep_file()
        self.last_error = ""
        self._player.stop()
        self._player.setSource(QUrl.fromLocalFile(str(path)))
        self._player.play()
        self._stop.start(MAX_SECONDS * 1000)

    def fire(self, level: float, limit: float) -> None:
        self.play()
        title, text = self.message(level, limit)
        self.toast.show_warning(title, text)
