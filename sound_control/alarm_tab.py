"""Aba "Alarme": som, volume, dispositivo de saída e mensagem do aviso."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QFileDialog, QHBoxLayout, QLabel,
                               QLineEdit, QPushButton, QSlider, QVBoxLayout, QWidget)

from .alarm import Alarm, output_devices
from .config import Config


class AlarmTab(QWidget):
    def __init__(self, cfg: Config, alarm: Alarm, card, field) -> None:
        super().__init__()
        self.cfg, self.alarm = cfg, alarm
        a = cfg["alarm"]
        self._loading = True

        # som
        self.sound_lbl = QLabel()
        self.sound_lbl.setObjectName("path")
        pick = QPushButton("Escolher arquivo…")
        pick.clicked.connect(self._pick)
        reset = QPushButton("Beep padrão")
        reset.clicked.connect(self._reset_sound)
        srow = QHBoxLayout()
        srow.addWidget(self.sound_lbl, 1)
        srow.addWidget(pick)
        srow.addWidget(reset)

        # volume
        self.volume = QSlider(Qt.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setValue(a["volume"])
        self.volume.valueChanged.connect(self._changed)
        self.volume_lbl = QLabel()
        self.volume_lbl.setObjectName("h2")
        self.volume_lbl.setMinimumWidth(46)
        vrow = QHBoxLayout()
        vrow.addWidget(self.volume, 1)
        vrow.addWidget(self.volume_lbl)

        # saída
        self.output = QComboBox()
        self.output.currentIndexChanged.connect(self._changed)
        refresh = QPushButton("↻")
        refresh.setFixedWidth(40)
        refresh.setToolTip("Atualizar lista de dispositivos")
        refresh.clicked.connect(self._fill_outputs)
        orow = QHBoxLayout()
        orow.addWidget(self.output, 1)
        orow.addWidget(refresh)
        self._fill_outputs()

        # mensagem
        self.title = QLineEdit(a["title"])
        self.message = QLineEdit(a["message"])
        for e in (self.title, self.message):
            e.textEdited.connect(self._changed)
        hint = QLabel("Use {nivel} para o volume medido e {limite} para o limite do horário.")
        hint.setObjectName("muted")

        play = QPushButton("▶  Testar alarme")
        play.setObjectName("primary")
        play.clicked.connect(lambda: alarm.fire(82, 70))
        prow = QHBoxLayout()
        prow.addWidget(play)
        prow.addStretch(1)

        box = card()
        bl = QVBoxLayout(box)
        bl.setContentsMargins(22, 20, 22, 20)
        bl.setSpacing(14)
        head = QLabel("Som do alarme")
        head.setObjectName("h2")
        bl.addWidget(head)
        bl.addWidget(field("Arquivo de áudio (wav, mp3, ogg, flac…)", srow))
        bl.addWidget(field("Volume do alarme", vrow))
        bl.addWidget(field("Dispositivo que emite o aviso", orow))
        head2 = QLabel("Mensagem do aviso")
        head2.setObjectName("h2")
        bl.addSpacing(6)
        bl.addWidget(head2)
        bl.addWidget(field("Título", self.title))
        bl.addWidget(field("Mensagem", self.message))
        bl.addWidget(hint)
        bl.addSpacing(6)
        bl.addLayout(prow)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 12, 0, 0)
        outer.addWidget(box)
        outer.addStretch(1)
        self._loading = False
        self._refresh_labels()

    def _fill_outputs(self) -> None:
        saved = self.cfg["alarm"]["output"]
        self.output.blockSignals(True)
        self.output.clear()
        self.output.addItem("Padrão do Windows", None)
        names = output_devices()
        for n in names:
            self.output.addItem(n, n)
        if saved and saved not in names:
            self.output.addItem(f"{saved} (indisponível)", saved)
        self.output.setCurrentIndex(max(self.output.findData(saved), 0))
        self.output.blockSignals(False)

    def _refresh_labels(self) -> None:
        sound = self.cfg["alarm"]["sound"]
        if sound and not Path(sound).exists():
            self.sound_lbl.setText(f"{Path(sound).name} (não encontrado — usando o beep)")
        else:
            self.sound_lbl.setText(Path(sound).name if sound else "Beep padrão")
        self.volume_lbl.setText(f"{self.volume.value()}%")

    def _pick(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Escolher som do alarme", str(Path.home() / "Music"),
            "Áudio (*.wav *.mp3 *.ogg *.flac *.m4a *.wma *.aac);;Todos os arquivos (*)")
        if path:
            self.cfg["alarm"]["sound"] = path
            self._save()

    def _reset_sound(self) -> None:
        self.cfg["alarm"]["sound"] = None
        self._save()

    def _changed(self, *_) -> None:
        if self._loading:
            return
        a = self.cfg["alarm"]
        a["volume"] = self.volume.value()
        a["output"] = self.output.currentData()
        a["title"] = self.title.text()
        a["message"] = self.message.text()
        self._save()

    def _save(self) -> None:
        self._refresh_labels()
        self.cfg.save()
        self.alarm.reload()
