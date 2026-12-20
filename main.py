"""Sound Control — ponto de entrada (bandeja do Windows)."""
import sys
import winreg
from pathlib import Path

from PySide6.QtGui import QAction
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from sound_control.config import Config
from sound_control.alarm import Alarm
from sound_control.engine import Engine
from sound_control.icon import make_icon
from sound_control.toast import Toast
from sound_control.ui import MainWindow

SERVER = "SoundControl.SingleInstance"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def autostart_enabled() -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, "SoundControl")
            return True
    except OSError:
        return False


def set_autostart(on: bool) -> None:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            if getattr(sys, "frozen", False):  # executável gerado pelo PyInstaller
                cmd = f'"{sys.executable}" --minimized'
            else:
                pyw = Path(sys.executable).with_name("pythonw.exe")
                exe = pyw if pyw.exists() else Path(sys.executable)
                cmd = f'"{exe}" "{Path(__file__).resolve()}" --minimized'
            winreg.SetValueEx(k, "SoundControl", 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(k, "SoundControl")
            except OSError:
                pass


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Sound Control")
    app.setQuitOnLastWindowClosed(False)

    # instância única: se já roda, apenas pede para abrir a janela
    sock = QLocalSocket()
    sock.connectToServer(SERVER)
    if sock.waitForConnected(300):
        sock.write(b"show")
        sock.waitForBytesWritten(300)
        return 0
    QLocalServer.removeServer(SERVER)
    server = QLocalServer()
    server.listen(SERVER)

    cfg = Config()
    engine = Engine(cfg)
    toast = Toast()
    alarm = Alarm(cfg, toast)
    win = MainWindow(cfg, engine, alarm)
    win.autostart.setChecked(autostart_enabled())
    win.autostart.toggled.connect(set_autostart)

    def show_window() -> None:
        win.showNormal()
        win.raise_()
        win.activateWindow()

    server.newConnection.connect(lambda: (server.nextPendingConnection(), show_window()))
    engine.warned.connect(alarm.fire)
    win.request_preview.connect(lambda: alarm.fire(82, 70))

    # bandeja
    app_icon = make_icon()
    app.setWindowIcon(app_icon)
    on_icon = make_icon("#4ade80", "#16a34a")    # monitorando: verde
    off_icon = make_icon("#9ca3af", "#4b5563")   # inativo: cinza
    tray = QSystemTrayIcon(off_icon)
    tray.setToolTip("Sound Control")
    menu = QMenu()
    open_act = QAction("Abrir configurações", menu)
    open_act.triggered.connect(show_window)
    manual_act = QAction("Monitorar agora", menu, checkable=True)

    def toggle_manual(on: bool) -> None:
        engine.manual = on
        engine.tick()

    manual_act.toggled.connect(toggle_manual)
    quit_act = QAction("Sair", menu)

    def quit_app() -> None:
        win.quitting = True  # senão o closeEvent da janela veta o encerramento
        tray.hide()
        app.quit()

    quit_act.triggered.connect(quit_app)
    for a in (open_act, manual_act):
        menu.addAction(a)
    menu.addSeparator()
    menu.addAction(quit_act)
    tray.setContextMenu(menu)
    tray.activated.connect(lambda r: show_window() if r == QSystemTrayIcon.Trigger else None)

    def on_status(active: bool, text: str) -> None:
        tray.setIcon(on_icon if active else off_icon)
        tray.setToolTip(f"Sound Control — {text}")

    engine.status.connect(on_status)
    engine.error.connect(lambda m: tray.showMessage("Sound Control", m, QSystemTrayIcon.Warning, 6000))
    tray.show()

    engine.start()
    if "--minimized" not in sys.argv:
        show_window()
    code = app.exec()
    engine.stop()
    return code


if __name__ == "__main__":
    sys.exit(main())
