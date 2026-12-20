"""Configuração persistida em %APPDATA%\\SoundControl\\config.json e regras de horário."""
from __future__ import annotations

import copy
import json
import os
import uuid
from datetime import datetime, time
from pathlib import Path

CONFIG_DIR = Path(os.environ.get("APPDATA", Path.home())) / "SoundControl"
CONFIG_FILE = CONFIG_DIR / "config.json"

DAY_LABELS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]


def new_schedule(name: str = "Novo horário") -> dict:
    return {
        "id": uuid.uuid4().hex[:8],
        "name": name,
        "days": [0, 1, 2, 3, 4],
        "start": "09:00",
        "end": "18:00",
        "limit": 70,
        "enabled": True,
    }


DEFAULTS = {
    "cooldown": 60,          # segundos entre avisos
    "device": None,          # nome do microfone (None = padrão do Windows)
    "auto_schedule": True,   # monitorar automaticamente nos horários
    "default_limit": 70,     # limite usado no modo manual fora de horários
    "schedules": [],
    "alarm": {
        "sound": None,       # caminho de um áudio (None = beep padrão)
        "volume": 80,        # 0-100
        "output": None,      # dispositivo de saída (None = padrão do Windows)
        "title": "Fale mais baixo",
        "message": "Volume da voz em {nivel}% (limite {limite}%)",
    },
}


def parse_time(text: str) -> time:
    h, m = text.split(":")
    return time(int(h), int(m))


def schedule_active(s: dict, now: datetime) -> bool:
    if not s.get("enabled", True):
        return False
    days = set(s.get("days", []))
    start, end = parse_time(s["start"]), parse_time(s["end"])
    t = now.time().replace(second=0, microsecond=0)
    wd = now.weekday()
    if start == end:                      # dia inteiro
        return wd in days
    if start < end:
        return wd in days and start <= t < end
    # atravessa a meia-noite (ex.: 22:00 -> 02:00)
    return (wd in days and t >= start) or (((wd - 1) % 7) in days and t < end)


class Config:
    def __init__(self) -> None:
        self.data: dict = copy.deepcopy(DEFAULTS)
        self.load()

    def load(self) -> None:
        try:
            saved = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            alarm = {**DEFAULTS["alarm"], **saved.pop("alarm", {})}
            self.data.update(saved)
            self.data["alarm"] = alarm
        except (OSError, ValueError):
            self.save()  # primeira execução: sem horários, o usuário cria os seus

    def save(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        tmp = CONFIG_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(CONFIG_FILE)

    def __getitem__(self, key):
        return self.data[key]

    def __setitem__(self, key, value) -> None:
        self.data[key] = value

    def active_schedule(self, now: datetime | None = None) -> dict | None:
        now = now or datetime.now()
        for s in self.data["schedules"]:
            if schedule_active(s, now):
                return s
        return None
