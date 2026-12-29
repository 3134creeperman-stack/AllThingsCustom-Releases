import os, sys, json, time, math, wave, struct, ctypes, subprocess, threading, urllib.request
from PySide6.QtCore import Qt, QTimer, QPointF, QRectF, Signal, QObject
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QRadialGradient, QFont, QPainterPath
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QTextEdit, QListWidget, QDialog, QFrame, QMessageBox, QComboBox
)

APP_VERSION = "1.1.0"
REPO_SLUG = "3134creeperman-stack/AllThingsCustom-Releases"
DATA_DIR = os.path.join(os.path.expanduser("~"), "HubOfAllThingsCustom")
os.makedirs(DATA_DIR, exist_ok=True)
PROGS_FILE = os.path.join(DATA_DIR, "programs.json")
NODES_FILE = os.path.join(DATA_DIR, "nodes.json")
TASKS_FILE = os.path.join(DATA_DIR, "tasks.json")
STATE_FILE = os.path.join(DATA_DIR, "win_state.json")

DEFAULT_PROGS = [
    {"id": "w1", "name": "Focus Workspace Launcher", "modeID": "shell", "content": "start https://youtube.com notepad.exe\necho Focus workspace launched!"},
    {"id": "w2", "name": "Clipboard Text Cleaner", "modeID": "shell", "content": "powershell -NoProfile -Command \"$t = Get-Clipboard; ($t -replace '\\s+', ' ').Trim() | Set-Clipboard; Write-Output 'Cleaned clipboard formatting!'\""},
    {"id": "w3", "name": "Wi-Fi & IP Diagnostics", "modeID": "shell", "content": "powershell -NoProfile -Command \"Get-NetIPAddress -AddressFamily IPv4 | Where-Object {$_.InterfaceAlias -notlike '*Loopback*'} | Select-Object InterfaceAlias, IPAddress; ping -n 2 1.1.1.1\""},
    {"id": "w4", "name": "Auto-Typer Greeting Macro", "modeID": "typer", "content": "Hey! Just checking in—let me know when you are ready to hop on."},
    {"id": "w5", "name": "AI Quick Note Summarizer", "modeID": "ai", "content": "Summarize the key action items from this text in 3 short bullet points:\n\n[Paste your notes here]"}
]

DEFAULT_NODES = [
    {"id": "core",        "title": "Command Core",     "gx": 0,  "gy": 0,  "color": "#06B6D4", "parent": None},
    {"id": "executables", "title": "Executables",      "gx": 0,  "gy": -1, "color": "#10B981", "parent": "core"},
    {"id": "scratchpad",  "title": "Task Board",       "gx": 0,  "gy": -2, "color": "#10B981", "parent": "executables"},
    {"id": "repository",  "title": "Repository",       "gx": 1,  "gy": -1, "color": "#8B5CF6", "parent": "core"},
    {"id": "themes",      "title": "Themes",           "gx": 1,  "gy": 0,  "color": "#38BDF8", "parent": "core"},
    {"id": "music",       "title": "Smart Music",      "gx": 2,  "gy": 0,  "color": "#38BDF8", "parent": "themes"},
    {"id": "settings",    "title": "Custom Settings",  "gx": 0,  "gy": 1,  "color": "#EF4444", "parent": "core"},
    {"id": "sysmon",      "title": "Resource Manager", "gx": 0,  "gy": 2,  "color": "#EF4444", "parent": "settings"},
    {"id": "aichat",      "title": "AI Quick Chat",    "gx": -1, "gy": 0,  "color": "#2563EB", "parent": "core"},
    {"id": "clipvault",   "title": "Clipboard Vault",  "gx": -2, "gy": 0,  "color": "#2563EB", "parent": "aichat"}
]

WORKSHOP_ITEMS = [
    {"id": "r1", "kind": "NODE", "title": "AI Study & Quiz Tutor", "author": "Creeperman3134", "color": "#8B5CF6", "summary": "Custom AI node with instant topic explainer & quiz prompt."},
    {"id": "r2", "kind": "EXECUTABLE", "title": "System Network Flush", "author": "Creeperman3134", "color": "#10B981", "summary": "Flushes Windows DNS resolver cache & tests ping latency.", "modeID": "shell", "content": "ipconfig /flushdns && ping -n 3 1.1.1.1"},
    {"id": "r3", "kind": "THEME", "title": "Cyberpunk Neon Palette", "author": "Creeperman3134", "color": "#EC4899", "summary": "High-contrast neon magenta & cyan orbital backdrop."}
]

def play_space_fx(kind="hover"):
    if sys.platform != "win32": return
    def _synth():
        try:
            import winsound
            sr = 22050
            dur = 0.05 if kind == "hover" else (0.11 if kind == "snap" else 0.18)
            f0, f1 = (920, 1180) if kind == "hover" else ((520, 880) if kind == "snap" else (440, 880))
            n = int(sr * dur)
            frames = bytearray()
            for i in range(n):
                t = i / sr
                env = min(1.0, t * 80) * max(0.0, 1.0 - t / dur)
                freq = f0 + (f1 - f0) * (t / dur)
                val = int(14000 * env * math.sin(2 * math.pi * freq * t))
                frames += struct.pack("<h", val)
            wav_path = os.path.join(DATA_DIR, f"fx_{kind}.wav")
            with wave.open(wav_path, "wb") as wf:
                wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(frames)
            winsound.PlaySound(wav_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
        except Exception:
            pass
    threading.Thread(target=_synth, daemon=True).start()

def windows_human_type(text):
    time.sleep(3.0)
    if sys.platform != "win32": return
    user32 = ctypes.windll.user32
    for ch in text:
        if ch == "\n":
            user32.keybd_event(0x0D, 0, 0, 0); user32.keybd_event(0x0D, 0, 2, 0)
        else:
            vk = user32.VkKeyScanW(ord(ch))
            if vk != -1:
                shift, code = (vk >> 8) & 1, vk & 0xFF
                if shift: user32.keybd_event(0x10, 0, 0, 0)
                user32.keybd_event(code, 0, 0, 0); user32.keybd_event(code, 0, 2, 0)
                if shift: user32.keybd_event(0x10, 0, 2, 0)
        time.sleep(0.018)

def query_ollama(prompt, model="qwen2.5-coder:3b"):
    try:
        host = "127.0.0.1:11434"
        req = urllib.request.Request(
            "http://" + host + "/api/generate",
            data=json.dumps({"model": model, "prompt": prompt, "stream": False}).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST"
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8")).get("response", "No response.")
    except Exception as e:
        return f"Ollama offline or not installed ({e}). Install Ollama to enable local AI."

class GitHubUpdater(QObject):
    update_found = Signal(str, str)
    install_status = Signal(str)

    def check_now(self):
        def _worker():
            try:
                api_url = "https://api." + f"https://github.com{REPO_SLUG}/releases/latest"
                req = urllib.request.Request(api_url, headers={"User-Agent": "AllThingsCustom-Win"})
                with urllib.request.urlopen(req, timeout=8) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                tag = data.get("tag_name", "").lstrip("v")
                if tag and tag != APP_VERSION:
                    for asset in data.get("assets", []):
                        name = asset.get("name", "")
                        if name.endswith(".exe") or name.endswith(".pyw"):
                            self.update_found.emit(tag, asset.get("browser_download_url", ""))
                            return
            except Exception:
                pass
        threading.Thread(target=_worker, daemon=True).start()

    def install_update(self, download_url):
        def _worker():
            try:
                self.install_status.emit("Downloading update...")
                target_exe = sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
                tmp_path = target_exe + ".new"
                urllib.request.urlretrieve(download_url, tmp_path)
                if getattr(sys, "frozen", False) and sys.platform == "win32":
                    bat = os.path.join(DATA_DIR, "apply_win_update.bat")
                    with open(bat, "w") as f:
                        f.write(f'@echo off\ntimeout /t 2 /nobreak >nul\nmove /y "{tmp_path}" "{target_exe}"\nstart "" "{target_exe}"\ndel "%~f0"\n')
                    subprocess.Popen(["cmd", "/c", bat], creationflags=0x08000000)
                else:
                    os.replace(tmp_path, target_exe)
                    subprocess.Popen([sys.executable, target_exe])
                os._exit(0)
            except Exception as e:
                self.install_status.emit(f"Update failed: {e}")
        threading.Thread(target=_worker, daemon=True).start()

class OrbitalCanvas(QWidget):
    node_clicked = Signal(dict)
    forge_clicked = Signal(int, int, dict)

    def __init__(self, parent_win):
        super().__init__(parent_win)
        self.win = parent_win
        self.setMouseTracking(True)
        self.zoom = 1.0
        self.step = 135.0
        self.phase = 0.0
        self.reveal_t = 0.0
        self.hovered_id = None
        self.drag_node = None
        self.drag_pos = None
        self.moved = False
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(30)

    def tick(self):
        self.phase += 0.14
        if self.reveal_t < 1.5:
            self.reveal_t = min(1.5, self.reveal_t + 0.03)
        self.update()

    def node_screen_pos(self, n):
        cx, cy = self.width() / 2.0, self.height() / 2.0
        if self.drag_node and self.drag_node["id"] == n["id"] and self.drag_pos:
            return self.drag_pos
        return QPointF(cx + n["gx"] * self.step * self.zoom, cy + n["gy"] * self.step * self.zoom)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w / 2.0, h / 2.0

        grad = QRadialGradient(cx, cy, max(w, h) * 0.75)
        grad.setColorAt(0.0, QColor(self.win.bg_inner))
        grad.setColorAt(1.0, QColor(self.win.bg_outer))
        p.fillRect(self.rect(), QBrush(grad))

        for r in (self.step * self.zoom, self.step * 2 * self.zoom):
            p.setPen(QPen(QColor(255, 255, 255, 22), 1.2, Qt.DashLine))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(cx, cy), r, r)

        occupied = {(n["gx"], n["gy"]): n for n in self.win.nodes}
        lattice_alpha = int(min(1.0, max(0.0, (self.reveal_t - 0.85) / 0.55)) * 255)
        if lattice_alpha > 4:
            for gx in range(-4, 5):
                for gy in range(-3, 4):
                    if (gx, gy) in occupied or math.hypot(gx, gy) > 3.6: continue
                    adj = next((occupied[(ax, ay)] for ax, ay in [(gx+1,gy),(gx-1,gy),(gx,gy+1),(gx,gy-1)] if (ax, ay) in occupied), None)
                    sx, sy = cx + gx * self.step * self.zoom, cy + gy * self.step * self.zoom
                    rad = (28 if adj else 20) * self.zoom
                    col = QColor(adj["color"]) if adj else QColor(255, 255, 255, 35)
                    col.setAlpha(int(lattice_alpha * (0.75 if adj else 0.16)))
                    p.setPen(QPen(col, 1.8 if adj else 1.0, Qt.SolidLine if adj else Qt.DashLine))
                    p.setBrush(QColor(0, 0, 0, int(lattice_alpha * 0.45)))
                    p.drawEllipse(QPointF(sx, sy), rad, rad)
                    if adj:
                        p.setFont(QFont("Consolas", int(13 * self.zoom), QFont.Bold))
                        p.drawText(QRectF(sx - rad, sy - rad, rad * 2, rad * 2), Qt.AlignCenter, "+")

        node_map = {n["id"]: n for n in self.win.nodes}
        for idx, n in enumerate(self.win.nodes):
            if not n.get("parent") or n["parent"] not in node_map: continue
            prog = min(1.0, max(0.0, (self.reveal_t - idx * 0.08) / 0.35))
            if prog <= 0.01: continue
            p1 = self.node_screen_pos(node_map[n["parent"]])
            p2_full = self.node_screen_pos(n)
            p2 = QPointF(p1.x() + (p2_full.x() - p1.x()) * prog, p1.y() + (p2_full.y() - p1.y()) * prog)
            col = QColor(n["color"])
            if n["id"] == "repository":
                p.setPen(QPen(QColor(139, 92, 246, 95), 8))
                p.drawLine(p1, p2)
                dx, dy = p2_full.x() - p1.x(), p2_full.y() - p1.y()
                ln = max(1.0, math.hypot(dx, dy))
                ux, uy = -dy / ln, dx / ln
                pa, pb = QPainterPath(), QPainterPath()
                for s in range(32):
                    f = (s / 31.0) * prog
                    wave = math.sin(f * math.pi * 6 - self.phase) * 8 * self.zoom
                    bx, by = p1.x() + dx * f, p1.y() + dy * f
                    pt_a, pt_b = QPointF(bx + ux * wave, by + uy * wave), QPointF(bx - ux * wave, by - uy * wave)
                    if s == 0: pa.moveTo(pt_a); pb.moveTo(pt_b)
                    else: pa.lineTo(pt_a); pb.lineTo(pt_b)
                p.setPen(QPen(QColor("#A78BFA"), 2.4)); p.drawPath(pa)
                p.setPen(QPen(QColor("#FFFFFF"), 1.8)); p.drawPath(pb)
            else:
                p.setPen(QPen(col, 2.6))
                p.drawLine(p1, p2)

        for idx, n in enumerate(self.win.nodes):
            vis = 1.0 if n["id"] == "core" else min(1.0, max(0.0, (self.reveal_t - idx * 0.08 - 0.15) / 0.25))
            if vis <= 0.02: continue
            pos = self.node_screen_pos(n)
            rad = (46 if n["id"] == "core" else 35) * self.zoom
            col = QColor(n["color"])
            hov = (self.hovered_id == n["id"])
            glow = QRadialGradient(pos, rad * 1.45)
            c_glow = QColor(col); c_glow.setAlpha(int((140 if hov else 85) * vis))
            glow.setColorAt(0.0, c_glow); glow.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setBrush(QBrush(glow)); p.setPen(Qt.NoPen)
            p.drawEllipse(pos, rad * 1.45, rad * 1.45)
            p.setBrush(QColor(15, 23, 42, int(245 * vis)))
            p.setPen(QPen(QColor("#FFFFFF") if hov else col, 3.0 if hov else 2.2))
            p.drawEllipse(pos, rad, rad)
            p.setPen(QColor(255, 255, 255, int(255 * vis)))
            p.setFont(QFont("Segoe UI", int((10 if n["id"] == "core" else 8) * self.zoom), QFont.Bold))
            short = n["title"].split()[0].upper()
            p.drawText(QRectF(pos.x() - rad, pos.y() - rad, rad * 2, rad * 2), Qt.AlignCenter, short)
            pill_w = max(86.0, len(n["title"]) * 7.2) * self.zoom
            pill_h = 20.0 * self.zoom
            pill_rect = QRectF(pos.x() - pill_w / 2.0, pos.y() + rad + 6.0 * self.zoom, pill_w, pill_h)
            p.setBrush(QColor(5, 8, 18, int(215 * vis)))
            p.setPen(QPen(col, 1.2))
            p.drawRoundedRect(pill_rect, pill_h / 2.0, pill_h / 2.0)
            p.setPen(QColor(255, 255, 255, int(255 * vis)))
            p.setFont(QFont("Segoe UI", int(8.5 * self.zoom), QFont.Bold))
            p.drawText(pill_rect, Qt.AlignCenter, n["title"])

    def mouseMoveEvent(self, event):
        pos = event.position()
        if self.drag_node and self.drag_node["id"] != "core":
            if math.hypot(pos.x() - self.drag_start.x(), pos.y() - self.drag_start.y()) > 5:
                self.moved = True
                self.drag_pos = pos
            return
        prev = self.hovered_id
        self.hovered_id = None
        for n in reversed(self.win.nodes):
            np = self.node_screen_pos(n)
            if math.hypot(pos.x() - np.x(), pos.y() - np.y()) <= 42 * self.zoom:
                self.hovered_id = n["id"]
                break
        if self.hovered_id and self.hovered_id != prev:
            play_space_fx("hover")

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton: return
        pos = event.position()
        self.drag_start = pos
        self.moved = False
        for n in reversed(self.win.nodes):
            np = self.node_screen_pos(n)
            if math.hypot(pos.x() - np.x(), pos.y() - np.y()) <= 42 * self.zoom:
                self.drag_node = n
                return
        cx, cy = self.width() / 2.0, self.height() / 2.0
        occupied = {(n["gx"], n["gy"]): n for n in self.win.nodes}
        for gx in range(-4, 5):
            for gy in range(-3, 4):
                if (gx, gy) in occupied or math.hypot(gx, gy) > 3.6: continue
                adj = next((occupied[(ax, ay)] for ax, ay in ((gx+1,gy),(gx-1,gy),(gx,gy+1),(gx,gy-1)) if (ax, ay) in occupied), None)
                if adj:
                    sx, sy = cx + gx * self.step * self.zoom, cy + gy * self.step * self.zoom
                    if math.hypot(pos.x() - sx, pos.y() - sy) <= 30 * self.zoom:
                        self.win.open_forge(gx, gy, adj)
                        return

    def mouseReleaseEvent(self, event):
        if not self.drag_node: return
        n = self.drag_node
        self.drag_node = None
        self.drag_pos = None
        if self.moved and n["id"] != "core":
            cx, cy = self.width() / 2.0, self.height() / 2.0
            pos = event.position()
            gx = max(-4, min(4, round((pos.x() - cx) / (self.step * self.zoom))))
            gy = max(-3, min(3, round((pos.y() - cy) / (self.step * self.zoom))))
            if (gx, gy) != (0, 0):
                n["gx"], n["gy"] = gx, gy
                self.win.save_json(NODES_FILE, self.win.nodes)
                play_space_fx("snap")
        else:
            play_space_fx("modal")
            self.win.open_node(n)

    def wheelEvent(self, event):
        delta = 0.08 if event.angleDelta().y() > 0 else -0.08
        self.zoom = max(0.6, min(1.6, self.zoom + delta))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"AllThingsCustom // Orbital HUD v{APP_VERSION}")
        self.resize(1200, 800)
        self.bg_inner, self.bg_outer = "#1A223B", "#060913"
        self.nodes = self.load_json(NODES_FILE, DEFAULT_NODES)
        self.progs = self.load_json(PROGS_FILE, DEFAULT_PROGS)
        self.tasks = self.load_json(TASKS_FILE, list(({"title": "Explore Directional Color Branches", "done": False},)))
        self.state = self.load_json(STATE_FILE, {"toured": False, "ver": ""})
        self.update_url = ""
        root = QWidget(); self.setCentralWidget(root)
        vbox = QVBoxLayout(root); vbox.setContentsMargins(0, 0, 0, 0); vbox.setSpacing(0)
        bar = QFrame(); bar.setStyleSheet("background-color: #080C18; border-bottom: 1px solid #1E293B;")
        hbox = QHBoxLayout(bar); hbox.setContentsMargins(14, 8, 14, 8)
        lbl = QLabel(f"ALLTHINGSCUSTOM // ORBITAL HUD  v{APP_VERSION}")
        lbl.setStyleSheet("color: #22D3EE; font-family: 'Consolas'; font-weight: bold;")
        hbox.addWidget(lbl)
        self.upd_btn = QPushButton("UPDATE AVAILABLE - Install Now")
        self.upd_btn.setStyleSheet("background-color: #10B981; color: #04120B; font-weight: bold; padding: 5px 12px; border-radius: 10px;")
        self.upd_btn.hide(); self.upd_btn.clicked.connect(self.trigger_update); hbox.addWidget(self.upd_btn); hbox.addStretch()
        for t, fn in (("Fit 100%", self.fit_map), ("Balance", self.balance_map), ("Tutorial", self.open_tutorial)):
            b = QPushButton(t); b.setStyleSheet("background-color: #1E293B; color: #E2E8F0; padding: 5px 12px; border-radius: 6px;")
            b.clicked.connect(fn); hbox.addWidget(b)
        vbox.addWidget(bar)
        self.canvas = OrbitalCanvas(self); self.canvas.node_clicked.connect(self.open_node); self.canvas.forge_clicked.connect(self.open_forge)
        vbox.addWidget(self.canvas, 1)
        self.updater = GitHubUpdater(); self.updater.update_found.connect(self.on_update_found); self.updater.check_now()
        if not self.state.get("toured") or self.state.get("ver") != APP_VERSION:
            QTimer.singleShot(900, self.open_tutorial)

    def load_json(self, path, fallback):
        if os.path.exists(path):
            try: return json.load(open(path, "r", encoding="utf-8"))
            except Exception: pass
        return json.loads(json.dumps(fallback))

    def save_json(self, path, data):
        json.dump(data, open(path, "w", encoding="utf-8"), indent=2)

    def on_update_found(self, tag, url):
        self.update_url = url; self.upd_btn.setText(f"UPDATE AVAILABLE: v{tag} - Install Now"); self.upd_btn.show()

    def trigger_update(self):
        if self.update_url: self.upd_btn.setEnabled(False); self.updater.install_update(self.update_url)

    def fit_map(self): self.canvas.zoom = 1.0

    def balance_map(self):
        self.nodes = json.loads(json.dumps(DEFAULT_NODES)); self.save_json(NODES_FILE, self.nodes); self.canvas.reveal_t = 0.0; play_space_fx("snap")

    def open_tutorial(self):
        self.state["toured"] = True; self.state["ver"] = APP_VERSION; self.save_json(STATE_FILE, self.state)
        dlg = HUDDialog(self, "Interactive Orbital Walkthrough", "4-STEP TOUR", "#06B6D4"); dlg.resize(540, 260)
        steps = (
            ("STEP 1 OF 4 // COMMAND CORE", "Command Core sits at the center. Click it anytime to chat with local Ollama AI or check updates."),
            ("STEP 2 OF 4 // DIRECTIONAL BRANCHES", "Green (Up) = Executables & Tasks. Light Blue (Right) = Themes & Music. Red (Down) = Settings & Resources. Dark Blue (Left) = AI Chat & Clipboard."),
            ("STEP 3 OF 4 // SKILL-TREE LATTICE", "Click any glowing (+) slot next to an active node to forge custom AI or PowerShell nodes."),
            ("STEP 4 OF 4 // ORBITAL REPOSITORY", "Click Repository on the upper-right violet double-helix branch to download community creations.")
        )
        step_num = list((0,)); tl = QLabel(steps[0][0]); bl = QLabel(steps[0][1]); bl.setWordWrap(True)
        dlg.layout.addWidget(tl); dlg.layout.addWidget(bl); dlg.layout.addStretch()
        nxt = QPushButton("Next Step")
        def adv():
            if step_num[0] < 3: step_num[0] += 1; tl.setText(steps[step_num[0]][0]); bl.setText(steps[step_num[0]][1]); nxt.setText("Finish Tour" if step_num[0] == 3 else "Next Step")
            else: dlg.accept()
        nxt.clicked.connect(adv); dlg.layout.addWidget(nxt, alignment=Qt.AlignRight); dlg.exec()

    def open_forge(self, gx, gy, parent):
        dlg = HUDDialog(self, "Node Forge", "IGNITE NEW SKILL-TREE NODE", parent["color"]); dlg.resize(440, 260)
        ni = QLineEdit("Custom Action"); ci = QLineEdit("echo Node activated!")
        dlg.layout.addWidget(QLabel("Node Title:")); dlg.layout.addWidget(ni); dlg.layout.addWidget(QLabel("Command Payload:")); dlg.layout.addWidget(ci)
        btn = QPushButton("Ignite Node")
        def create():
            self.nodes.append({"id": f"custom_{int(time.time())}", "title": ni.text().strip() or "Custom", "gx": gx, "gy": gy, "color": parent["color"], "parent": parent["id"], "cmd": ci.text()})
            self.save_json(NODES_FILE, self.nodes); play_space_fx("snap"); dlg.accept()
        btn.clicked.connect(create); dlg.layout.addWidget(btn, alignment=Qt.AlignRight); dlg.exec()

    def open_node(self, n):
        try:
            self._open_node_inner(n)
        except Exception as e:
            QMessageBox.warning(self, "Orbital HUD", f"Error opening {n.get('title', 'Node')}: {e}")

    def _open_node_inner(self, n):
        nid = n.get("id", "")
        dlg = HUDDialog(self, n.get("title", "Node"), "ORBITAL MODULE", n.get("color", "#22D3EE"))
        if nid == "executables":
            lw = QListWidget()
            for p in self.progs: lw.addItem(f"[{p.get('modeID', 'shell').upper()}] {p.get('name', 'Program')}")
            out = QTextEdit(); out.setReadOnly(True); out.setMaximumHeight(140)
            dlg.layout.addWidget(lw); dlg.layout.addWidget(out)
            btn = QPushButton("Run Selected Executable")
            def run_p():
                row = lw.currentRow()
                if row < 0: return
                p = self.progs[row]; out.setText(f"Running {p['name']}...")
                def w():
                    if p.get("modeID") == "typer": windows_human_type(p.get("content", "")); res = "Typed text after 3s delay!"
                    elif p.get("modeID") == "ai": res = query_ollama(p.get("content", ""))
                    else:
                        r = subprocess.run(p.get("content", ""), shell=True, capture_output=True, text=True)
                        res = (r.stdout + r.stderr).strip() or "Completed."
                    out.append(res)
                threading.Thread(target=w, daemon=True).start()
            btn.clicked.connect(run_p); dlg.layout.addWidget(btn, alignment=Qt.AlignRight)
        elif nid == "repository":
            for it in WORKSHOP_ITEMS:
                row = QHBoxLayout()
                lbl = QLabel(f"[{it['kind']}] {it['title']} - {it['summary']}"); lbl.setWordWrap(True)
                b = QPushButton("Download")
                def dl(item=it):
                    if item["kind"] == "EXECUTABLE":
                        self.progs.append({"id": f"r_{int(time.time())}", "name": item["title"], "modeID": item.get("modeID", "shell"), "content": item.get("content", "")})
                        self.save_json(PROGS_FILE, self.progs)
                    elif item["kind"] == "THEME":
                        self.bg_inner, self.bg_outer = "#26103D", "#0B0414"
                    QMessageBox.information(dlg, "Repository", f"Installed '{item['title']}'!")
                b.clicked.connect(dl); row.addWidget(lbl, 1); row.addWidget(b); dlg.layout.addLayout(row)
        elif nid == 'themes':
            for nm, i, o in [('Deep Nebula','#1A223B','#060913'),('Cyberpunk Violet','#26103D','#0B0414'),('Emerald Matrix','#0C2E1E','#030F08')]:
                b = QPushButton(f'Apply {nm}'); b.clicked.connect(lambda _, x=i, y=o: setattr(self,'bg_inner',x) or setattr(self,'bg_outer',y)); dlg.layout.addWidget(b)
        elif nid in ('aichat', 'core'):
            c = QTextEdit(); c.setReadOnly(True); c.setText('Local Ollama Neural Link Ready.\n')
            inp = QLineEdit(); inp.setPlaceholderText('Ask Ollama...'); s = QPushButton('Send')
            def ask():
                q = inp.text().strip()
                if q: inp.clear(); c.append(f'\n> {q}\nThinking...'); threading.Thread(target=lambda: c.append(query_ollama(q)+'\n'), daemon=True).start()
            s.clicked.connect(ask); dlg.layout.addWidget(c); dlg.layout.addWidget(inp); dlg.layout.addWidget(s)
        elif nid == 'scratchpad':
            lw = QListWidget(); [lw.addItem(f"[{'x' if t['done'] else ' '}] {t['title']}") for t in self.tasks]
            inp = QLineEdit(); inp.setPlaceholderText('Add task...'); a = QPushButton('Add')
            def add_t():
                if inp.text().strip(): self.tasks.append({'title':inp.text().strip(),'done':False}); self.save_json(TASKS_FILE,self.tasks); lw.addItem(f'[ ] {inp.text().strip()}'); inp.clear()
            a.clicked.connect(add_t); dlg.layout.addWidget(lw); dlg.layout.addWidget(inp); dlg.layout.addWidget(a)
        elif nid == 'clipvault':
            b = QTextEdit(); b.setReadOnly(True); b.setText(QApplication.clipboard().text() or '(Empty)'); dlg.layout.addWidget(b)
        elif nid in ('sysmon', 'settings'):
            b = QTextEdit(); b.setReadOnly(True); b.setText(f'AllThingsCustom Windows Edition v{APP_VERSION}\nGitHub Auto-Update Active'); dlg.layout.addWidget(b)
        elif n.get('cmd'):
            b = QTextEdit(); b.setReadOnly(True); r = subprocess.run(n['cmd'], shell=True, capture_output=True, text=True); b.setText((r.stdout+r.stderr).strip() or 'Done.'); dlg.layout.addWidget(b)
        dlg.exec()
if __name__ == '__main__':
    app = QApplication(sys.argv); w = MainWindow(); w.show(); sys.exit(app.exec())
