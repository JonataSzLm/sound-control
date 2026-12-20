"""Janela de configuração (tema escuro moderno)."""
from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt, QTime, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QFrame,
                               QHBoxLayout, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QMainWindow, QPushButton,
                               QSlider, QSpinBox, QTabWidget, QTimeEdit, QVBoxLayout,
                               QWidget)

from .config import DAY_LABELS, Config, new_schedule
from .alarm import Alarm
from .alarm_tab import AlarmTab
from .engine import Engine, input_devices

QSS = """
* { font-family: 'Segoe UI Variable', 'Segoe UI'; font-size: 13px; color: #e6e8ee; }
QMainWindow, #root { background: #0f1115; }
#card { background: #171a21; border: 1px solid #262b36; border-radius: 14px; }
#h1 { font-size: 20px; font-weight: 700; }
#h2 { font-size: 14px; font-weight: 600; }
#muted { color: #8b93a7; font-size: 12px; }
#pill { background: #1f2430; border-radius: 12px; padding: 5px 12px; color: #8b93a7; }
#pill[on="true"] { background: #11301f; color: #4ade80; }
QLineEdit, QTimeEdit, QSpinBox, QComboBox {
  background: #0f1115; border: 1px solid #2a3040; border-radius: 9px; padding: 7px 10px;
  selection-background-color: #6366f1; }
QLineEdit:focus, QTimeEdit:focus, QSpinBox:focus, QComboBox:focus { border-color: #6366f1; }
QComboBox::drop-down, QTimeEdit::up-button, QTimeEdit::down-button,
QSpinBox::up-button, QSpinBox::down-button { width: 0; border: none; }
QComboBox QAbstractItemView { background: #171a21; border: 1px solid #2a3040;
  selection-background-color: #6366f1; outline: none; }
QPushButton { background: #232938; border: 1px solid #2f3648; border-radius: 9px; padding: 8px 14px; }
QPushButton:hover { background: #2b3245; }
QPushButton#primary { background: #6366f1; border-color: #6366f1; font-weight: 600; }
QPushButton#primary:hover { background: #7577f5; }
QPushButton#danger { color: #f87171; }
QPushButton#day { padding: 7px 0; min-width: 40px; color: #8b93a7; }
QPushButton#day:checked { background: #6366f1; border-color: #6366f1; color: white; font-weight: 600; }
#path { background: #0f1115; border: 1px solid #2a3040; border-radius: 9px; padding: 8px 10px; }
QTabWidget::pane { border: none; }
QTabBar { background: transparent; }
QTabBar::tab { background: transparent; color: #8b93a7; padding: 9px 18px; margin-right: 6px;
  border-bottom: 2px solid transparent; font-weight: 600; }
QTabBar::tab:hover { color: #e6e8ee; }
QTabBar::tab:selected { color: white; border-bottom: 2px solid #6366f1; }
QListWidget { background: transparent; border: none; outline: none; }
QListWidget::item { background: #1b1f29; border: 1px solid #262b36; border-radius: 12px;
  margin: 0 0 8px 0; }
QListWidget::item:hover { border-color: #3a4156; }
QListWidget::item:selected { background: #1e2234; border-color: #6366f1; }
QSlider::groove:horizontal { height: 6px; background: #2a3040; border-radius: 3px; }
QSlider::sub-page:horizontal { background: #6366f1; border-radius: 3px; }
QSlider::handle:horizontal { background: white; width: 16px; height: 16px; margin: -5px 0;
  border-radius: 8px; }
"""


class Meter(QWidget):
    """Barra de volume ao vivo com marcador do limite."""

    def __init__(self) -> None:
        super().__init__()
        self.value = 0.0
        self.limit: float | None = None
        self.setFixedHeight(34)

    def set_value(self, v: float) -> None:
        self.value = v
        self.update()

    def set_limit(self, v: float | None) -> None:
        self.limit = v
        self.update()

    def paintEvent(self, _) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0, 6, 0, -6)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#232938"))
        p.drawRoundedRect(r, 11, 11)
        w = r.width() * self.value / 100
        if w > 1:
            if self.limit is not None and self.value >= self.limit:
                color = "#ef4444"
            elif self.limit is not None and self.value >= self.limit * 0.8:
                color = "#f59e0b"
            else:
                color = "#22c55e"
            p.setBrush(QColor(color))
            p.drawRoundedRect(QRectF(r.left(), r.top(), max(w, 22), r.height()), 11, 11)
        if self.limit is not None:
            x = r.left() + r.width() * self.limit / 100
            p.setBrush(QColor("white"))
            p.drawRoundedRect(QRectF(x - 1.5, 1, 3, self.height() - 2), 1.5, 1.5)


class Switch(QCheckBox):
    """Interruptor ligado/desligado com bolinha."""

    def sizeHint(self):
        w = 36 + (10 + self.fontMetrics().horizontalAdvance(self.text()) if self.text() else 0)
        return QSize(w, 24)

    def hitButton(self, pos) -> bool:
        return self.rect().contains(pos)

    def paintEvent(self, _) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        y = (self.height() - 20) / 2
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#6366f1" if self.isChecked() else "#3a4156"))
        p.drawRoundedRect(QRectF(0, y, 36, 20), 10, 10)
        p.setBrush(QColor("white"))
        p.drawEllipse(QRectF(18 if self.isChecked() else 2, y + 2, 16, 16))
        if self.text():
            p.setPen(QColor("#e6e8ee"))
            p.drawText(QRectF(46, 0, self.width() - 46, self.height()),
                       Qt.AlignVCenter | Qt.AlignLeft, self.text())


def card(layout: QVBoxLayout | QHBoxLayout | None = None) -> QFrame:
    f = QFrame()
    f.setObjectName("card")
    return f


def day_summary(days: list[int]) -> str:
    d = sorted(days)
    if d == list(range(7)):
        return "Todos os dias"
    if d == list(range(5)):
        return "Seg–Sex"
    if d == [5, 6]:
        return "Fim de semana"
    return ", ".join(DAY_LABELS[i] for i in d) or "Nenhum dia"


class ScheduleRow(QWidget):
    toggled = Signal(str, bool)

    def __init__(self, s: dict) -> None:
        super().__init__()
        self.setAttribute(Qt.WA_TransparentForMouseEvents, False)
        name = QLabel(s["name"])
        name.setObjectName("h2")
        info = QLabel(f'{s["start"]} – {s["end"]}  ·  {day_summary(s["days"])}  ·  limite {s["limit"]}%')
        info.setObjectName("muted")
        col = QVBoxLayout()
        col.setSpacing(2)
        col.addWidget(name)
        col.addWidget(info)
        sw = Switch()
        sw.setChecked(s["enabled"])
        sw.toggled.connect(lambda on, i=s["id"]: self.toggled.emit(i, on))
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 10, 14, 10)
        row.addLayout(col, 1)
        row.addWidget(sw)
        for lbl in (name, info):
            lbl.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setStyleSheet("background: transparent;")


class MainWindow(QMainWindow):
    request_preview = Signal()

    def __init__(self, cfg: Config, engine: Engine, alarm: Alarm) -> None:
        super().__init__()
        self.cfg, self.engine = cfg, engine
        self._loading = False
        self.quitting = False
        self.setWindowTitle("Sound Control")
        self.resize(980, 680)
        self.setStyleSheet(QSS)

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(24, 22, 24, 22)
        outer.setSpacing(16)

        # cabeçalho
        title = QLabel("Sound Control")
        title.setObjectName("h1")
        sub = QLabel("Avisa quando a sua voz passar do volume definido para cada horário.")
        sub.setObjectName("muted")
        tcol = QVBoxLayout()
        tcol.setSpacing(2)
        tcol.addWidget(title)
        tcol.addWidget(sub)
        self.pill = QLabel("Inativo")
        self.pill.setObjectName("pill")
        self.pill.setProperty("on", False)
        head = QHBoxLayout()
        head.addLayout(tcol, 1)
        head.addWidget(self.pill, 0, Qt.AlignTop)
        outer.addLayout(head)

        tabs = QTabWidget()
        tabs.setDocumentMode(True)
        page1_w = QWidget()
        page1 = QVBoxLayout(page1_w)
        page1.setContentsMargins(0, 14, 0, 0)
        page1.setSpacing(16)
        tabs.addTab(page1_w, "Monitoramento")
        tabs.addTab(AlarmTab(cfg, alarm, card, self._field), "Alarme")
        outer.addWidget(tabs, 1)

        # medidor + teste
        mcard = card()
        ml = QVBoxLayout(mcard)
        ml.setContentsMargins(18, 14, 18, 14)
        mhead = QHBoxLayout()
        mt = QLabel("Volume da sua voz agora")
        mt.setObjectName("h2")
        self.level_lbl = QLabel("0%")
        self.level_lbl.setObjectName("muted")
        self.test_btn = QPushButton("▶  Testar")
        self.test_btn.setObjectName("primary")
        self.test_btn.setCheckable(True)
        self.test_btn.toggled.connect(self._toggle_test)
        prev = QPushButton("Pré-visualizar aviso")
        prev.clicked.connect(self.request_preview)
        mhead.addWidget(mt)
        mhead.addWidget(self.level_lbl)
        mhead.addStretch(1)
        mhead.addWidget(prev)
        mhead.addWidget(self.test_btn)
        self.device = QComboBox()
        self.device.setMinimumWidth(320)
        self.device.currentIndexChanged.connect(self._device_changed)
        refresh = QPushButton("↻")
        refresh.setToolTip("Atualizar lista de microfones")
        refresh.setFixedWidth(40)
        refresh.clicked.connect(self._fill_devices)
        drow = QHBoxLayout()
        drow.addWidget(self.device, 1)
        drow.addWidget(refresh)
        self._fill_devices()
        self.meter = Meter()
        self.test_hint = QLabel("Fale no microfone para ver o nível. A linha branca é o limite do horário selecionado.")
        self.test_hint.setObjectName("muted")
        ml.addWidget(self._field("Microfone monitorado", drow))
        ml.addLayout(mhead)
        ml.addWidget(self.meter)
        ml.addWidget(self.test_hint)
        page1.addWidget(mcard)

        # lista + editor
        mid = QHBoxLayout()
        mid.setSpacing(16)
        page1.addLayout(mid, 1)

        left = QVBoxLayout()
        lhead = QHBoxLayout()
        lt = QLabel("Horários")
        lt.setObjectName("h2")
        add = QPushButton("＋  Novo horário")
        add.clicked.connect(self._add)
        lhead.addWidget(lt, 1)
        lhead.addWidget(add)
        self.list = QListWidget()
        self.list.setSelectionMode(QAbstractItemView.SingleSelection)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.list.currentRowChanged.connect(self._select)
        self.empty = QLabel("Nenhum horário ainda.\nClique em “Novo horário” para definir\n"
                            "os dias, a hora e o volume máximo.")
        self.empty.setObjectName("muted")
        self.empty.setAlignment(Qt.AlignCenter)
        left.addLayout(lhead)
        left.addWidget(self.empty, 1)
        left.addWidget(self.list, 1)
        mid.addLayout(left, 5)

        self.editor = card()
        el = QVBoxLayout(self.editor)
        el.setContentsMargins(20, 18, 20, 18)
        el.setSpacing(12)
        et = QLabel("Editar horário")
        et.setObjectName("h2")
        self.name = QLineEdit()
        self.name.textEdited.connect(self._edited)
        self.start = QTimeEdit()
        self.end = QTimeEdit()
        for t in (self.start, self.end):
            t.setDisplayFormat("HH:mm")
            t.timeChanged.connect(self._edited)
        times = QHBoxLayout()
        times.addWidget(self._field("Início", self.start))
        times.addWidget(self._field("Fim", self.end))
        self.day_btns: list[QPushButton] = []
        days = QHBoxLayout()
        days.setSpacing(6)
        for i, label in enumerate(DAY_LABELS):
            b = QPushButton(label)
            b.setObjectName("day")
            b.setCheckable(True)
            b.toggled.connect(self._edited)
            self.day_btns.append(b)
            days.addWidget(b)
        self.limit = QSlider(Qt.Horizontal)
        self.limit.setRange(5, 100)
        self.limit.valueChanged.connect(self._edited)
        self.limit_lbl = QLabel()
        self.limit_lbl.setObjectName("h2")
        lrow = QHBoxLayout()
        lrow.addWidget(self.limit, 1)
        lrow.addWidget(self.limit_lbl)
        hint = QLabel("Volume máximo: o aviso dispara quando a voz passar desse valor.")
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        self.delete = QPushButton("Excluir horário")
        self.delete.setObjectName("danger")
        self.delete.clicked.connect(self._delete)
        el.addWidget(et)
        el.addWidget(self._field("Nome", self.name))
        el.addLayout(times)
        el.addWidget(self._field("Dias da semana", days))
        el.addWidget(self._field("Volume máximo", lrow))
        el.addWidget(hint)
        el.addStretch(1)
        el.addWidget(self.delete, 0, Qt.AlignLeft)
        mid.addWidget(self.editor, 6)

        # rodapé: configurações gerais
        foot = card()
        fl = QHBoxLayout(foot)
        fl.setContentsMargins(18, 12, 18, 12)
        fl.setSpacing(18)
        self.cooldown = QSpinBox()
        self.cooldown.setRange(5, 3600)
        self.cooldown.setSuffix(" s")
        self.cooldown.setValue(cfg["cooldown"])
        self.cooldown.valueChanged.connect(self._general_changed)
        self.auto = Switch("Seguir horários automaticamente")
        self.auto.setChecked(cfg["auto_schedule"])
        self.auto.toggled.connect(self._general_changed)
        self.autostart = Switch("Iniciar com o Windows")
        fl.addWidget(self._field("Espera entre avisos", self.cooldown))
        fl.addStretch(1)
        fl.addWidget(self.auto)
        fl.addWidget(self.autostart)
        page1.addWidget(foot)

        engine.level.connect(self._on_level)
        engine.status.connect(self._on_status)
        self._refresh_list()

    # --- helpers -------------------------------------------------------
    @staticmethod
    def _field(label: str, inner) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(0, 0, 0, 0)
        l.setSpacing(5)
        cap = QLabel(label)
        cap.setObjectName("muted")
        l.addWidget(cap)
        if isinstance(inner, QWidget):
            l.addWidget(inner)
        else:
            l.addLayout(inner)
        return w

    def _current(self) -> dict | None:
        row = self.list.currentRow()
        schedules = self.cfg["schedules"]
        return schedules[row] if 0 <= row < len(schedules) else None

    def _refresh_list(self, select: int | None = None) -> None:
        keep = self.list.currentRow() if select is None else select
        self._loading = True
        self.list.clear()
        for s in self.cfg["schedules"]:
            item = QListWidgetItem()
            row = ScheduleRow(s)
            row.toggled.connect(self._row_toggled)
            item.setSizeHint(QSize(0, 68))
            self.list.addItem(item)
            self.list.setItemWidget(item, row)
        self._loading = False
        n = len(self.cfg["schedules"])
        self.empty.setVisible(n == 0)
        self.list.setVisible(n > 0)
        if n:
            self.list.setCurrentRow(min(max(keep, 0), n - 1))
        self._select(self.list.currentRow())

    def _select(self, _row: int) -> None:
        s = self._current()
        self.editor.setEnabled(s is not None)
        if s is None:
            self.meter.set_limit(None)
            return
        self._loading = True
        self.name.setText(s["name"])
        self.start.setTime(QTime.fromString(s["start"], "HH:mm"))
        self.end.setTime(QTime.fromString(s["end"], "HH:mm"))
        for i, b in enumerate(self.day_btns):
            b.setChecked(i in s["days"])
        self.limit.setValue(s["limit"])
        self.limit_lbl.setText(f'{s["limit"]}%')
        self._loading = False
        self._apply_test_limit()

    def _edited(self, *_) -> None:
        if self._loading:
            return
        s = self._current()
        if s is None:
            return
        s["name"] = self.name.text().strip() or "Sem nome"
        s["start"] = self.start.time().toString("HH:mm")
        s["end"] = self.end.time().toString("HH:mm")
        s["days"] = [i for i, b in enumerate(self.day_btns) if b.isChecked()]
        s["limit"] = self.limit.value()
        self.limit_lbl.setText(f'{s["limit"]}%')
        self._apply_test_limit()
        self._save()
        # atualiza só o cartão da lista (sem perder o foco do editor)
        row = self.list.currentRow()
        item = self.list.item(row)
        w = ScheduleRow(s)
        w.toggled.connect(self._row_toggled)
        self.list.setItemWidget(item, w)

    def _row_toggled(self, sid: str, on: bool) -> None:
        for s in self.cfg["schedules"]:
            if s["id"] == sid:
                s["enabled"] = on
        self._save()

    def _add(self) -> None:
        self.cfg["schedules"].append(new_schedule(f'Horário {len(self.cfg["schedules"]) + 1}'))
        self._save()
        self._refresh_list(select=len(self.cfg["schedules"]) - 1)
        self.name.setFocus()
        self.name.selectAll()

    def _delete(self) -> None:
        row = self.list.currentRow()
        if row < 0:
            return
        del self.cfg["schedules"][row]
        self._save()
        self._refresh_list(select=row)

    def _fill_devices(self) -> None:
        saved = self.cfg["device"]
        self.device.blockSignals(True)
        self.device.clear()
        self.device.addItem("Padrão do Windows", None)
        names = input_devices()
        for n in names:
            self.device.addItem(n, n)
        if saved and saved not in names:  # microfone desconectado: mantém a escolha
            self.device.addItem(f"{saved} (indisponível)", saved)
        self.device.setCurrentIndex(max(self.device.findData(saved), 0))
        self.device.blockSignals(False)

    def _device_changed(self) -> None:
        self.cfg["device"] = self.device.currentData()
        self.cfg.save()
        self.engine.restart_stream()

    def _general_changed(self, *_) -> None:
        self.cfg["cooldown"] = self.cooldown.value()
        self.cfg["auto_schedule"] = self.auto.isChecked()
        self._save()

    def _save(self) -> None:
        self.cfg.save()
        self.engine.tick()

    # --- teste ao vivo -------------------------------------------------
    def _apply_test_limit(self) -> None:
        s = self._current()
        self.meter.set_limit(s["limit"] if s else None)
        if self.test_btn.isChecked():
            self.engine.test_limit = float(s["limit"]) if s else None

    def _toggle_test(self, on: bool) -> None:
        self.test_btn.setText("■  Parar teste" if on else "▶  Testar")
        self.test_hint.setText(
            "Teste ligado: fale acima da linha branca para ouvir o beep e ver o aviso (a cada 4 s)."
            if on else
            "Fale no microfone para ver o nível. A linha branca é o limite do horário selecionado.")
        s = self._current()
        self.engine.test_limit = float(s["limit"]) if (on and s) else None
        self.engine.tick()

    def _on_level(self, v: float) -> None:
        self.meter.set_value(v)
        self.level_lbl.setText(f"{v:.0f}%")

    def _on_status(self, active: bool, text: str) -> None:
        self.pill.setText(("●  " if active else "○  ") + text)
        self.pill.setProperty("on", active)
        self.pill.style().unpolish(self.pill)
        self.pill.style().polish(self.pill)

    # --- janela --------------------------------------------------------
    def showEvent(self, e) -> None:
        self.engine.window_open = True
        self.engine.tick()
        super().showEvent(e)

    def closeEvent(self, e) -> None:  # fecha para a bandeja
        if self.quitting:
            e.accept()
            return
        e.ignore()
        self.test_btn.setChecked(False)
        self.hide()
        self.engine.window_open = False
        self.engine.tick()
