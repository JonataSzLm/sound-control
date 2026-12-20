"""Captura do microfone, nível de volume e regra de aviso."""
from __future__ import annotations

import math
import threading
import time
from collections import deque

import numpy as np
import sounddevice as sd
import winsound
from PySide6.QtCore import QObject, QTimer, Signal

from .config import Config

FLOOR_DB = -60.0   # 0 %
CEIL_DB = -10.0    # 100 %
TEST_COOLDOWN = 4  # segundos entre avisos no modo de teste


def to_percent(rms: float) -> float:
    db = 20 * math.log10(max(rms, 1e-6))
    return max(0.0, min(100.0, (db - FLOOR_DB) / (CEIL_DB - FLOOR_DB) * 100))


def beep() -> None:
    threading.Thread(target=lambda: winsound.Beep(1000, 140), daemon=True).start()


def _inputs() -> list[tuple[str, int, bool]]:
    """(nome, índice, é_wasapi). Prefere WASAPI (nomes completos); senão, o que houver."""
    found = []
    for i, d in enumerate(sd.query_devices()):
        if d["max_input_channels"] > 0:
            wasapi = "WASAPI" in sd.query_hostapis(d["hostapi"])["name"]
            found.append((d["name"], i, wasapi))
    wasapi_only = [x for x in found if x[2]]
    return wasapi_only or found


def input_devices() -> list[str]:
    names: list[str] = []
    for name, _, _ in _inputs():
        if name not in names:
            names.append(name)
    return names


def resolve_device(name: str | None) -> tuple[int | None, bool]:
    """Nome salvo -> (índice, wasapi). None = padrão do Windows."""
    if name:
        for n, i, w in _inputs():
            if n == name:
                return i, w
        raise RuntimeError(f'o microfone "{name}" não está disponível')
    return None, False


class Engine(QObject):
    level = Signal(float)          # volume suavizado, 0-100
    status = Signal(bool, str)     # (monitorando?, texto)
    warned = Signal(float, float)  # (volume, limite)
    error = Signal(str)
    _raw = Signal(float)

    def __init__(self, cfg: Config) -> None:
        super().__init__()
        self.cfg = cfg
        self.manual = False
        self.window_open = False
        self.test_limit: float | None = None
        self._stream: sd.InputStream | None = None
        self._window: deque[float] = deque(maxlen=8)  # ~400 ms
        self._last_warn = 0.0
        self._last_status: tuple | None = None
        self._last_error = ""
        self._raw.connect(self._on_raw)
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self.tick)

    # --- ciclo de vida -------------------------------------------------
    def start(self) -> None:
        self._timer.start()
        self.tick()

    def stop(self) -> None:
        self._timer.stop()
        self._close_stream()

    def restart_stream(self) -> None:
        self._close_stream()
        self.tick()

    # --- regra ---------------------------------------------------------
    def current_limit(self) -> tuple[float | None, str]:
        if self.test_limit is not None:
            return self.test_limit, "Teste"
        if self.cfg["auto_schedule"]:
            s = self.cfg.active_schedule()
            if s:
                return float(s["limit"]), s["name"]
        if self.manual:
            return float(self.cfg["default_limit"]), "Manual"
        return None, ""

    def tick(self) -> None:
        limit, label = self.current_limit()
        if limit is not None or self.window_open:
            self._open_stream()
        else:
            self._close_stream()
            self.level.emit(0.0)
        active = limit is not None and self._stream is not None
        state = (active, label, limit)
        if state != self._last_status:
            self._last_status = state
            text = f"Monitorando · {label} · limite {limit:.0f}%" if active else "Inativo"
            self.status.emit(active, text)

    def _on_raw(self, pct: float) -> None:
        self._window.append(pct)
        smooth = sum(self._window) / len(self._window)
        self.level.emit(smooth)
        limit, _ = self.current_limit()
        if limit is None or smooth < limit:
            return
        cooldown = TEST_COOLDOWN if self.test_limit is not None else self.cfg["cooldown"]
        now = time.monotonic()
        if now - self._last_warn >= cooldown:
            self._last_warn = now
            beep()
            self.warned.emit(smooth, limit)

    # --- stream --------------------------------------------------------
    def _callback(self, indata, frames, time_info, status) -> None:
        self._raw.emit(to_percent(float(np.sqrt(np.mean(indata**2)))))

    def _open_stream(self) -> None:
        if self._stream is not None:
            return
        try:
            device, wasapi = resolve_device(self.cfg["device"])
            self._stream = sd.InputStream(
                device=device,
                channels=1,
                samplerate=16000,
                blocksize=800,  # 50 ms
                callback=self._callback,
                extra_settings=sd.WasapiSettings(auto_convert=True) if wasapi else None,
            )
            self._stream.start()
            self._window.clear()
            self._last_error = ""
        except Exception as exc:  # microfone ausente/ocupado
            self._stream = None
            msg = f"Não foi possível abrir o microfone: {exc}"
            if msg != self._last_error:
                self._last_error = msg
                self.error.emit(msg)

    def _close_stream(self) -> None:
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None
