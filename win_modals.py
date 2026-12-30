import os, json, time, subprocess, threading, urllib.request
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit, QTextEdit,
    QListWidget, QDialog, QMessageBox, QComboBox, QTabWidget, QWidget
)

CATALOG_RAW_URL = "https://githubusercontent.com"

def fetch_ollama_models():
    try:
        req = urllib.request.urlopen("http://127.0.0", timeout=3)
        data = json.loads(req.read().decode("utf-8"))
        models = [m["name"] for m in data.get("models", [])]
        return models if models else ["qwen2.5-coder:3b"]
    except Exception:
        return ["qwen2.5-coder:3b"]

def build_executables_ui(win, dlg, progs_file, run_typer, run_ollama):
    models = fetch_ollama_models()
    top_row = QHBoxLayout()
    model_box = QComboBox(); model_box.addItems(models)
    top_row.addWidget(QLabel("Ollama Model:")); top_row.addWidget(model_box); top_row.addStretch()
    dlg.layout.addLayout(top_row)

    split = QHBoxLayout()
    left = QVBoxLayout()
    lw = QListWidget()
    for p in win.progs: lw.addItem(f"[{p.get('modeID','shell').upper()}] {p.get('name','')}")
    left.addWidget(lw)

    add_row = QHBoxLayout()
    new_name = QLineEdit(); new_name.setPlaceholderText("New program title...")
    new_mode = QComboBox(); new_mode.addItems(["shell", "ai", "typer"])
    add_btn = QPushButton("+ Add")
    def add_prog():
        nm = new_name.text().strip()
        if not nm: return
        win.progs.append({"id": f"p_{int(time.time())}", "name": nm, "modeID": new_mode.currentText(), "content": "echo New script ready!"})
        win.save_json(progs_file, win.progs)
        lw.addItem(f"[{new_mode.currentText().upper()}] {nm}")
        new_name.clear()
    add_btn.clicked.connect(add_prog)
    del_btn = QPushButton("Delete")
    def del_prog():
        r = lw.currentRow()
        if r >= 0:
            win.progs.pop(r); win.save_json(progs_file, win.progs); lw.takeItem(r)
    del_btn.clicked.connect(del_prog)
    add_row.addWidget(new_name, 1); add_row.addWidget(new_mode); add_row.addWidget(add_btn); add_row.addWidget(del_btn)
    left.addLayout(add_row)
    split.addLayout(left, 1)

    right = QVBoxLayout()
    editor = QTextEdit(); editor.setPlaceholderText("Select a program to view or edit its script/prompt...")
    out = QTextEdit(); out.setReadOnly(True); out.setMaximumHeight(130)
    right.addWidget(QLabel("Script / Prompt Editor:")); right.addWidget(editor, 1)
    right.addWidget(QLabel("Live Output Console:")); right.addWidget(out)

    def on_sel(row):
        if 0 <= row < len(win.progs):
            editor.setText(win.progs[row].get("content", ""))
    lw.currentRowChanged.connect(on_sel)

    btns = QHBoxLayout()
    save_btn = QPushButton("Save Script")
    def save_cur():
        r = lw.currentRow()
        if 0 <= r < len(win.progs):
            win.progs[r]["content"] = editor.toPlainText()
            win.save_json(progs_file, win.progs)
            out.setText("Saved changes.")
    save_btn.clicked.connect(save_cur)

    run_btn = QPushButton("Execute Now")
    def run_cur():
        r = lw.currentRow()
        if r < 0: return
        p = win.progs[r]; code = editor.toPlainText(); mode = p.get("modeID", "shell")
        out.setText(f"Running {p.get('name')} ({mode})...")
        def worker():
            if mode == "typer":
                run_typer(code); res = "Human-typed text after 3s delay!"
            elif mode == "ai":
                res = run_ollama(code, model_box.currentText())
            else:
                proc = subprocess.run(code, shell=True, capture_output=True, text=True)
                res = (proc.stdout + proc.stderr).strip() or "Completed."
            out.append(res)
        threading.Thread(target=worker, daemon=True).start()
    run_btn.clicked.connect(run_cur)
    btns.addStretch(); btns.addWidget(save_btn); btns.addWidget(run_btn)
    right.addLayout(btns)
    split.addLayout(right, 1)
    dlg.layout.addLayout(split)

def build_repository_ui(win, dlg, progs_file, nodes_file, fallback_items):
    tabs = QTabWidget()
    browse_tab = QWidget(); bl = QVBoxLayout(browse_tab)
    status = QLabel("Syncing live catalog from GitHub...")
    bl.addWidget(status)
    lw = QListWidget()
    preview = QTextEdit(); preview.setReadOnly(True); preview.setMaximumHeight(110)
    bl.addWidget(lw, 1); bl.addWidget(preview)

    catalog = list(fallback_items)
    def refresh_list():
        lw.clear()
        for it in catalog:
            lw.addItem(f"[{it.get('kind','ITEM').upper()}] {it.get('title','Untitled')} — by {it.get('author','Community')}")

    def sync_github():
        try:
            req = urllib.request.Request(CATALOG_RAW_URL, headers={"User-Agent": "AllThingsCustom-Win"})
            with urllib.request.urlopen(req, timeout=6) as resp:
                remote = json.loads(resp.read().decode("utf-8"))
            if isinstance(remote, list) and remote:
                catalog.clear(); catalog.extend(remote)
                status.setText(f"Synced {len(catalog)} community items from GitHub!")
            else:
                status.setText("Loaded built-in workshop catalog.")
        except Exception:
            status.setText("Offline mode: showing built-in workshop catalog.")
        refresh_list()

    lw.currentRowChanged.connect(lambda r: preview.setText(json.dumps(catalog[r], indent=2)) if 0 <= r < len(catalog) else None)
    dl_btn = QPushButton("Download & Install Selected")
    def install_sel():
        r = lw.currentRow()
        if r < 0: return
        it = catalog[r]; kind = it.get("kind", "").lower()
        if kind in ("executable", "script"):
            win.progs.append({"id": f"rep_{int(time.time())}", "name": it.get("title","Script"), "modeID": it.get("modeID","shell"), "content": it.get("scriptContent", it.get("content",""))})
            win.save_json(progs_file, win.progs)
        elif kind == "theme":
            win.bg_inner, win.bg_outer = "#26103D", "#0B0414"
        else:
            win.nodes.append({"id": f"repn_{int(time.time())}", "title": it.get("title","Node"), "gx": 2, "gy": -1, "color": "#8B5CF6", "parent": "repository", "cmd": "echo Installed Repository Node!"})
            win.save_json(nodes_file, win.nodes)
        QMessageBox.information(dlg, "Repository", f"Installed '{it.get('title')}' onto your Orbital Map!")
    dl_btn.clicked.connect(install_sel)
    bl.addWidget(dl_btn, alignment=Qt.AlignRight)

    pub_tab = QWidget(); pl = QVBoxLayout(pub_tab)
    pl.addWidget(QLabel("Export any custom node or executable to share with friends:"))
    exp_btn = QPushButton("Export All Custom Nodes & Scripts to Desktop JSON")
    def do_export():
        out_path = os.path.join(os.path.expanduser("~"), "Desktop", "AllThingsCustom_ShareBundle.json")
        json.dump({"nodes": win.nodes, "programs": win.progs}, open(out_path, "w", encoding="utf-8"), indent=2)
        QMessageBox.information(dlg, "Exported", f"Saved share bundle to:\n{out_path}")
    exp_btn.clicked.connect(do_export)
    pl.addWidget(exp_btn); pl.addStretch()

    tabs.addTab(browse_tab, "Browse & Download"); tabs.addTab(pub_tab, "Share & Export")
    dlg.layout.addWidget(tabs)
    sync_github()

def build_themes_ui(win, dlg, run_ollama):
    for nm, i, o in [("Deep Nebula", "#1A223B", "#060913"), ("Cyberpunk Violet", "#26103D", "#0B0414"), ("Emerald Matrix", "#0C2E1E", "#030F08"), ("Arctic Frost", "#102842", "#06101C"), ("Solar Flare", "#36150A", "#120502")]:
        b = QPushButton(f"Apply {nm} Atmosphere")
        b.clicked.connect(lambda _, x=i, y=o: setattr(win, "bg_inner", x) or setattr(win, "bg_outer", y))
        dlg.layout.addWidget(b)
    dlg.layout.addWidget(QLabel("AI Mood Theme Generator (via Ollama):"))
    row = QHBoxLayout()
    mood_in = QLineEdit(); mood_in.setPlaceholderText("Describe a mood (e.g. Midnight Rain, Neon Tokyo)...")
    gen_btn = QPushButton("Generate AI Palette")
    def gen_theme():
        m = mood_in.text().strip() or "Neon Space"
        ans = run_ollama(f"Reply ONLY with two dark hex colors separated by a comma for the mood '{m}', like #1A223B,#060913", "qwen2.5-coder:3b")
        parts = [c.strip() for c in ans.split(",") if c.strip().startswith("#") and len(c.strip()) == 7]
        if len(parts) >= 2:
            win.bg_inner, win.bg_outer = parts[0], parts[1]
        else:
            win.bg_inner, win.bg_outer = "#1E1B4B", "#09071A"
    gen_btn.clicked.connect(gen_theme)
    row.addWidget(mood_in, 1); row.addWidget(gen_btn)
    dlg.layout.addLayout(row)

def build_music_ui(dlg, run_ollama):
    dlg.layout.addWidget(QLabel("Smart Background Music & Adaptive Focus Radio:"))
    row = QHBoxLayout()
    q_in = QLineEdit(); q_in.setPlaceholderText("Search song, artist, or study beat on YouTube Music...")
    go_btn = QPushButton("Play in Browser")
    def open_yt():
        q = urllib.parse.quote(q_in.text().strip() or "lofi synthwave focus beats")
        subprocess.Popen(f'start "" "https://youtube.com{q}"', shell=True)
    go_btn.clicked.connect(open_yt)
    row.addWidget(q_in, 1); row.addWidget(go_btn)
    dlg.layout.addLayout(row)
    for preset in ["Synthwave Space Coding Mix", "Deep Focus Ambient Binaural", "Chillhop Study Beats"]:
        b = QPushButton(f"Launch: {preset}")
        b.clicked.connect(lambda _, p=preset: subprocess.Popen(f'start "" "https://youtube.com{urllib.parse.quote(p)}"', shell=True))
        dlg.layout.addWidget(b)
