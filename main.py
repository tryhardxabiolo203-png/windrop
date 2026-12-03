from __future__ import annotations
import asyncio, threading, socket, os, io, time, shutil, sys
from pathlib import Path
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QPushButton, QGraphicsDropShadowEffect,
    QSystemTrayIcon, QMenu)
from PySide6.QtGui import (QPixmap, QPainter, QColor, QPen, QBrush, QFont,
    QRadialGradient, QMouseEvent, QImage, QIcon, QAction, QPainterPath, QGuiApplication)
from PySide6.QtCore import (Qt, Signal, QObject, QTimer, QPropertyAnimation,
    QEasingCurve, QRect, QPointF, QRectF)
from server import start_server, SERVER_STATE
from ble import start_ble_advertiser

ROOT      = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
ICON_PNG  = ROOT / "icon.png"
ICON_ICO  = ROOT / "icon.ico"
PENDING   = Path.home() / "AppData" / "Local" / "Windrop" / "pending"
ACCEPTED  = Path.home() / "Desktop"  / "Fotos y Videos iPhones"
PENDING.mkdir(parents=True, exist_ok=True)
ACCEPTED.mkdir(parents=True, exist_ok=True)

IMG_EXT = {".jpg",".jpeg",".png",".heic",".heif",".webp",".gif",".bmp"}
VID_EXT = {".mp4",".mov",".m4v",".avi",".mkv",".webm"}

# windows taskbar grouping — unique AppUserModelID so icon sticks
try:
    import ctypes
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("windrop.app.1")
except Exception:
    pass

def lan_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80)); ip = s.getsockname()[0]
    except Exception: ip = "127.0.0.1"
    finally: s.close()
    return ip

class Bridge(QObject):
    incoming = Signal(str, str)

# ---------- radar ----------
class Radar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(360, 360)
        self._phase = 0.0
        t = QTimer(self); t.timeout.connect(self._tick); t.start(33)
    def _tick(self):
        self._phase = (self._phase + 0.012) % 1.0; self.update()
    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height(); cx, cy = w/2, h/2
        r_max = min(w, h) * 0.46
        g = QRadialGradient(cx, cy, r_max*1.4)
        g.setColorAt(0.0, QColor(10,132,255,70))
        g.setColorAt(0.5, QColor(10,132,255,20))
        g.setColorAt(1.0, QColor(10,132,255,0))
        p.setBrush(QBrush(g)); p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(cx, cy), r_max*1.35, r_max*1.35)
        p.setBrush(Qt.NoBrush)
        for i, frac in enumerate([0.35, 0.6, 0.85, 1.0]):
            pen = QPen(QColor(10,132,255,70-i*10), 1.2); p.setPen(pen)
            p.drawEllipse(QPointF(cx, cy), r_max*frac, r_max*frac)
        for k in range(3):
            t = (self._phase + k/3.0) % 1.0
            rr = r_max * t
            pen = QPen(QColor(10,132,255, int(200*(1.0-t))), 2.2); p.setPen(pen)
            p.drawEllipse(QPointF(cx, cy), rr, rr)
        core = QRadialGradient(cx, cy, r_max*0.22)
        core.setColorAt(0.0, QColor(255,255,255,240))
        core.setColorAt(0.6, QColor(10,132,255,220))
        core.setColorAt(1.0, QColor(10,132,255,0))
        p.setBrush(QBrush(core)); p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(cx, cy), r_max*0.22, r_max*0.22)
        p.setPen(QPen(QColor(255,255,255,255), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        s = r_max*0.11
        p.drawLine(QPointF(cx, cy-s), QPointF(cx, cy+s))
        p.drawLine(QPointF(cx, cy-s), QPointF(cx+s*0.7, cy-s*0.4))
        p.drawLine(QPointF(cx+s*0.7, cy-s*0.4), QPointF(cx, cy+s*0.4))
        p.drawLine(QPointF(cx, cy-s*0.4), QPointF(cx+s*0.7, cy+s*0.4))
        p.drawLine(QPointF(cx+s*0.7, cy+s*0.4), QPointF(cx, cy+s))
        p.end()

# ---------- card ----------
class IncomingCard(QWidget):
    accepted = Signal(str); rejected = Signal(str)
    def __init__(self, parent):
        super().__init__(parent)
        self._path: str | None = None
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setObjectName("card")
        self.setStyleSheet("QWidget#card{background:rgba(28,28,30,235);border-radius:28px;}")
        sh = QGraphicsDropShadowEffect(self); sh.setBlurRadius(60); sh.setOffset(0,10)
        sh.setColor(QColor(0,0,0,180)); self.setGraphicsEffect(sh)
        lay = QVBoxLayout(self); lay.setContentsMargins(22,22,22,22); lay.setSpacing(14)
        self.thumb = QLabel(); self.thumb.setAlignment(Qt.AlignCenter)
        self.thumb.setFixedSize(300,300)
        self.thumb.setStyleSheet("border-radius:20px;background:#111;")
        lay.addWidget(self.thumb, 0, Qt.AlignCenter)
        self.name_lbl = QLabel("—"); self.name_lbl.setAlignment(Qt.AlignCenter)
        self.name_lbl.setWordWrap(True)
        self.name_lbl.setStyleSheet("color:white;font:600 16px 'Segoe UI';")
        lay.addWidget(self.name_lbl)
        self.meta_lbl = QLabel(""); self.meta_lbl.setAlignment(Qt.AlignCenter)
        self.meta_lbl.setStyleSheet("color:#8e8e93;font:500 13px 'Segoe UI';")
        lay.addWidget(self.meta_lbl)
        row = QHBoxLayout(); row.setSpacing(12)
        self.btn_rej = QPushButton("Rechazar"); self.btn_acc = QPushButton("Aceptar")
        for b, col in [(self.btn_rej,"#3a3a3c"),(self.btn_acc,"#0a84ff")]:
            b.setFixedHeight(44); b.setCursor(Qt.PointingHandCursor)
            b.setStyleSheet(f"QPushButton{{background:{col};color:white;border:0;"
                            f"border-radius:22px;font:600 15px 'Segoe UI';padding:0 22px;}}")
        row.addWidget(self.btn_rej); row.addWidget(self.btn_acc)
        lay.addLayout(row)
        self.btn_acc.clicked.connect(lambda: self._decide(True))
        self.btn_rej.clicked.connect(lambda: self._decide(False))
        self.hide(); self.resize(360, 520)
    def _decide(self, ok):
        if self._path: (self.accepted if ok else self.rejected).emit(self._path)
        self._path = None; self.hide()
    def show_for(self, path):
        self._path = path; p = Path(path)
        self.name_lbl.setText(p.name.split("__",1)[-1])
        size = p.stat().st_size if p.exists() else 0
        self.meta_lbl.setText(f"{_pretty(size)}  ·  desde iPhone")
        self.thumb.setPixmap(_thumb(p, 300))
        self.show(); self.raise_(); self._anim_in()
    def _anim_in(self):
        parent = self.parent()
        if not parent: return
        end = QRect((parent.width()-self.width())//2,
                    (parent.height()-self.height())//2,
                    self.width(), self.height())
        start = QRect(end.x()+int(end.width()*0.35),
                      end.y()+int(end.height()*0.35),
                      int(end.width()*0.3), int(end.height()*0.3))
        self.setGeometry(start)
        self._a = QPropertyAnimation(self, b"geometry"); self._a.setDuration(380)
        self._a.setStartValue(start); self._a.setEndValue(end)
        self._a.setEasingCurve(QEasingCurve.OutBack); self._a.start()

def _pretty(n):
    for u in ("B","KB","MB","GB"):
        if n < 1024: return f"{n:.0f} {u}"
        n /= 1024
    return f"{n:.1f} TB"

def _thumb(p: Path, side: int) -> QPixmap:
    ext = p.suffix.lower()
    if ext in IMG_EXT and ext not in {".heic",".heif"}:
        img = QImage(str(p))
        if not img.isNull():
            pm = QPixmap.fromImage(img).scaled(side, side,
                 Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            return _rounded(pm, side, 20)
    pm = QPixmap(side, side); pm.fill(Qt.transparent)
    pr = QPainter(pm); pr.setRenderHint(QPainter.Antialiasing)
    pr.setBrush(QColor("#1c1c1e")); pr.setPen(Qt.NoPen)
    pr.drawRoundedRect(0,0,side,side,20,20)
    pr.setPen(QColor("white")); pr.setFont(QFont("Segoe UI",18,QFont.DemiBold))
    kind = "VIDEO" if ext in VID_EXT else ext.upper().strip(".") or "FILE"
    pr.drawText(pm.rect(), Qt.AlignCenter, kind); pr.end()
    return pm

def _rounded(pm: QPixmap, side: int, radius: int) -> QPixmap:
    out = QPixmap(side, side); out.fill(Qt.transparent)
    p = QPainter(out); p.setRenderHint(QPainter.Antialiasing)
    path = QPainterPath(); path.addRoundedRect(QRectF(0,0,side,side), radius, radius)
    p.setClipPath(path)
    x = (pm.width()-side)//2; y = (pm.height()-side)//2
    p.drawPixmap(-x,-y, pm); p.end()
    return out

# ---------- clickable url label ----------
class UrlPill(QLabel):
    def __init__(self, url: str, on_copy):
        super().__init__(url); self._url = url; self._on_copy = on_copy
        self._base = url
        self.setAlignment(Qt.AlignCenter)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("Clic para copiar")
        self._style(False)
    def _style(self, flash: bool):
        bg  = "rgba(48,209,88,0.25)" if flash else "rgba(10,132,255,0.18)"
        br  = "rgba(48,209,88,0.55)" if flash else "rgba(10,132,255,0.35)"
        fg  = "#b6f0c9" if flash else "#cfe3ff"
        self.setStyleSheet(f"""
            color:{fg};background:{bg};border:1px solid {br};
            border-radius:14px;padding:8px 14px;font:600 13px 'Consolas';
        """)
    def mousePressEvent(self, _):
        QGuiApplication.clipboard().setText(self._url)
        self.setText("copiado ✓"); self._style(True)
        QTimer.singleShot(1200, self._restore)
        if self._on_copy: self._on_copy()
    def _restore(self):
        self.setText(self._base); self._style(False)

# ---------- main window ----------
class Main(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(560, 760)
        self._drag = None; self._quit = False

        self.bridge = Bridge()
        SERVER_STATE["bridge"] = self.bridge
        SERVER_STATE["pending"] = PENDING
        self.bridge.incoming.connect(self.on_incoming)

        root = QWidget(); root.setObjectName("root")
        root.setStyleSheet("""
            QWidget#root{background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                stop:0 #0b1220, stop:0.5 #0a1830, stop:1 #060a16);
                border-radius:28px;}
            QLabel{color:#f2f2f7;}
        """)
        self.setCentralWidget(root)
        v = QVBoxLayout(root); v.setContentsMargins(22,16,22,22); v.setSpacing(12)

        # title bar
        top = QHBoxLayout()
        dot = QLabel("●"); dot.setStyleSheet("color:#30d158;font-size:14px;")
        title = QLabel("Windrop  ·  Windows Desktop")
        title.setStyleSheet("color:white;font:700 15px 'Segoe UI';")
        self.btn_min = QPushButton("—"); self.btn_close = QPushButton("×")
        for b in (self.btn_min, self.btn_close):
            b.setFixedSize(28,28); b.setCursor(Qt.PointingHandCursor)
            b.setStyleSheet("""
                QPushButton{background:rgba(255,255,255,0.08);color:white;border:0;
                border-radius:14px;font:600 14px 'Segoe UI';}
                QPushButton:hover{background:rgba(255,255,255,0.16);}
            """)
        self.btn_min.clicked.connect(self.showMinimized)
        self.btn_close.clicked.connect(self.hide_to_tray)
        top.addWidget(dot); top.addSpacing(4); top.addWidget(title); top.addStretch()
        top.addWidget(self.btn_min); top.addWidget(self.btn_close)
        v.addLayout(top)

        self.radar = Radar(root); v.addWidget(self.radar, 1)

        self.name_big = QLabel("Windows Desktop")
        self.name_big.setAlignment(Qt.AlignCenter)
        self.name_big.setStyleSheet("color:white;font:700 22px 'Segoe UI';")
        v.addWidget(self.name_big)

        self.status = QLabel("escuchando  ·  esperando iPhone")
        self.status.setAlignment(Qt.AlignCenter)
        self.status.setStyleSheet("color:#9aa0a6;font:500 13px 'Segoe UI';")
        v.addWidget(self.status)

        ip = lan_ip(); port = 8777
        self.url = f"http://{ip}:{port}"
        self.pill = UrlPill(self.url, on_copy=lambda: self.status.setText("URL copiada al portapapeles"))
        row = QHBoxLayout(); row.addStretch(); row.addWidget(self.pill); row.addStretch()
        v.addLayout(row)

        foot = QLabel(f"entrantes aceptados →  {ACCEPTED}")
        foot.setAlignment(Qt.AlignCenter); foot.setWordWrap(True)
        foot.setStyleSheet("color:#6e7681;font:500 11px 'Segoe UI';")
        v.addWidget(foot)

        self.card = IncomingCard(root)
        self.card.accepted.connect(self._accept)
        self.card.rejected.connect(self._reject)

        self._build_tray()

        threading.Thread(target=start_server, args=(port,), daemon=True).start()
        threading.Thread(target=self._ble_loop, daemon=True).start()

    # ---- system tray ----
    def _build_tray(self):
        icon = QIcon(str(ICON_PNG))
        self.tray = QSystemTrayIcon(icon, self)
        self.tray.setToolTip("Windrop — Windows Desktop")
        menu = QMenu()
        a_show = QAction("Mostrar ventana", self); a_show.triggered.connect(self._reveal)
        a_copy = QAction("Copiar URL", self)
        a_copy.triggered.connect(lambda: (QGuiApplication.clipboard().setText(self.url),
                                           self.tray.showMessage("Windrop","URL copiada",icon,1500)))
        a_open = QAction("Abrir carpeta de entrantes", self)
        a_open.triggered.connect(lambda: os.startfile(str(ACCEPTED)))
        a_quit = QAction("Salir", self); a_quit.triggered.connect(self._real_quit)
        for a in (a_show, a_copy, a_open): menu.addAction(a)
        menu.addSeparator(); menu.addAction(a_quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._tray_click)
        self.tray.show()

    def _tray_click(self, reason):
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self._reveal()

    def _reveal(self):
        self.showNormal(); self.raise_(); self.activateWindow()

    def hide_to_tray(self):
        self.hide()
        self.tray.showMessage("Windrop sigue en segundo plano",
                              "Clic en el icono de la bandeja para abrir.",
                              QIcon(str(ICON_PNG)), 1800)

    def closeEvent(self, e):
        if not self._quit:
            e.ignore(); self.hide_to_tray()
        else:
            super().closeEvent(e)

    def _real_quit(self):
        self._quit = True; self.tray.hide(); QApplication.quit()

    # ---- drag frameless ----
    def mousePressEvent(self, e: QMouseEvent):
        if e.button() == Qt.LeftButton:
            self._drag = e.globalPosition().toPoint() - self.frameGeometry().topLeft()
    def mouseMoveEvent(self, e: QMouseEvent):
        if self._drag is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint() - self._drag)
    def mouseReleaseEvent(self, _): self._drag = None

    def _ble_loop(self):
        asyncio.run(start_ble_advertiser("Windows Desktop", self.url,
                    log=lambda s: self.bridge.incoming.emit("ble", s)))

    def on_incoming(self, kind, payload):
        if kind == "pending":
            self.status.setText("archivo entrante desde iPhone")
            self._reveal()
            self.card.show_for(payload)
        elif kind == "message":
            self.status.setText(f"mensaje: {payload[:60]}")

    def _accept(self, src):
        p = Path(src); final = p.name.split("__",1)[-1]
        dest = ACCEPTED / final; i = 1
        while dest.exists():
            dest = ACCEPTED / f"{dest.stem} ({i}){dest.suffix}"; i += 1
        try:
            shutil.move(str(p), str(dest))
            self.status.setText(f"guardado  ·  {dest.name}")
            self.tray.showMessage("Windrop", f"Guardado: {dest.name}",
                                  QIcon(str(ICON_PNG)), 2000)
        except Exception as e:
            self.status.setText(f"error guardando: {e}")

    def _reject(self, src):
        try: Path(src).unlink(missing_ok=True)
        except Exception: pass
        self.status.setText("rechazado")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setWindowIcon(QIcon(str(ICON_PNG)))
    app.setQuitOnLastWindowClosed(False)   # vive en bandeja
    w = Main(); w.setWindowIcon(QIcon(str(ICON_PNG))); w.show()
    sys.exit(app.exec())
