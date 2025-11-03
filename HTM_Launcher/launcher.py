import sys, os

# =========================
# 🔧 디버그 토글
# =========================
DEBUG = True

# =========================
# ✅ PyQt5 / libs 경로 (가장 먼저)
# =========================
BASE_DIR = os.path.dirname(__file__)
LIB_PATH = os.path.join(BASE_DIR, "libs")
if os.path.exists(LIB_PATH):
    sys.path.insert(0, LIB_PATH)

QT_DLL_PATH = os.path.join(LIB_PATH, "PyQt5", "Qt5", "bin")
if os.path.exists(QT_DLL_PATH):
    os.environ["PATH"] = QT_DLL_PATH + os.pathsep + os.environ["PATH"]

from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QListWidget, QTextEdit, QMessageBox,
    QFrame, QListWidgetItem
)
from PyQt5.QtGui import QFont, QPixmap
from PyQt5.QtCore import Qt, QThread, pyqtSignal
import subprocess, webbrowser, time


# =========================
# 📁 경로 상수
# =========================
DOCS = os.path.join(os.path.expanduser("~"), "Documents")
HTM_DIR = os.path.join(DOCS, "HTM")
LAUNCHER_DIR = os.path.join(HTM_DIR, "HTM_Launcher")
GLOBAL_LIBS = os.path.join(LAUNCHER_DIR, "libs")
TASKS_DIR = os.path.join(HTM_DIR, "tasks")
LOGS_DIR = os.path.join(HTM_DIR, "logs")
RESULTS_DIR = os.path.join(HTM_DIR, "results")

for d in [LAUNCHER_DIR, GLOBAL_LIBS, TASKS_DIR, LOGS_DIR, RESULTS_DIR]:
    os.makedirs(d, exist_ok=True)


# =========================
# ⚙️ 실행 스레드 (중지 지원)
# =========================
class RunThread(QThread):
    output = pyqtSignal(str)
    finished = pyqtSignal(int)

    def __init__(self, script_path, task_path):
        super().__init__()
        self.script_path = script_path
        self.task_path = task_path
        self.proc = None

    def run(self):
        try:
            env = os.environ.copy()
            task_libs = os.path.join(self.task_path, "libs")
            if os.path.exists(task_libs):
                env["PYTHONPATH"] = task_libs + os.pathsep + env.get("PYTHONPATH", "")
            if os.path.exists(LIB_PATH):
                env["PYTHONPATH"] = LIB_PATH + os.pathsep + env.get("PYTHONPATH", "")

            self.proc = subprocess.Popen(
                [sys.executable, self.script_path],
                cwd=self.task_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                env=env
            )
            for line in self.proc.stdout:
                self.output.emit(line.rstrip())
            self.proc.wait()
            self.finished.emit(self.proc.returncode)
        except Exception as e:
            self.output.emit(f"❌ 실행 오류: {e}")
            self.finished.emit(-1)

    def terminate_process(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            self.finished.emit(-9)


# ====================================================
# 🧩 TaskCard (Hover + 선택 강조)
# ====================================================
class TaskCard(QFrame):
    def __init__(self, name, folder):
        super().__init__()
        self.name = name
        self.folder = folder
        self.selected = False
        self.setMouseTracking(True)
        self.setFrameShape(QFrame.NoFrame)
        self.setObjectName("TaskCard")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 10, 16, 10)
        layout.setSpacing(4)

        # ---- 텍스트 ----
        self.title_lbl = QLabel(name)
        self.title_lbl.setStyleSheet("""
            font-size: 15px;
            font-weight: bold;
            color: #E2E8F0;
            background: transparent;
            border: none;
            outline: none;
        """)
        self.title_lbl.setAttribute(Qt.WA_TranslucentBackground)

        self.sub_lbl = QLabel(f"폴더명: {folder}")
        self.sub_lbl.setStyleSheet("""
            font-size: 11px;
            color: #94A3B8;
            margin-top: 2px;
            background: transparent;
            border: none;
            outline: none;
        """)
        self.sub_lbl.setAttribute(Qt.WA_TranslucentBackground)

        layout.addWidget(self.title_lbl)
        layout.addWidget(self.sub_lbl)
        self.update_style()

    # --------------------------
    # Hover / 선택 스타일 유지
    # --------------------------
    def enterEvent(self, event):
        if not self.selected:
            self.setStyleSheet(self.hover_style())
        super().enterEvent(event)

    def leaveEvent(self, event):
        if not self.selected:
            self.update_style()
        super().leaveEvent(event)

    def update_style(self):
        bg = "#2563EB" if self.selected else "#1E293B"
        self.setStyleSheet(self.base_style(bg))

    def set_selected(self, state: bool):
        self.selected = state
        self.update_style()

    def base_style(self, bg):
        return f"""
        QFrame#TaskCard {{
            background-color: {bg};
            border-radius: 10px;
            border: 1px solid #334155;
        }}
        """

    def hover_style(self):
        return """
        QFrame#TaskCard {
            background-color: #334155;
            border-radius: 10px;
            border: 1px solid #475569;
        }
        """


# ====================================================
# 🖥️ Launcher UI
# ====================================================
class LauncherUI(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HTM RPA 런쳐")
        self.resize(1150, 760)
        self.task_map = {}
        self.worker = None

        self.setStyleSheet(self.load_styles())
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ===== 타이틀 바 =====
        title_bar = QFrame()
        title_bar.setStyleSheet("background-color: #0D1527;")
        title_layout = QHBoxLayout(title_bar)
        title_layout.setContentsMargins(25, 18, 25, 18)

        logo_path = os.path.join(BASE_DIR, "logo.png")
        if os.path.exists(logo_path):
            logo_lbl = QLabel()
            pix = QPixmap(logo_path)
            pix = pix.scaled(60, 60, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            logo_lbl.setPixmap(pix)
            title_layout.addWidget(logo_lbl)

        title_lbl = QLabel("HTM RPA 런쳐")
        title_lbl.setFont(QFont("Segoe UI", 18, QFont.Bold))
        title_lbl.setStyleSheet("""
            color: #38BDF8;
            margin-left: 14px;
            background: transparent;
            border: none;
            outline: none;
        """)

        site_btn = QPushButton("관리 콘솔 열기")
        site_btn.clicked.connect(lambda: webbrowser.open("https://hourstominutes.co.kr"))
        site_btn.setStyleSheet("background-color:#334155;color:white;border:none;border-radius:8px;padding:6px 14px;")

        title_layout.addWidget(title_lbl)
        title_layout.addStretch(1)
        title_layout.addWidget(site_btn)
        root.addWidget(title_bar)

        # ===== 과제명 바 =====
        info_bar = QFrame()
        info_bar.setStyleSheet("background-color: #1E293B;")
        info_layout = QHBoxLayout(info_bar)
        info_layout.setContentsMargins(25, 14, 25, 14)

        self.task_name_lbl = QLabel("과제명: -")
        self.task_name_lbl.setFont(QFont("Segoe UI", 10, QFont.Bold))
        self.task_name_lbl.setStyleSheet("background: transparent; border: none; outline: none;")

        self.refresh_btn = QPushButton("🔄 새로고침")
        self.refresh_btn.clicked.connect(self.refresh_tasks)
        self.open_logs_btn = QPushButton("📄 로그폴더 열기")
        self.open_logs_btn.clicked.connect(lambda: os.startfile(LOGS_DIR))
        self.open_results_btn = QPushButton("📁 결과폴더 열기")
        self.open_results_btn.clicked.connect(lambda: os.startfile(RESULTS_DIR))

        info_layout.addWidget(self.task_name_lbl)
        info_layout.addStretch(1)
        info_layout.addWidget(self.refresh_btn)
        info_layout.addWidget(self.open_logs_btn)
        info_layout.addWidget(self.open_results_btn)
        root.addWidget(info_bar)

        # ===== 본문 =====
        main = QFrame()
        main_layout = QVBoxLayout(main)
        main_layout.setContentsMargins(25, 25, 25, 25)
        main_layout.setSpacing(20)
        center = QHBoxLayout()
        center.setSpacing(20)

        # ----------------------------- #
        # 📁 과제 선택 영역
        # ----------------------------- #
        left_box = QFrame()
        left_box.setStyleSheet("""
            QFrame {
                background-color: #0F172A;
                border: 1px solid #334155;
                border-radius: 12px;
            }
        """)
        left_layout = QVBoxLayout(left_box)
        left_layout.setContentsMargins(16, 14, 16, 14)
        left_layout.setSpacing(10)

        task_title_layout = QHBoxLayout()
        task_title_layout.setSpacing(8)

        task_label = QLabel("📁 과제 선택")
        task_label.setStyleSheet("""
            color: #E2E8F0;
            font-weight: bold;
            font-size: 13px;
            background: transparent;
            border: none;
            outline: none;
        """)

        # ✅ 가로줄 추가
        task_line = QFrame()
        task_line.setFrameShape(QFrame.HLine)
        task_line.setFrameShadow(QFrame.Sunken)
        task_line.setObjectName("HeaderLine")

        task_title_layout.addWidget(task_label)
        task_title_layout.addWidget(task_line, 1)
        left_layout.addLayout(task_title_layout)

        self.task_list = QListWidget()
        self.task_list.setFixedWidth(400)
        self.task_list.setSpacing(12)
        self.task_list.itemClicked.connect(self._on_task_click)
        self.task_list.setStyleSheet("QListWidget { background: transparent; border: none; padding: 6px; }")
        left_layout.addWidget(self.task_list)
        center.addWidget(left_box, 2)

        # ----------------------------- #
        # 📜 실행 로그 영역
        # ----------------------------- #
        right_box = QFrame()
        right_box.setStyleSheet("""
            QFrame {
                background-color: #0F172A;
                border: 1px solid #334155;
                border-radius: 12px;
            }
        """)
        right_layout = QVBoxLayout(right_box)
        right_layout.setContentsMargins(16, 14, 16, 14)
        right_layout.setSpacing(10)

        log_title_layout = QHBoxLayout()
        log_title_layout.setSpacing(8)

        log_label = QLabel("📜 실행 로그")
        log_label.setStyleSheet("""
            color: #E2E8F0;
            font-weight: bold;
            font-size: 13px;
            background: transparent;
            border: none;
            outline: none;
        """)

        log_line = QFrame()
        log_line.setFrameShape(QFrame.HLine)
        log_line.setFrameShadow(QFrame.Sunken)
        log_line.setObjectName("HeaderLine")

        log_title_layout.addWidget(log_label)
        log_title_layout.addWidget(log_line, 1)
        right_layout.addLayout(log_title_layout)

        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setStyleSheet("""
            QTextEdit {
                background-color: #1E293B;
                border-radius: 10px;
                color: #E2E8F0;
                font-family: 'Consolas';
                font-size: 12px;
                padding: 10px;
                border: none;
                outline: none;
            }
        """)
        right_layout.addWidget(self.log_area)
        center.addWidget(right_box, 4)
        main_layout.addLayout(center)

        # ===== 실행 / 중지 버튼 =====
        btn_row = QHBoxLayout()
        self.run_btn = QPushButton("🚀 실행하기")
        self.stop_btn = QPushButton("🛑 중지하기")
        self.run_btn.clicked.connect(self.run_selected_task)
        self.stop_btn.clicked.connect(self.stop_task)
        self.stop_btn.setEnabled(False)
        btn_row.addWidget(self.run_btn)
        btn_row.addWidget(self.stop_btn)
        main_layout.addLayout(btn_row)
        root.addWidget(main)

        # 초기화
        self.refresh_tasks()

    # ====================================================
    # 📋 과제 스캔 / 선택
    # ====================================================
    def refresh_tasks(self):
        self.task_list.clear()
        self.task_map.clear()
        folders = [f for f in os.listdir(TASKS_DIR)
                   if os.path.isdir(os.path.join(TASKS_DIR, f))]
        for folder in sorted(folders, key=str.lower):
            path = os.path.join(TASKS_DIR, folder)
            name = self._read_display_name(path, folder)
            self.task_map[name] = folder
            card = TaskCard(name, folder)
            item = QListWidgetItem(self.task_list)
            item.setSizeHint(card.sizeHint())
            self.task_list.addItem(item)
            self.task_list.setItemWidget(item, card)
        if self.task_list.count() > 0:
            self.task_list.setCurrentRow(0)
            self._select_task_card(0)

    def _read_display_name(self, path, folder):
        name_txt = os.path.join(path, "name.txt")
        if not os.path.exists(name_txt):
            return folder
        for enc in ["utf-8-sig", "utf-8", "cp949"]:
            try:
                with open(name_txt, "r", encoding=enc) as f:
                    line = f.readline().strip()
                    if line:
                        return line
            except:
                continue
        return folder

    def _on_task_click(self, item):
        idx = self.task_list.row(item)
        self._select_task_card(idx)

    def _select_task_card(self, idx):
        for i in range(self.task_list.count()):
            card = self.task_list.itemWidget(self.task_list.item(i))
            card.set_selected(i == idx)
        name = list(self.task_map.keys())[idx]
        self.task_name_lbl.setText(f"과제명: {name}")

    # ====================================================
    # ▶ 실행 / 중지
    # ====================================================
    def run_selected_task(self):
        idx = self.task_list.currentRow()
        if idx < 0:
            QMessageBox.warning(self, "알림", "먼저 과제를 선택하세요.")
            return
        name = list(self.task_map.keys())[idx]
        folder = self.task_map[name]
        path = os.path.join(TASKS_DIR, folder)
        target = os.path.join(path, "launcher.py") if os.path.exists(os.path.join(path, "launcher.py")) else os.path.join(path, "main.py")
        if not os.path.exists(target):
            QMessageBox.critical(self, "오류", f"{target} 파일을 찾을 수 없습니다.")
            return
        self.run_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.log_area.append(f"▶ {name} 실행 시작...\n")
        self.worker = RunThread(target, path)
        self.worker.output.connect(lambda line: self.log_area.append(line))
        self.worker.finished.connect(self.on_finished)
        self.worker.start()

    def stop_task(self):
        if self.worker:
            self.worker.terminate_process()
            self.stop_btn.setEnabled(False)
            self.log_area.append("🛑 중지 요청됨")

    def on_finished(self, code):
        self.run_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        if code == 0:
            self.log_area.append("\n✅ 실행 완료")
        elif code == -9:
            self.log_area.append("\n🛑 실행 중지됨")
        else:
            self.log_area.append("\n⚠️ 실행 중 오류 발생")

    def load_styles(self):
        return """
        QWidget { background-color: #0F172A; color: #E2E8F0; font-family: 'Segoe UI'; border: none; outline: none; }
        QPushButton {
            background-color: #38BDF8; color: white; border-radius: 8px;
            padding: 8px 14px; font-weight: 600; border: none; outline: none;
        }
        QPushButton:hover { background-color: #0EA5E9; }
        QLabel { font-weight: bold; color: #A5B4FC; border: none; outline: none; background: transparent; }
        """

# ====================================================
# 🚀 실행 진입점
# ====================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)

    # ✅ 런처 아이콘 변경 (작업표시줄 / Alt+Tab)
    icon_path = os.path.join(BASE_DIR, "logo.png")
    if os.path.exists(icon_path):
        from PyQt5.QtGui import QIcon
        app.setWindowIcon(QIcon(icon_path))

    win = LauncherUI()
    win.show()
    sys.exit(app.exec_())