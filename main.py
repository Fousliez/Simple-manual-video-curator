import html
import re
import sys
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QPoint, QRectF, QMimeData, QSize, QEvent, QEventLoop, QLibraryInfo, QProcess, QSettings, Qt, QTimer, QTranslator, QUrl
from PySide6.QtGui import QCursor, QPainterPath, QDrag, QDesktopServices, QIcon, QColor, QKeySequence, QPainter, QPixmap, QShortcut
from PySide6.QtMultimedia import QAudioOutput, QMediaMetaData, QMediaPlayer, QVideoFrame
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QGridLayout,
    QGraphicsOpacityEffect,
    QScrollArea,
    QHeaderView,
    QLabel,
    QInputDialog,
    QMainWindow,
    QListWidget,
    QListWidgetItem,
    QListView,
    QMessageBox,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QSlider,
    QStyle,
    QStyleOptionSlider,
    QSplitter,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

import curator
import photos
import state

BACKGROUND = Path(__file__).resolve().parent / "assets" / "background.jpg"

BUCKET_COLORS = (
    "#66bb6a", "#ef6e6e", "#f0c45c", "#60a5fa", "#a78bfa",
    "#f472b6", "#34d399", "#fb923c", "#94a3b8",
)

HINT = "A/D předchozí/další · ←/→ nebo Q/E posun · Mezerník přehrát · 1–9/W/S kategorie · Ctrl+Z zpět · F dokončit · Ctrl+↑/↓ hlasitost · ? klávesy"
PHOTO_HINT = "A/D předchozí/další · 1–9/W/S kategorie · N poznámka · Ctrl+Z zpět · F dokončit · ? klávesy"

STYLE = """
QWidget { font-family:"Segoe UI"; }
QMainWindow { background:#0b0f16; }
QLabel { color:#e7ecf5; }
QLabel#brandMark {
    background:qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #6366f1, stop:1 #8b5cf6);
    color:#ffffff; font-size:13px; font-weight:800; border-radius:9px;
}
QLabel#brandTitle { font-size:15px; font-weight:700; color:#f5f7fc; }
QLabel#brandSub { font-size:11px; color:#7e8ba3; }
QLabel#eyebrow { font-size:10px; font-weight:700; color:#7e8ba3; }
QLabel#fileLabel { font-size:20px; font-weight:600; color:#f5f7fc; }
QLabel#folderLabel { color:#e7ecf5; font-size:14px; font-weight:700; }
QLabel#counter {
    color:#c7d0e0; font-weight:600; font-size:12px;
    background:#1a2333; border:1px solid #2a3550; border-radius:10px; padding:6px 12px;
}
QLabel#counts { color:#aab6c8; font-size:12px; background:transparent; border:none; padding:0; }
QLabel#hint { color:#78879e; font-size:11px; }
QLabel#decisionNote { color:#66748c; font-size:11px; }
QLabel#footerNote {
    color:#7e8ba3; font-size:10px; font-weight:600;
    background:#121a29; border:1px solid #223049; border-radius:8px; padding:4px 9px;
}
QLabel#timeLabel { color:#93a1b8; font-family:"Consolas"; font-size:12px; }
QLabel#details { color:#7e8ba3; font-size:11px; }
QCheckBox { color:#c7d0e0; font-size:11px; }
QComboBox {
    background:#192232; border:1px solid #2a3650; border-radius:9px;
    padding:7px 12px; color:#dce4f2; font-size:13px; font-weight:600;
}
QComboBox::drop-down { border:0; width:18px; }
QComboBox QAbstractItemView {
    background:#192232; color:#f1f5f9; border:1px solid #53627a;
    selection-background-color:#16438b; selection-color:#ffffff;
    outline:0; padding:0; margin:0; font-size:13px;
}
QComboBox QAbstractItemView::item { min-height:28px; padding:4px 10px; }
QComboBox QAbstractItemView::item:hover { background:#34445c; color:#ffffff; }
QComboBox QAbstractItemView::item:selected { background:#16438b; color:#ffffff; }

QFrame#headerBar, QFrame#decisionBar { background:transparent; border:none; border-radius:0px; }
QFrame#transportBar { background:transparent; border:none; }
QFrame#videoCard {
    background:#04070b; border:1px solid #24314a; border-radius:12px;
}
QFrame#vDivider { background:#243049; border:none; }
QFrame#warningBar {
    background:#241d10; border:1px solid #5c4a22; border-radius:10px;
}
QLabel#warningTitle { color:#f0c45c; font-size:10px; font-weight:800; }
QLabel#warningText { color:#d9c9a3; font-size:12px; }
QFrame#noteBar {
    background:#0f1624; border:1px solid #1c283c; border-radius:10px;
}
QLabel#noteLabel { color:#7e8ba3; font-size:10px; font-weight:800; padding-top:3px; }
QPlainTextEdit#noteEdit {
    background:transparent; border:none; color:#dce4f2; font-size:12px;
    selection-background-color:#6366f1;
}
QSplitter::handle { background:transparent; border:none; }
QSplitter::handle:hover { background:transparent; border:none; }
QSplitter::handle:pressed { background:transparent; border:none; }

QPushButton {
    background:#192232; border:1px solid #2a3650; border-radius:9px;
    padding:8px 14px; color:#dce4f2; font-size:12px; font-weight:600;
}
QPushButton:hover { background:#223047; border-color:#3a4b6d; }
QPushButton:pressed { background:#131b29; }
QPushButton:disabled { color:#526078; background:#121925; border-color:#1d2839; }
QPushButton#openBtn {
    background:#1b2436; border-color:#39466a; color:#dfe6f5; padding:9px 16px;
}
QPushButton#openBtn:hover { background:#24324a; border-color:#6366f1; }
QPushButton#openBtn:pressed { background:#151d2c; }
QPushButton#helpBtn {
    min-width:32px; max-width:32px; min-height:32px; max-height:32px;
    border-radius:16px; padding:0; color:#aeb9cc; font-weight:700;
}
QPushButton#helpBtn:hover { border-color:#6366f1; color:#ffffff; background:#1d2740; }
QPushButton#finishBtn {
    background:transparent; border:2px solid #a5a8ff; color:#c7c9ff;
    font-size:13px; font-weight:700; padding:8px 20px; border-radius:24px;
}
QPushButton#finishBtn:hover { background:#30315e; border-color:#d0d1ff; }
QPushButton#finishBtn:pressed { background:#5254d8; color:white; }
QPushButton#finishBtn:disabled {
    background:transparent; border-color:#223049; color:#526078;
}
QPushButton#playBtn {
    background:#e8edf7; border-color:#e8edf7;
    color:#0b0f16; font-weight:700;
}
QPushButton#playBtn:hover { background:#ffffff; border-color:#ffffff; }
QPushButton#playBtn:pressed { background:#cbd5e5; border-color:#cbd5e5; }
QPushButton#editBtn:checked {
    background:#6366f1; border-color:#8b8df8; color:#ffffff;
}
QPushButton#editBtn:checked:hover { background:#7679f5; border-color:#a5a8ff; }

QSlider::groove:horizontal { height:5px; background:#1d2738; border-radius:2px; }
QSlider::sub-page:horizontal {
    background:qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6366f1, stop:1 #8b5cf6);
    border-radius:2px;
}
QSlider::handle:horizontal {
    width:14px; height:14px; margin:-5px 0;
    border-radius:7px; background:#f5f7fc; border:2px solid #6366f1;
}
QSlider::handle:horizontal:hover { background:#ffffff; border-color:#a5a8ff; }
QSlider::handle:horizontal:disabled { background:#39445a; border-color:#39445a; }
QSlider::sub-page:horizontal:disabled { background:#2a3446; }
QSlider#volumeSlider::groove:horizontal { height:4px; }
QToolTip {
    background:#1a2333; color:#e7ecf5; border:1px solid #2e3d59;
    padding:6px; border-radius:6px;
}
QMessageBox, QDialog#finishSummary { background:#0f1624; }
QMessageBox QLabel, QDialog#finishSummary QLabel { color:#e7ecf5; }
"""


def fmt(ms):
    s = max(0, ms) // 1000
    return f"{s // 60:02d}:{s % 60:02d}"


def human_size(n):
    n = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"


def details_text(path, duration_ms=0, resolution=None):
    try:
        st = Path(path).stat()
    except OSError:
        return ""
    parts = []
    if resolution is not None and not resolution.isEmpty():
        parts.append(f"{resolution.width()}x{resolution.height()}")
    parts.append(human_size(st.st_size))
    if duration_ms:
        parts.append(fmt(duration_ms))
    parts.append(datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M"))
    return "  ·  ".join(parts)


def wait(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


class BackgroundWidget(QWidget):
    def __init__(self, image_path, parent=None):
        super().__init__(parent)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#0b0f16"))


class ElidedLabel(QLabel):
    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self.setTextFormat(Qt.PlainText)
        self._full_text = text
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self._refresh()

    def setText(self, text):
        self._full_text = text
        self._refresh()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._refresh()

    def _refresh(self):
        elided = self.fontMetrics().elidedText(self._full_text, Qt.ElideRight, max(0, self.width()))
        super().setText(elided)


class FullscreenVideo(QWidget):
    """Paint the existing player's frames in a normal, overlay-friendly QWidget."""
    def __init__(self):
        super().__init__()
        self.frame = QVideoFrame()
        self.setAttribute(Qt.WA_OpaquePaintEvent)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)

    def set_frame(self, frame):
        self.frame = QVideoFrame(frame)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), Qt.black)
        if self.frame.isValid():
            options = QVideoFrame.PaintOptions()
            options.backgroundColor = QColor("black")
            options.aspectRatioMode = Qt.KeepAspectRatio
            self.frame.paint(painter, QRectF(self.rect()), options)


def styled_combo():
    combo = QComboBox()
    combo.setView(QListView())
    view = combo.view()
    view.setMinimumWidth(150)
    view.setSpacing(0)
    view.setFrameShape(QFrame.NoFrame)
    view.setContentsMargins(0, 0, 0, 0)
    view.window().setStyleSheet("background:#192232; border:0; padding:0; margin:0;")
    return combo


class BucketButton(QPushButton):
    def __init__(self, owner, bucket_id, label):
        super().__init__(label)
        self.owner = owner
        self.bucket_id = bucket_id
        self.press_pos = None
        self.drag_preview = None

    def mousePressEvent(self, event):
        self.press_pos = event.position().toPoint() if event.button() == Qt.LeftButton else None
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.press_pos is None or not event.buttons() & Qt.LeftButton:
            return super().mouseMoveEvent(event)
        if self.drag_preview is None:
            if (event.position().toPoint() - self.press_pos).manhattanLength() < QApplication.startDragDistance():
                return super().mouseMoveEvent(event)
            self.setDown(False)
            self.original_order = list(self.owner.bucket_buttons)
            self.owner._bucket_drag_last = None
            self.owner._bucket_drag_split = sum(b.y() == 0 for b in self.original_order)
            self.drag_preview = QLabel(self.owner)
            self.drag_preview.setText(self.text())
            self.drag_preview.setAlignment(Qt.AlignCenter)
            self.drag_preview.setStyleSheet(self.styleSheet() + ' border-radius:10px;')
            self.drag_preview.resize(self.size())
            self.drag_preview.setAttribute(Qt.WA_TransparentForMouseEvents)
            effect = QGraphicsOpacityEffect(self)
            effect.setOpacity(0.0)
            self.setGraphicsEffect(effect)
            self.drag_preview.show()
            self.drag_preview.raise_()
        global_pos = event.globalPosition().toPoint()
        self.drag_preview.move(self.owner.mapFromGlobal(global_pos) - self.press_pos)
        panel = self.owner.bucket_panel
        point = panel.mapFromGlobal(global_pos)
        self.owner._preview_bucket_at(self, point)

    def mouseReleaseEvent(self, event):
        if self.drag_preview is not None:
            inside = self.owner.bucket_scroll.viewport().rect().contains(
                self.owner.bucket_scroll.viewport().mapFromGlobal(event.globalPosition().toPoint()))
            if inside:
                point = self.owner.bucket_panel.mapFromGlobal(event.globalPosition().toPoint())
                self.owner._preview_bucket_at(self, point)
            self._end_drag(inside)
            # Clear QPushButton release state without activating a category.
            self.setDown(False)
            super().mouseReleaseEvent(event)
            event.accept()
            return
        self.press_pos = None
        super().mouseReleaseEvent(event)

    def _end_drag(self, commit):
        self.drag_preview.hide()
        self.drag_preview.deleteLater()
        self.drag_preview = None
        self.press_pos = None
        self.setDown(False)
        self.setGraphicsEffect(None)
        self.owner._bucket_drag_split = None
        if commit:
            self.owner._commit_bucket_preview()
        else:
            self.owner.bucket_buttons = self.original_order
            self.owner._layout_bucket_buttons()


class VidCurator(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("VidCurator")
        self.resize(1180, 800)
        self.setMinimumSize(920, 620)

        self.setAcceptDrops(True)
        self.folder = None
        self.files = []
        self.marks = {}
        self.index = 0
        self.dragging = False
        self.buckets = [dict(b) for b in state.DEFAULT_BUCKETS]
        self.ignored = []
        self.recursive = False
        self.mode = None
        self.undo_stack = []
        self._state_warned = False
        self._videos = []
        self._photos = []
        self._photo_image = None
        self._photo_size = None
        self.notes = {}
        self._note_path = None
        self._note_dirty = False
        self._note_warned = False
        self._note_timer = QTimer(self)
        self._note_timer.setSingleShot(True)
        self._note_timer.setInterval(500)
        self._note_timer.timeout.connect(self._flush_note)
        self._edit_geometry = None
        self._edit_was_maximized = False

        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        self.audio.setVolume(0.8)
        self.settings = QSettings("VidCurator", "VidCurator-Custom")
        self.wheel_delta = 0
        self.player.setPlaybackRate(1.0)
        self.audio.setMuted(self.settings.value("muted", False, type=bool))
        self.video = QVideoWidget()
        self.video.installEventFilter(self)
        self.player.setVideoOutput(self.video)
        self.photo = QLabel()
        self.photo.setTextFormat(Qt.PlainText)
        self.photo.setAlignment(Qt.AlignCenter)
        self.photo.setWordWrap(True)
        self.photo.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.photo.setStyleSheet("background:#04070b; color:#7e8ba3; font-size:13px;")
        self.stage = QStackedWidget()
        self.stage.addWidget(self.video)
        self.stage.addWidget(self.photo)
        self.note_edit = QPlainTextEdit()
        self.note_edit.setObjectName("noteEdit")
        self.note_edit.setPlaceholderText("Přidat poznámku k této položce…")
        self.note_edit.setFixedHeight(64)
        self.note_edit.setTabChangesFocus(True)
        self.note_edit.setFocusPolicy(Qt.NoFocus)
        self.note_edit.setEnabled(False)
        self.note_edit.textChanged.connect(self._note_changed)
        for target in (self.note_edit, self.note_edit.viewport()):
            target.installEventFilter(self)

        self.open_btn = QPushButton("Otevřít")
        self.recent_btn = QPushButton("Poslední")
        self.recent_btn.setFocusPolicy(Qt.NoFocus)
        self.recent_menu = QMenu(self.recent_btn)
        self.recent_btn.setMenu(self.recent_menu)
        self.recent_menu.aboutToShow.connect(self._refresh_recent_menu)
        self.folder_label = QLabel("")
        self.folder_label.setTextFormat(Qt.PlainText)
        self.folder_label.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self.counts = QLabel("")
        self.counter = QLabel("0 / 0")
        self.help_btn = QPushButton("?")
        self.file_label = ElidedLabel("Začni otevřením složky")
        self.details_label = QLabel("")
        self.slider = QSlider(Qt.Horizontal)
        self.time_label = QLabel("00:00 / 00:00")
        self.prev_btn = QPushButton("Předchozí")
        self.back_btn = QPushButton("-5s")
        self.play_btn = QPushButton("▶")
        self.fwd_btn = QPushButton("+5s")
        self.next_btn = QPushButton("Další")
        self.volume_label = QLabel("Hlasitost")
        self.volume = QSlider(Qt.Horizontal)
        self.mute_btn = QPushButton()
        self.mute_btn.setFocusPolicy(Qt.NoFocus)
        self.mute_btn.clicked.connect(self.toggle_mute)
        self._update_mute_button()
        self.badge = QLabel("")
        self.badge.setTextFormat(Qt.PlainText)
        self.finish_btn = QPushButton("✓ Dokončit")
        self.edit_btn = QPushButton("Upravit")
        self.edit_btn.setCheckable(True)
        self.edit_btn.setEnabled(False)
        self.recursive_cb = QCheckBox("Podsložky")
        self.buckets_btn = QPushButton("Složky")
        self.export_btn = QPushButton("Export")
        self.hint_label = QLabel(HINT)
        self.mode_label = QLabel("REŽIM")
        self.mode_combo = styled_combo()
        self.mode_combo.addItems(["Videa", "Fotky", "Obojí"])
        self.brand_mark = QLabel("VC")
        self.brand_title = QLabel("VidCurator")
        self.brand_sub = QLabel("Třídění videí a fotek")
        self.eyebrow = QLabel("AKTUÁLNÍ SOUBOR")
        self.decision_note = QLabel("Ponechat → accepted/   ·   Odmítnout → declined/")
        self.decision_note.setTextFormat(Qt.PlainText)
        self.footer_note = QLabel("POUZE MÍSTNĚ")
        self.warning_bar = QFrame()
        self.warning_title = QLabel("NENÍ VYBRÁNA SLOŽKA")
        self.warning_text = QLabel("Vyber nebo sem přetáhni složku s videi či fotkami.")

        for b in (
            self.open_btn, self.help_btn, self.prev_btn, self.back_btn, self.play_btn,
            self.fwd_btn, self.next_btn, self.finish_btn, self.edit_btn, self.buckets_btn,
            self.export_btn, self.recursive_cb, self.mode_combo,
        ):
            b.setFocusPolicy(Qt.NoFocus)
        self.slider.setFocusPolicy(Qt.NoFocus)
        self.volume.setFocusPolicy(Qt.NoFocus)

        self.play_btn.setObjectName("playBtn")
        self.play_btn.setFixedSize(116, 40)
        self.finish_btn.setObjectName("finishBtn")
        self.open_btn.setObjectName("openBtn")
        self.edit_btn.setObjectName("editBtn")
        self.help_btn.setObjectName("helpBtn")
        self.file_label.setObjectName("fileLabel")
        self.details_label.setObjectName("details")
        self.folder_label.setObjectName("folderLabel")
        self.counter.setObjectName("counter")
        self.counts.setObjectName("counts")
        self.time_label.setObjectName("timeLabel")
        self.hint_label.setObjectName("hint")
        self.brand_mark.setObjectName("brandMark")
        self.brand_title.setObjectName("brandTitle")
        self.brand_sub.setObjectName("brandSub")
        self.eyebrow.setObjectName("eyebrow")
        self.mode_label.setObjectName("eyebrow")
        self.decision_note.setObjectName("decisionNote")
        self.footer_note.setObjectName("footerNote")
        self.warning_bar.setObjectName("warningBar")
        self.warning_title.setObjectName("warningTitle")
        self.warning_text.setObjectName("warningText")
        self.volume.setObjectName("volumeSlider")

        self.volume.setRange(0, 100)
        self.volume.setValue(80)
        self.volume.setFixedWidth(110)
        self.volume.setToolTip("Hlasitost (Ctrl+↑ / Ctrl+↓)")
        self.volume.valueChanged.connect(lambda v: self.audio.setVolume(v / 100))

        self.open_btn.setToolTip("Vyber složku s videi či fotkami (nebo ji sem přetáhni)")
        self.help_btn.setToolTip("Klávesové zkratky (?)")
        self.prev_btn.setToolTip("Předchozí položka (A)")
        self.back_btn.setToolTip("Zpět o 5 sekund (Q)")
        self.play_btn.setToolTip("Přehrát / pozastavit (mezerník)")
        self.fwd_btn.setToolTip("Vpřed o 5 sekund (E)")
        self.next_btn.setToolTip("Další položka (D)")
        self.recursive_cb.setToolTip("Zahrnout také podsložky")
        self.mode_combo.setToolTip("Vyber videa, fotky nebo obojí")
        self.edit_btn.setToolTip("Přepnout rozložení pro úpravy")
        self.buckets_btn.setToolTip("Upravit názvy kategorií a cílové složky")
        self.export_btn.setToolTip("Export třídění do CSV")
        self.buckets_btn.setEnabled(False)
        self.recursive_cb.setEnabled(False)
        self.export_btn.setEnabled(False)
        self.mode_label.setVisible(False)
        self.mode_combo.setVisible(False)
        self.finish_btn.setToolTip("Přesunout označené soubory (F)")
        self.finish_btn.setEnabled(False)

        brand_text = QVBoxLayout()
        brand_text.setSpacing(0)
        brand_text.addWidget(self.brand_title)
        brand_text.addWidget(self.brand_sub)

        header = QFrame()
        header.setObjectName("headerBar")
        top = QHBoxLayout(header)
        top.setContentsMargins(14, 2, 14, 2)
        top.setSpacing(12)
        divider = QFrame()
        divider.setObjectName("vDivider")
        divider.setFixedSize(1, 30)
        self.edit_btn.hide()
        self.undo_btn = QPushButton("↶ Zpět")
        self.undo_btn.setFocusPolicy(Qt.NoFocus)
        self.undo_btn.clicked.connect(self.undo)
        self.settings_btn = QPushButton("⚙")
        self.settings_btn.setFixedSize(40, 36)
        self.settings_btn.setStyleSheet("font-size:22px; padding:0;")
        self.settings_btn.setAccessibleName("Nastavení")
        self.settings_btn.setFocusPolicy(Qt.NoFocus)
        self.settings_btn.clicked.connect(self.show_settings)
        gallery_btn = QPushButton("Galerie")
        gallery_btn.setFocusPolicy(Qt.NoFocus)
        gallery_btn.clicked.connect(self.show_gallery)
        top.addWidget(self.folder_label)
        top.addSpacing(12)
        top.addWidget(self.open_btn)
        top.addWidget(self.recent_btn)
        top.addWidget(self.recursive_cb)
        top.addSpacing(12)
        top.addWidget(self.undo_btn)
        self.export_btn.hide()
        self.help_btn.hide()
        top.addStretch(1)
        maximize_btn = QPushButton("□")
        maximize_btn.setFixedSize(40, 36)
        maximize_btn.setFocusPolicy(Qt.NoFocus)
        maximize_btn.setAccessibleName("Maximalizovat nebo obnovit okno")
        maximize_btn.clicked.connect(self._toggle_window_maximized)
        top.addWidget(maximize_btn)
        top.addWidget(gallery_btn)
        top.addWidget(self.buckets_btn)
        top.addWidget(self.settings_btn)

        warning = QHBoxLayout(self.warning_bar)
        warning.setContentsMargins(12, 7, 12, 7)
        warning.setSpacing(10)
        warning.addWidget(self.warning_title)
        warning.addWidget(self.warning_text, 1)

        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        title_col.addWidget(self.eyebrow)
        title_col.addWidget(self.file_label)
        title_col.addWidget(self.details_label)
        self.stage_header_widget = QWidget()
        stage_header = QHBoxLayout(self.stage_header_widget)
        stage_header.setContentsMargins(0, 0, 0, 0)
        stage_header.setSpacing(16)
        stage_header.addLayout(title_col, 1)
        self.autoplay_cb = QCheckBox("Automaticky přehrávat další video")
        self.autoplay_cb.setChecked(self.settings.value("autoplayNext", True, type=bool))
        self.autoplay_cb.setFocusPolicy(Qt.NoFocus)
        self.autoplay_cb.toggled.connect(self._save_autoplay)
        self.autoplay_cb.hide()
        stage_header.addWidget(self.mode_label)
        stage_header.addWidget(self.mode_combo)
        self.sort_combo = styled_combo()
        self.sort_combo.addItems(["Název A–Z", "Název Z–A", "Velikost ↑", "Velikost ↓", "Délka ↑", "Délka ↓", "Náhodně"])
        self.sort_combo.setCurrentIndex(max(0, min(6, self.settings.value("sortOrder", 0, type=int))))
        self.sort_combo.currentIndexChanged.connect(self.change_sort)
        stage_header.addWidget(self.sort_combo)
        stage_header.addWidget(self.badge, 0, Qt.AlignVCenter)

        video_card = QFrame()
        video_card.setObjectName("videoCard")
        video_layout = QVBoxLayout(video_card)
        video_layout.setContentsMargins(1, 1, 1, 1)
        video_layout.addWidget(self.stage)

        note_card = QFrame()
        note_card.setObjectName("noteBar")
        note_layout = QHBoxLayout(note_card)
        note_layout.setContentsMargins(12, 6, 12, 6)
        note_layout.setSpacing(10)
        note_label = QLabel("POZNÁMKA")
        note_label.setObjectName("noteLabel")
        note_label.setAlignment(Qt.AlignTop)
        note_layout.addWidget(note_label)
        note_layout.addWidget(self.note_edit, 1)

        seek = QHBoxLayout()
        seek.setSpacing(14)
        seek.addWidget(self.slider, 1)
        seek.addWidget(self.time_label)

        transport_card = QFrame()
        transport_card.setObjectName("transportBar")
        transport = QHBoxLayout(transport_card)
        transport.setContentsMargins(0, 0, 0, 0)
        transport.setSpacing(8)
        for b in (self.play_btn, self.prev_btn, self.next_btn):
            transport.addWidget(b)
        transport.addSpacing(6)
        percent_row = QHBoxLayout()
        percent_row.setSpacing(3)
        for percent in (25, 50, 75):
            btn = QPushButton(str(percent))
            btn.setFocusPolicy(Qt.NoFocus)
            btn.setFixedWidth(42)
            btn.setToolTip(f"Přejít na {percent} % videa")
            btn.clicked.connect(lambda checked=False, p=percent: self._seek_percent(p))
            percent_row.addWidget(btn)
        transport.addLayout(percent_row)
        transport.addStretch(1)
        self.seek_seconds = self.settings.value("seekSeconds", 5, type=int)
        if self.seek_seconds not in (5, 10, 30, 60):
            self.seek_seconds = 5
        self.seek_buttons = {}
        for seconds, label in ((5, "5s"), (10, "10s"), (30, "30s"), (60, "1m")):
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setFocusPolicy(Qt.NoFocus)
            btn.setToolTip(f"Krok posunu šipkami: {seconds} s")
            btn.clicked.connect(lambda checked=False, s=seconds: self._set_seek_seconds(s))
            self.seek_buttons[seconds] = btn
            transport.addWidget(btn)
        self._set_seek_seconds(self.seek_seconds)
        transport.addWidget(self.volume_label)
        transport.addWidget(self.volume)
        transport.addWidget(self.mute_btn)

        decision_card = QFrame()
        decision_card.setObjectName("decisionBar")
        decision = QHBoxLayout(decision_card)
        decision.setContentsMargins(14, 12, 14, 12)
        decision.setSpacing(10)
        self.bucket_scroll = QScrollArea()
        self.bucket_scroll.setWidgetResizable(True)
        self.bucket_scroll.setFrameShape(QFrame.NoFrame)
        self.bucket_scroll.setStyleSheet("QScrollArea { background:transparent; border:none; }")
        self.bucket_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.bucket_scroll.setMinimumWidth(0)
        self.bucket_panel = QWidget()
        self.bucket_panel.setAcceptDrops(True)
        self.bucket_scroll.viewport().setAcceptDrops(True)
        self.bucket_panel.setStyleSheet("background:transparent;")
        self.decision_actions = QGridLayout()
        self.decision_actions.setSpacing(6)
        self.bucket_buttons = []
        self.bucket_scroll.setWidget(self.bucket_panel)
        self.bucket_scroll.setFixedHeight(52)
        self.bucket_scroll.viewport().installEventFilter(self)
        decision.addWidget(self.bucket_scroll, 1)
        decision.addWidget(self.finish_btn)

        bottom = QHBoxLayout()
        bottom.setSpacing(12)
        self.hint_label.hide()
        self.footer_note.hide()

        self.preview_panel = QWidget()
        self.preview_layout = QVBoxLayout(self.preview_panel)
        self.preview_layout.setContentsMargins(0, 0, 0, 0)
        self.preview_layout.setSpacing(12)
        self.preview_layout.addWidget(self.stage_header_widget)
        self.preview_layout.addWidget(video_card, 1)

        self.controls_panel = QWidget()
        self.controls_layout = QVBoxLayout(self.controls_panel)
        self.controls_layout.setContentsMargins(0, 0, 0, 0)
        self.controls_layout.setSpacing(5)
        self.controls_layout.addWidget(note_card)
        note_card.hide()
        self.controls_layout.addLayout(seek)
        self.thumbnail_bar = QWidget()
        self.thumbnail_layout = QHBoxLayout(self.thumbnail_bar)
        self.thumbnail_layout.setContentsMargins(0, 0, 0, 0)
        self.controls_layout.addWidget(self.thumbnail_bar)
        self.thumbnail_bar.hide()
        self.thumbnail_processes = []
        self.thumbnail_key = None
        self.controls_layout.addWidget(transport_card)
        self.controls_layout.addWidget(decision_card)
        self.controls_layout.addStretch(1)

        self.body_splitter = QSplitter(Qt.Vertical)
        self.body_splitter.setChildrenCollapsible(False)
        self.body_splitter.setHandleWidth(8)
        self.body_splitter.addWidget(self.preview_panel)
        self.body_splitter.addWidget(self.controls_panel)
        self.body_splitter.setStretchFactor(0, 1)
        self.body_splitter.setStretchFactor(1, 0)

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 6, 0, 16)
        layout.setSpacing(12)
        header_row = QHBoxLayout()
        header_row.setContentsMargins(22, 0, 22, 0)
        header_row.addWidget(header)
        layout.addLayout(header_row)
        header_gradient = QFrame()
        header_gradient.setFixedHeight(1)
        header_gradient.setStyleSheet("background:#202b3c; border:none;")
        layout.addWidget(header_gradient)
        self.warning_text.hide()
        body_layout = QVBoxLayout()
        body_layout.setContentsMargins(22, 0, 22, 0)
        body_layout.setSpacing(12)
        body_layout.addWidget(self.warning_bar, 0, Qt.AlignLeft)
        body_layout.addWidget(self.body_splitter, 1)
        body_layout.addWidget(self.counts, 0, Qt.AlignLeft)
        layout.addLayout(body_layout, 1)

        central = BackgroundWidget(BACKGROUND)
        central.setObjectName("central")
        central.setLayout(layout)
        self._normal_page = central
        self._central_pages = QStackedWidget()
        self._central_pages.addWidget(central)
        self.setCentralWidget(self._central_pages)
        self.setStyleSheet(STYLE)

        self.brand_mark.hide()
        self.brand_title.hide()
        self.brand_sub.hide()
        divider.hide()
        self.counter.hide()
        self.decision_note.hide()
        self.brand_mark.setAlignment(Qt.AlignCenter)
        self.brand_mark.setFixedSize(36, 36)
        self.badge.setAlignment(Qt.AlignCenter)
        self.badge.setMinimumWidth(108)
        self.finish_btn.setMinimumSize(120, 48)
        self.video.setMinimumHeight(300)
        self.slider.setEnabled(False)

        self.open_btn.clicked.connect(self.open_folder)
        self.help_btn.clicked.connect(self.show_help)
        self.prev_btn.clicked.connect(lambda: self.step(-1))
        self.next_btn.clicked.connect(lambda: self.step(1))
        self.back_btn.clicked.connect(lambda: self.seek(-5000))
        self.fwd_btn.clicked.connect(lambda: self.seek(5000))
        self.play_btn.clicked.connect(self.toggle_play)
        self.finish_btn.clicked.connect(self.finish)
        self.finish_btn.setContextMenuPolicy(Qt.CustomContextMenu)
        self.finish_btn.customContextMenuRequested.connect(self.finish_menu)
        self.buckets_btn.clicked.connect(self.edit_buckets)
        self.export_btn.clicked.connect(self.export_csv)
        self.recursive_cb.toggled.connect(self.toggle_recursive)
        self.mode_combo.currentIndexChanged.connect(self._change_mode)
        self.edit_btn.toggled.connect(self._set_edit_mode)

        self.slider.sliderPressed.connect(self._drag_start)
        self.slider.sliderReleased.connect(self._drag_end)
        self.slider.sliderMoved.connect(
            lambda ms: self.time_label.setText(f"{fmt(ms)} / {fmt(self.player.duration())}")
        )
        self.player.positionChanged.connect(self._on_position)
        self.player.durationChanged.connect(self._on_duration)
        self.player.metaDataChanged.connect(self._update_details)
        self.player.metaDataChanged.connect(self.apply_playback_rate)
        self.player.playbackStateChanged.connect(self._on_state)
        self.player.errorOccurred.connect(self._on_error)

        for key, fn in (
            ("W", lambda: self.mark(0)),
            ("S", lambda: self.mark(1)),
            ("Q", lambda: self.seek(-self.seek_seconds * 1000)),
            ("E", lambda: self.seek(self.seek_seconds * 1000)),
            ("A", lambda: self.step(-1)),
            ("D", lambda: self.step(1)),
            ("Space", self.toggle_play),
            ("Ctrl+Up", lambda: self.volume.setValue(min(100, self.volume.value() + 5))),
            ("Ctrl+Down", lambda: self.volume.setValue(max(0, self.volume.value() - 5))),
            ("Ctrl+Z", self.undo),
            ("F", self.finish),
            ("?", self.show_help),
        ) + tuple((str(i), lambda i=i: self.mark(i)) for i in range(1, 10)):
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.setAutoRepeat(False)
            shortcut.activated.connect(fn)

        self._build_bucket_buttons()
        self._update_counts()

    def open_folder(self):
        recent = self.settings.value("recentFolders", [], type=list)
        start = next((str(p) for p in ([self.folder] + recent) if p and Path(p).is_dir()), str(Path.home()))
        folder = QFileDialog.getExistingDirectory(self, "Vyber složku", start)
        if not folder:
            return
        self.open_path(Path(folder))

    def _drop_path(self, event):
        urls = event.mimeData().urls()
        if len(urls) != 1 or not urls[0].isLocalFile():
            return None
        path = Path(urls[0].toLocalFile())
        if path.is_dir() or (path.is_file() and curator.kind(path) == "video"):
            return path
        return None

    def dragEnterEvent(self, event):
        if self._drop_path(event) is not None:
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        path = self._drop_path(event)
        if path is None:
            event.ignore()
            return
        event.acceptProposedAction()
        if path.is_dir():
            self.open_path(path)
        else:
            self.open_path(path.parent, dropped_video=path)

    def _set_edit_mode(self, enabled):
        self.note_edit.clearFocus()
        if enabled:
            self._edit_was_maximized = self.isMaximized()
            self._edit_geometry = self.geometry()
            self.showMaximized()
            self.preview_layout.removeWidget(self.stage_header_widget)
            self.controls_layout.insertWidget(0, self.stage_header_widget)
            self.body_splitter.setOrientation(Qt.Horizontal)
            self.body_splitter.setStretchFactor(0, 0)
            self.body_splitter.setStretchFactor(1, 1)
            self.preview_panel.setMinimumWidth(160)
            self.controls_panel.setMinimumWidth(320)
            self._size_edit_preview()
            QTimer.singleShot(0, self._size_edit_preview)
        else:
            self.controls_layout.removeWidget(self.stage_header_widget)
            self.preview_layout.insertWidget(0, self.stage_header_widget)
            self.body_splitter.setOrientation(Qt.Vertical)
            self.preview_panel.setMinimumWidth(0)
            self.controls_panel.setMinimumWidth(0)
            self.body_splitter.setStretchFactor(0, 1)
            self.body_splitter.setStretchFactor(1, 0)
            if self._edit_geometry is not None and not self._edit_was_maximized:
                self.showNormal()
                self.setGeometry(self._edit_geometry)
            self._edit_geometry = None

    def _size_edit_preview(self):
        if not self.edit_btn.isChecked():
            return
        width = self.body_splitter.width()
        if width <= 0:
            width = self.width()
        left = max(self.preview_panel.minimumWidth(), width // 4)
        left = min(left, max(1, width - self.controls_panel.minimumWidth()))
        self.body_splitter.setSizes([left, max(1, width - left)])

    def _update_mute_button(self):
        muted = self.audio.isMuted()
        self.mute_btn.setText("🔇" if muted else "🔊")
        self.mute_btn.setToolTip("Zapnout zvuk" if muted else "Ztlumit zvuk")

    def toggle_mute(self):
        self.audio.setMuted(not self.audio.isMuted())
        self.settings.setValue("muted", self.audio.isMuted())
        self.settings.sync()
        self._update_mute_button()

    def _toggle_window_maximized(self):
        if self.isMaximized():
            self.showNormal()
            geometry = getattr(self, "_before_maximize_geometry", None)
            if geometry is not None:
                self.setGeometry(geometry)
        else:
            self._before_maximize_geometry = self.geometry()
            self.showMaximized()

    def _toggle_fullscreen(self):
        if getattr(self, "_fs_host", None) is not None:
            self._exit_fullscreen()
            return
        if not self.files or self._is_photo():
            return
        self._fs_maximized = self.isMaximized()
        self._fs_geometry = self.saveGeometry()
        # Do not publish the active fullscreen state until all its controls exist:
        # app-wide event filters run synchronously even while constructing widgets.
        host = FullscreenVideo()
        self._fs_controls = QWidget(host)
        self._fs_controls.setStyleSheet("background:transparent; border:none;")
        layout = QVBoxLayout(self._fs_controls)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        timeline = QHBoxLayout()
        self._fs_slider = QSlider(Qt.Horizontal)
        self._fs_slider.setFocusPolicy(Qt.NoFocus)
        self._fs_slider.setStyleSheet("QSlider::groove:horizontal {height:4px;background:#888;border-radius:2px;} QSlider::sub-page:horizontal {background:#60a5fa;} QSlider::handle:horizontal {background:#fff;width:10px;margin:-4px 0;border-radius:5px;}")
        self._fs_slider.setRange(0, max(0, self.player.duration()))
        self._fs_slider.setValue(self.player.position())
        self._fs_slider.sliderMoved.connect(self.player.setPosition)
        timeline.addWidget(self._fs_slider, 1)
        self._fs_time = QLabel()
        self._fs_time.setStyleSheet("color:white;font-size:16px;font-weight:700;background:transparent;")
        timeline.addWidget(self._fs_time)
        self._fs_volume = QSlider(Qt.Horizontal)
        self._fs_volume.setFocusPolicy(Qt.NoFocus)
        self._fs_volume.setFixedWidth(100)
        self._fs_volume.setStyleSheet(self._fs_slider.styleSheet())
        self._fs_volume.setRange(0, 100)
        self._fs_volume.setValue(self.volume.value())
        self._fs_volume.valueChanged.connect(self.volume.setValue)
        timeline.addWidget(self._fs_volume)
        self._fs_mute = QPushButton(self.mute_btn.text())
        self._fs_mute.setFocusPolicy(Qt.NoFocus)
        self._fs_mute.setFixedSize(34, 28)
        self._fs_mute.setStyleSheet('color:white;background:transparent;border:none;font-size:17px;padding:0;')
        self._fs_mute.clicked.connect(self.toggle_mute)
        timeline.addWidget(self._fs_mute)
        layout.addLayout(timeline)
        rows = QVBoxLayout()
        rows.setSpacing(4)
        self._fs_rows = rows
        layout.addLayout(rows)
        self._fs_buttons = []
        self._fs_build_buttons()
        self._fs_timer = QTimer(self)
        self._fs_timer.setInterval(50)
        self._fs_timer.timeout.connect(self._fs_tick)
        self._fs_last_inside = 0
        self._fs_controls.hide()
        self._central_pages.addWidget(host)
        sink = self.video.videoSink()
        sink.videoFrameChanged.connect(host.set_frame)
        host.set_frame(sink.videoFrame())
        self._fs_host = host
        self._central_pages.setCurrentWidget(host)
        self.showFullScreen()
        host.setFocus()
        self._fs_timer.start()
        self._fs_tick()

    def _fs_build_buttons(self):
        while self._fs_rows.count():
            item = self._fs_rows.takeAt(0)
            row = item.layout()
            if row:
                while row.count():
                    w = row.takeAt(0).widget()
                    if w:
                        w.hide()
                        w.deleteLater()
                row.deleteLater()
        self._fs_buttons = []
        for i, bucket in enumerate(self.buckets):
            button = QPushButton(bucket["label"])
            button.setFocusPolicy(Qt.NoFocus)
            button.setStyleSheet(f"background:{self._bucket_color(bucket)};color:white;border:none;border-radius:8px;padding:8px 14px;font-weight:700;")
            button.clicked.connect(lambda _, i=i: self.mark(i))
            self._fs_buttons.append(button)
        row = QHBoxLayout()
        row.setSpacing(6)
        row.addStretch(1)
        for button in self._fs_buttons:
            button.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
            button.setMaximumWidth(max(120, button.sizeHint().width()))
            row.addWidget(button)
        row.addStretch(1)
        self._fs_rows.addLayout(row)

    def _fs_tick(self):
        host = getattr(self, "_fs_host", None)
        if host is None:
            return
        if not self.files or self._is_photo():
            self._exit_fullscreen()
            return
        controls = self._fs_controls
        width = max(1, host.width()-16)
        controls.setGeometry(8, max(0, host.height()-controls.sizeHint().height()-7), width, controls.sizeHint().height())
        controls.raise_()
        point = host.mapFromGlobal(QCursor.pos())
        inside = host.rect().contains(point) and (point.y() >= host.height()-18 or (controls.isVisible() and controls.geometry().contains(point)))
        import time
        now = time.monotonic()
        if inside or self._fs_slider.isSliderDown() or self._fs_volume.isSliderDown() or self._fs_mute.isDown() or any(b.isDown() for b in self._fs_buttons):
            self._fs_last_inside = now
        auto = self.settings.value("fullscreenAutoHide", True, type=bool)
        delay = self.settings.value("fullscreenHideDelay", 1.0, type=float)
        controls.setVisible(not auto or now-self._fs_last_inside < delay)
        self._fs_slider.setRange(0, max(0, self.player.duration()))
        if not self._fs_slider.isSliderDown():
            self._fs_slider.setValue(self.player.position())
        self._fs_time.setText(f"{fmt(self.player.position())} / {fmt(self.player.duration())}")
        if not self._fs_volume.isSliderDown():
            self._fs_volume.setValue(self.volume.value())
        self._fs_mute.setText(self.mute_btn.text())

    def _exit_fullscreen(self):
        host = getattr(self, "_fs_host", None)
        if host is None:
            return
        self._fs_host = None
        self._fs_timer.stop()
        self._fs_timer.deleteLater()
        self.video.videoSink().videoFrameChanged.disconnect(host.set_frame)
        self._central_pages.setCurrentWidget(self._normal_page)
        self._central_pages.removeWidget(host)
        host.hide()
        host.deleteLater()
        if self._fs_maximized:
            self.showMaximized()
        else:
            self.showNormal()
            self.restoreGeometry(self._fs_geometry)

    def eventFilter(self, obj, event):
        if getattr(self, "_fs_host", None) is not None:
            if event.type() == QEvent.MouseButtonDblClick and event.button() == Qt.LeftButton and obj is self._fs_host:
                self._exit_fullscreen()
                return True
            if event.type() == QEvent.KeyPress and event.key() == Qt.Key_Escape and QApplication.activeModalWidget() is None:
                self._exit_fullscreen()
                return True
            if obj is getattr(self, "_fs_slider", None) and event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
                value = round(self._fs_slider.maximum() * max(0, min(1, event.position().x()/max(1,self._fs_slider.width()))))
                self._fs_slider.setValue(value)
                self.player.setPosition(value)
                self._fs_slider.setSliderDown(True)
                return True
            if obj is getattr(self, "_fs_slider", None) and event.type() == QEvent.MouseMove and self._fs_slider.isSliderDown():
                value = round(self._fs_slider.maximum() * max(0, min(1, event.position().x()/max(1,self._fs_slider.width()))))
                self._fs_slider.setValue(value)
                self.player.setPosition(value)
                return True
            if obj is getattr(self, "_fs_slider", None) and event.type() == QEvent.MouseButtonRelease:
                self._fs_slider.setSliderDown(False)
                return True
        if hasattr(self, "bucket_scroll") and obj is self.bucket_scroll.viewport() and event.type() == QEvent.Resize:
            QTimer.singleShot(0, self._layout_bucket_buttons)
        if event.type() == QEvent.KeyPress and event.key() == Qt.Key_Escape:
            for button in getattr(self, "bucket_buttons", []):
                if button.drag_preview is not None:
                    button._end_drag(False)
                    return True
        if event.type() == QEvent.ToolTip:
            return True
        if obj is getattr(self, "folder_label", None) and event.type() == QEvent.MouseButtonPress and event.button() == Qt.MiddleButton:
            if self.folder is not None:
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.folder.parent.resolve())))
            return True
        if obj is getattr(self, "video", None) and event.type() == QEvent.MouseButtonPress and event.button() == Qt.MiddleButton:
            if self.files and not self._is_photo():
                folder = self.files[self.index].parent
                menu = QMenu(self)
                action = menu.addAction("Otevřít složku")
                external = menu.addAction("Otevřít v externím přehrávači")
                chosen = menu.exec(event.globalPosition().toPoint())
                if chosen == action:
                    QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder.resolve())))
                elif chosen == external:
                    self.player.pause()
                    QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.files[self.index].resolve())))
            return True
        if obj is getattr(self, "video", None):
            if event.type() == QEvent.MouseButtonDblClick and event.button() == Qt.LeftButton:
                self._toggle_fullscreen()
                return True
        if obj in (getattr(self, "video", None), getattr(self, "_fs_host", None)) and event.type() == QEvent.Wheel:
            self.wheel_delta += event.angleDelta().y()
            steps = int(self.wheel_delta / 120)
            if steps:
                self.wheel_delta -= steps * 120
                self.seek(-steps * self.seek_seconds * 1000)
            event.accept()
            return True
        if obj is getattr(self, "file_label", None) and event.type() == QEvent.MouseButtonPress and event.button() == Qt.RightButton:
            self.rename_current()
            return True
        if isinstance(obj, QWidget) and (obj is self or self.isAncestorOf(obj)):
            if event.type() in (QEvent.ShortcutOverride, QEvent.KeyPress) and event.key() in (Qt.Key_Left, Qt.Key_Right) and event.modifiers() == Qt.NoModifier:
                if QApplication.activeModalWidget() is None and QApplication.activePopupWidget() is None:
                    event.accept()
                    if event.type() == QEvent.KeyPress:
                        self.seek(self.seek_seconds * 1000 * (-1 if event.key() == Qt.Key_Left else 1))
                    return True
            if event.type() in (QEvent.DragEnter, QEvent.DragMove, QEvent.Drop) and self._drop_path(event) is not None:
                if event.type() == QEvent.Drop:
                    self.dropEvent(event)
                else:
                    event.acceptProposedAction()
                return True
        if obj is getattr(self, "slider", None) and event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
            if self.slider.isEnabled():
                option = QStyleOptionSlider()
                self.slider.initStyleOption(option)
                groove = self.slider.style().subControlRect(QStyle.CC_Slider, option, QStyle.SC_SliderGroove, self.slider)
                handle = self.slider.style().subControlRect(QStyle.CC_Slider, option, QStyle.SC_SliderHandle, self.slider)
                if not handle.contains(event.position().toPoint()):
                    span = max(1, groove.width() - handle.width())
                    offset = round(event.position().x() - groove.x() - handle.width() / 2)
                    value = QStyle.sliderValueFromPosition(self.slider.minimum(), self.slider.maximum(), max(0, min(span, offset)), span, option.upsideDown)
                    self.slider.setValue(value)
                    self.player.setPosition(value)
                    return True
        if obj in (self.video, getattr(self, "_fs_host", None)) and event.type() == QEvent.MouseButtonPress and event.button() == Qt.RightButton:
            self.toggle_play()
            return True
        if hasattr(self, "note_edit") and obj in (self.note_edit, self.note_edit.viewport()):
            if event.type() == QEvent.FocusOut:
                self._flush_note()
            elif event.type() == QEvent.KeyPress:
                if event.key() == Qt.Key_Escape or (
                    event.key() in (Qt.Key_Return, Qt.Key_Enter)
                    and event.modifiers() & Qt.ControlModifier
                ):
                    self.note_edit.clearFocus()
                    return True
        return super().eventFilter(obj, event)

    def rename_current(self):
        if not self.files:
            return
        src = self.files[self.index]
        dialog = QInputDialog(self)
        dialog.setWindowTitle("Přejmenovat soubor")
        dialog.setLabelText("Nový název (bez přípony):")
        dialog.setTextValue(src.stem)
        dialog.setMinimumWidth(560)
        dialog.resize(600, dialog.sizeHint().height())
        dialog.setOkButtonText("Přejmenovat")
        dialog.setCancelButtonText("Zrušit")
        ok = dialog.exec() == QDialog.Accepted
        name = dialog.textValue()
        if not ok or not name.strip():
            return
        name = name.strip()
        if name in (".", "..") or "/" in name or chr(92) in name:
            QMessageBox.warning(self, "Neplatný název", "Název nesmí obsahovat lomítka.")
            return
        dst = src.with_name(name + src.suffix)
        if dst == src:
            return
        if dst.exists():
            QMessageBox.warning(self, "Soubor již existuje", "Vyber jiný název.")
            return
        self._flush_note()
        self.player.stop()
        self.player.setSource(QUrl())
        try:
            src.rename(dst)
        except OSError as e:
            QMessageBox.critical(self, "Přejmenování se nezdařilo", str(e))
            self.load(autoplay=False)
            return
        try:
            state.move_note(src, dst)
        except OSError as e:
            QMessageBox.warning(self, "Poznámku nelze přesunout", str(e))
        if src in self.marks:
            self.marks[dst] = self.marks.pop(src)
        if src in self.notes:
            self.notes[dst] = self.notes.pop(src)
        self.undo_stack = [(dst if p == src else p, mark, i) for p, mark, i in self.undo_stack]
        self.files = [dst if p == src else p for p in self.files]
        self._videos = [dst if p == src else p for p in self._videos]
        self._photos = [dst if p == src else p for p in self._photos]
        self._note_path = dst
        self._save_state()
        self.load(autoplay=False)

    def focus_note(self):
        if self.files:
            self.note_edit.setFocus()

    def _note_changed(self):
        if self._note_path is None:
            return
        text = self.note_edit.toPlainText()
        if text.strip():
            self.notes[self._note_path] = text
        else:
            self.notes.pop(self._note_path, None)
        self._note_dirty = True
        self._note_timer.start()

    def _flush_note(self):
        self._note_timer.stop()
        if not self._note_dirty or self._note_path is None:
            return
        try:
            state.save_note(self._note_path, self.notes.get(self._note_path, ""))
            self._note_dirty = False
        except OSError as e:
            if not self._note_warned:
                self._note_warned = True
                QMessageBox.warning(
                    self, "Poznámku se nepodařilo uložit", f"Poznámka zůstane v paměti pouze do ukončení programu.\n{e}"
                )

    def closeEvent(self, event):
        self._remember_position()
        self._flush_note()
        self.settings.setValue("windowGeometry", self._fs_geometry if getattr(self, "_fs_host", None) is not None else self.saveGeometry())
        self.settings.sync()
        super().closeEvent(event)

    def _remember_position(self):
        if self.folder and self.files:
            self.settings.setValue("resume/" + str(self.folder), str(self.files[self.index]))
            self.settings.setValue("position/" + str(self.folder), self.player.position())
            self.settings.sync()

    def _refresh_recent_menu(self):
        self.recent_menu.clear()
        paths = self.settings.value("recentFolders", [], type=list)
        for path in paths[:3]:
            action = self.recent_menu.addAction(Path(path).name or path)
            action.setToolTip(path)
            action.triggered.connect(lambda checked=False, p=path: self.open_path(Path(p)))
        if not paths:
            self.recent_menu.addAction("Žádné poslední složky").setEnabled(False)

    def open_path(self, folder, dropped_video=None):
        self._exit_fullscreen()
        self._remember_position()
        self._flush_note()
        folder = Path(folder)
        data = state.load(folder)
        try:
            existing = {b["folder"] for b in data["buckets"]}
            for child in sorted(folder.iterdir(), key=lambda p: p.name.casefold()):
                if child.is_dir() and not child.is_symlink() and not child.name.startswith(".") and "\\" not in child.name and child.name not in existing:
                    data["buckets"].append({"id": "auto-folder:" + child.name, "label": child.name, "folder": child.name})
                    existing.add(child.name)
        except OSError as e:
            QMessageBox.warning(self, "Chyba složky", str(e))
            return
        if dropped_video is not None:
            data["recursive"] = False
        try:
            videos, photos = curator.scan_media(
                folder,
                data["recursive"],
                [b["folder"] for b in data["buckets"] if not b["id"].startswith("auto-folder:")] + data["ignored"],
            )
        except OSError as e:
            QMessageBox.critical(self, "Chyba složky", f"Složku se nepodařilo načíst:\n{e}")
            return
        if not videos and not photos and not any((folder / b["folder"]).is_dir() for b in data["buckets"]):
            QMessageBox.information(
                self, "Žádná média", "V této složce nejsou žádná videa ani fotky."
            )
            return
        mode = "videos" if dropped_video is not None else (data["mode"] if self._mode_has(data["mode"], videos, photos) else None)
        save_mode = False
        if mode is None:
            if videos and photos:
                mode = self._prompt_mode(len(videos), len(photos))
                if mode is None:
                    return
                save_mode = True
            else:
                mode = "videos" if videos or not photos else "photos"
        self.folder = folder
        self.buckets = data["buckets"]
        self.ignored = data["ignored"]
        self.recursive = data["recursive"]
        self.recursive_cb.blockSignals(True)
        self.recursive_cb.setChecked(self.recursive)
        self.recursive_cb.blockSignals(False)
        self._state_warned = False
        self._note_warned = False
        self.marks = {folder / rel: bid for rel, bid in data["marks"].items()}
        self.notes = {}
        for path in videos + photos:
            note = state.load_note(path)
            if note:
                self.notes[path] = note
        self.mode = mode
        self._videos, self._photos = videos, photos
        self.files = self._files_for_mode()
        self.index = self.files.index(dropped_video) if dropped_video in self.files else self._first_unmarked()
        self.undo_stack = []
        self._build_bucket_buttons()
        self.warning_bar.setVisible(False)
        self.folder_label.setText(self._status_text())
        self.folder_label.setToolTip(str(folder))
        self.finish_btn.setEnabled(True)
        self.buckets_btn.setEnabled(True)
        self.recursive_cb.setEnabled(True)
        self.export_btn.setEnabled(True)
        self._apply_mode()
        self._update_counts()
        resume = self.settings.value("resume/" + str(folder), "")
        if dropped_video is None and resume and Path(resume) in self.files:
            self.index = self.files.index(Path(resume))
        self.load(autoplay=False)
        recent = self.settings.value("recentFolders", [], type=list)
        self.settings.setValue("recentFolders", ([str(folder)] + [p for p in recent if p != str(folder)])[:3])
        self.settings.sync()
        if save_mode:
            self._save_state()

    def _status_text(self):
        noun = {"videos": "videa", "photos": "fotky", "both": "soubory"}[self.mode]
        return self.folder.name or str(self.folder)

    def _mode_has(self, mode, videos, photos):
        return bool(
            (mode == "videos" and videos)
            or (mode == "photos" and photos)
            or (mode == "both" and (videos or photos))
        )

    def _files_for_mode(self):
        paths = list(self._videos if self.mode == "videos" else self._photos if self.mode == "photos" else self._videos + self._photos)
        order = self.sort_combo.currentIndex()
        paths.sort(key=lambda p: (p.name.casefold(), str(p)))
        if order == 1:
            paths.reverse()
        elif order in (2, 3):
            def size(p):
                try:
                    return p.stat().st_size
                except OSError:
                    return -1
            paths.sort(key=size, reverse=order == 3)
        elif order in (4, 5):
            probe = shutil.which("ffprobe")
            if not probe:
                QMessageBox.warning(self, "Řazení podle délky", "Je potřeba FFprobe (součást FFmpeg).")
                return paths
            from concurrent.futures import ThreadPoolExecutor
            def duration(p):
                if curator.kind(p) != "video":
                    return -1
                try:
                    return float(subprocess.check_output([probe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(p)], timeout=4, stderr=subprocess.DEVNULL).strip())
                except (OSError, ValueError, subprocess.SubprocessError):
                    return -1
            QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                with ThreadPoolExecutor(max_workers=6) as pool:
                    durations = dict(zip(paths, pool.map(duration, paths)))
                paths.sort(key=lambda p: (durations[p] < 0, durations[p] if order == 4 else -durations[p]))
            finally:
                QApplication.restoreOverrideCursor()
        elif order == 6:
            import random
            random.shuffle(paths)
        return paths

    def change_sort(self, order):
        self.settings.setValue("sortOrder", order)
        if not self.files:
            return
        current = self.files[self.index]
        self.files = self._files_for_mode()
        self.index = self.files.index(current)

    def _sync_mode_combo(self):
        self.mode_combo.blockSignals(True)
        self.mode_combo.setCurrentIndex(("videos", "photos", "both").index(self.mode))
        self.mode_combo.blockSignals(False)

    def _apply_mode(self):
        self.mode_label.setVisible(True)
        self.mode_combo.setVisible(True)
        self._sync_mode_combo()

    def _prompt_mode(self, videos, photos):
        box = QMessageBox(self)
        box.setWindowTitle("Smíšený obsah složky")
        box.setIcon(QMessageBox.Question)
        box.setText(
            f"Tato složka obsahuje videa ({videos}) a fotky ({photos}).\n"
            "Co chceš třídit?"
        )
        choices = {
            box.addButton(f"Videa ({videos})", QMessageBox.AcceptRole): "videos",
            box.addButton(f"Fotky ({photos})", QMessageBox.AcceptRole): "photos",
            box.addButton(f"Obojí ({videos + photos})", QMessageBox.AcceptRole): "both",
        }
        box.addButton(QMessageBox.Cancel)
        box.exec()
        return choices.get(box.clickedButton())

    def _change_mode(self, _index):
        mode = ("videos", "photos", "both")[self.mode_combo.currentIndex()]
        if mode == self.mode or self.folder is None:
            return
        if not self._mode_has(mode, self._videos, self._photos):
            noun = {"videos": "videa", "photos": "fotky"}.get(mode, "média")
            QMessageBox.information(self, "Žádná média", f"V této složce chybí vybraný typ souborů: {noun}.")
            self._sync_mode_combo()
            return
        self.mode = mode
        self.undo_stack = []
        self._save_state()
        self._apply_mode()
        try:
            self._rescan()
        except OSError as e:
            QMessageBox.critical(self, "Chyba složky", f"Složku se nepodařilo načíst:\n{e}")

    def _exclude_dirs(self):
        return sorted({b["folder"] for b in self.buckets if not b["id"].startswith("auto-folder:")} | set(self.ignored))

    def _first_unmarked(self):
        return next((i for i, p in enumerate(self.files) if p not in self.marks), 0)

    def _save_state(self):
        if self.folder is None:
            return
        marks = {p.relative_to(self.folder).as_posix(): bid for p, bid in self.marks.items()}
        try:
            state.save(
                self.folder,
                {
                    "buckets": self.buckets,
                    "marks": marks,
                    "ignored": self.ignored,
                    "recursive": self.recursive,
                    "mode": self.mode,
                },
            )
        except OSError as e:
            if not self._state_warned:
                self._state_warned = True
                QMessageBox.warning(
                    self, "Třídění se nepodařilo uložit",
                    f"Označení zůstanou v paměti pouze do ukončení programu.\n{e}",
                )

    def _rescan(self):
        if self.folder is None:
            return
        current = self.files[self.index] if 0 <= self.index < len(self.files) else None
        self._videos, self._photos = curator.scan_media(
            self.folder, self.recursive, self._exclude_dirs()
        )
        self.files = self._files_for_mode()
        self.index = (
            self.files.index(current) if current in self.files else self._first_unmarked()
        )
        self.folder_label.setText(self._status_text())
        self.finish_btn.setEnabled(bool(self.files))
        self.export_btn.setEnabled(bool(self.files))
        self._apply_mode()
        self._update_counts()
        self.load(autoplay=False)

    def toggle_recursive(self, checked):
        if checked:
            answer = QMessageBox.question(
                self, "Zahrnout podsložky?",
                "Chceš načíst také videa a další média ze všech podsložek?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                self.recursive_cb.blockSignals(True)
                self.recursive_cb.setChecked(self.recursive)
                self.recursive_cb.blockSignals(False)
                return
        previous = self.recursive
        self.recursive = checked
        try:
            self._rescan()
            self._save_state()
        except OSError as e:
            self.recursive = previous
            self.recursive_cb.blockSignals(True)
            self.recursive_cb.setChecked(previous)
            self.recursive_cb.blockSignals(False)
            QMessageBox.critical(self, "Chyba složky", f"Složku se nepodařilo načíst:\n{e}")

    def _save_autoplay(self, checked):
        self.settings.setValue("autoplayNext", checked)
        self.settings.sync()

    def load(self, autoplay=None):
        self.clear_thumbnails()
        self.wheel_delta = 0
        if autoplay is None:
            autoplay = self.autoplay_cb.isChecked()
        self._flush_note()
        if self.note_edit.hasFocus():
            self.note_edit.clearFocus()
        self.edit_btn.setEnabled(bool(self.files))
        if not self.files and self.edit_btn.isChecked():
            self.edit_btn.setChecked(False)
        if not self.files:
            self._note_path = None
            self.note_edit.blockSignals(True)
            self.note_edit.clear()
            self.note_edit.blockSignals(False)
            self.note_edit.setEnabled(False)
            self.counter.setText("0 / 0")
            self.file_label.setText(
                "Není co třídit. Otevři jinou složku nebo změň režim."
                if self.folder else ""
            )
            self.details_label.setText("")
            self.badge.setText("")
            self.player.stop()
            self.player.setSource(QUrl())
            self._photo_image = None
            self._photo_size = None
            self.photo.clear()
            return
        self.index = max(0, min(self.index, len(self.files) - 1))
        path = self.files[self.index]
        self._note_path = path
        self.note_edit.blockSignals(True)
        self.note_edit.setPlainText(self.notes.get(path, ""))
        self.note_edit.blockSignals(False)
        self.note_edit.setEnabled(False)
        is_video = curator.kind(path) == "video"
        self.hint_label.setText(HINT if is_video else PHOTO_HINT)
        self.counter.setText(f"{self.index + 1} / {len(self.files)}")
        self.file_label.setText(path.name)
        self.file_label.setToolTip(str(path))
        if is_video:
            self.stage.setCurrentWidget(self.video)
            self.player.setPlaybackRate(1.0)
            self.player.setSource(QUrl.fromLocalFile(str(path)))
            self.apply_playback_rate()
            self.player.setPosition(0)
            if autoplay:
                self.player.play()
            else:
                self.player.pause()
            self.slider.setValue(0)
            self.time_label.setText("00:00 / 00:00")
            self.slider.setEnabled(False)
            self._photo_image = None
            self._photo_size = None
            self.photo.clear()
            self._set_video_controls(True)
        else:
            self.player.stop()
            self.player.setSource(QUrl())
            self.stage.setCurrentWidget(self.photo)
            self._show_photo(path)
            self.slider.setValue(0)
            self.slider.setEnabled(False)
            self.time_label.setText("Fotka")
            self._set_video_controls(False)
        self._update_badge()
        self._update_details()

    def _is_photo(self):
        return bool(self.files) and curator.kind(self.files[self.index]) == "photo"

    def _set_video_controls(self, enabled):
        for widget in (self.back_btn, self.fwd_btn, self.play_btn, self.volume, self.mute_btn):
            widget.setEnabled(enabled)

    def _show_photo(self, path):
        try:
            image, size = photos.load(path)
        except Exception as e:
            self._photo_image = None
            self._photo_size = None
            self.photo.setPixmap(QPixmap())
            self.photo.setText(f"Nelze otevřít {path.name}\n{e}")
            return
        self._photo_image = image
        self._photo_size = size
        self._refresh_photo()

    def _refresh_photo(self):
        if self._photo_image is None:
            return
        size = self.photo.size()
        if size.isEmpty():
            return
        self.photo.setText("")
        self.photo.setPixmap(
            QPixmap.fromImage(
                self._photo_image.scaled(size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )
        )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if getattr(self, "_photo_image", None) is not None:
            self._refresh_photo()

    def _update_details(self):
        if not self.files:
            self.details_label.setText("")
            return
        path = self.files[self.index]
        if curator.kind(path) == "video":
            resolution = self.player.metaData().value(QMediaMetaData.Key.Resolution)
            self.details_label.setText(
                details_text(path, self.player.duration(), resolution)
            )
        else:
            self.details_label.setText(details_text(path, 0, self._photo_size))

    def _update_badge(self):
        mark = self.marks.get(self.files[self.index]) if self.files else None
        bucket = next((b for b in self.buckets if b["id"] == mark), None)
        if bucket is None:
            self.badge.setText("")
            self.badge.setStyleSheet("")
            return
        color = self._bucket_color(bucket)
        self.badge.setStyleSheet(
            f"color:#ffffff; font-weight:700; font-size:11px; padding:6px 14px;"
            f"border-radius:10px; background:{color}; border:1px solid {color};"
        )
        self.badge.setText(bucket["label"].upper())

    def _update_counts(self):
        counts = {b["id"]: 0 for b in self.buckets}
        sizes = dict.fromkeys(counts, 0)
        unknown = set()
        for path in self.files:
            bid = self.marks.get(path)
            if bid in counts:
                counts[bid] += 1
                try:
                    sizes[bid] += path.stat().st_size
                except OSError:
                    unknown.add(bid)
        remaining = len(self.files) - sum(counts.values())
        self.counts.setTextFormat(Qt.RichText)
        self.counts.setText(f"Zbývá <b>{remaining}</b> z {len(self.files)}")
        for i, bucket in enumerate(self.buckets):
            if i < len(self.bucket_buttons):
                bid = bucket["id"]
                size = sizes[bid]
                if size >= 10**9:
                    label = f"{size / 10**9:.2f} GB"
                elif size >= 10**6:
                    label = f"{size / 10**6:.1f} MB"
                elif size:
                    label = f"{size / 1000:.1f} kB"
                else:
                    label = "0 MB"
                if bid in unknown:
                    label += " + ?"
                self.bucket_buttons[i].setText(f"{bucket['label']} ({counts[bid]} · {label})")
        self._layout_bucket_buttons()

    def mark(self, index):
        if not self.files or index >= len(self.buckets):
            return
        path = self.files[self.index]
        if self._dest_dir(path, self.buckets[index]) == path.parent:
            QMessageBox.information(self, "Cílová složka", "Soubor už je v této složce.")
            return
        was_unmarked = path not in self.marks
        self.undo_stack.append((path, self.marks.get(path), self.index))
        self.marks.pop(path, None)
        self.marks[path] = self.buckets[index]["id"]
        self._save_state()
        self._update_counts()
        if was_unmarked and all(p in self.marks for p in self.files):
            self._update_badge()
            self.player.pause()
            self.counts.setText("Zbývá <b>0</b> z " + str(len(self.files)) + " · Připraveno k dokončení")
            QMessageBox.information(self, "Vše označeno", "Všechny položky jsou označené.\n\nKliknutím na Dokončit provedeš přesun souborů.")
            return
        if not self.settings.value("advanceAfterMark", True, type=bool):
            self._update_badge()
            return
        next_index = next((i for i in range(self.index + 1, len(self.files)) if self.files[i] not in self.marks), None)
        if next_index is None:
            next_index = next((i for i in range(self.index) if self.files[i] not in self.marks), None)
        if next_index is not None:
            self.index = next_index
            self.load()
        else:
            self._update_badge()
            self.player.pause()
            self.counts.setText("Zbývá <b>0</b> z " + str(len(self.files)) + " · Připraveno k dokončení")

    def undo(self):
        if not self.undo_stack:
            QMessageBox.information(self, "Zpět", "Žádná akce k vrácení.")
            return
        path, previous, index = self.undo_stack[-1]
        if path not in self.files:
            QMessageBox.warning(self, "Zpět", "Soubor není v aktuálním seznamu.")
            return
        labels = {b["id"]: b["label"] for b in self.buckets}
        current = self.marks.get(path)
        before = labels.get(current, current or "Neoznačeno")
        after = labels.get(previous, previous or "Neoznačeno")
        details = f"Soubor: {path.name}\nUmístění: {path.parent}\nOznačení: {before} → {after}"
        dialog = QMessageBox(self)
        dialog.setWindowTitle("Vrátit poslední akci?")
        dialog.setTextFormat(Qt.PlainText)
        dialog.setText(details + "\n\nVrátit toto označení?")
        dialog.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        dialog.setDefaultButton(QMessageBox.No)
        dialog.setEscapeButton(QMessageBox.No)
        if curator.kind(path) == "video":
            thumbnails = QWidget(dialog)
            strip = QHBoxLayout(thumbnails)
            strip.setContentsMargins(0, 0, 0, 0)
            ffmpeg = shutil.which("ffmpeg")
            ffprobe = shutil.which("ffprobe")
            duration = 0
            if ffmpeg and ffprobe:
                try:
                    duration = float(subprocess.check_output(
                        [ffprobe, "-v", "error", "-show_entries", "format=duration",
                         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
                        timeout=3, stderr=subprocess.DEVNULL).strip())
                except (OSError, ValueError, subprocess.SubprocessError):
                    pass
            for percent in (25, 50, 75):
                column = QVBoxLayout()
                thumb = QLabel("Náhled nedostupný")
                thumb.setAlignment(Qt.AlignCenter)
                thumb.setFixedSize(180, 102)
                if duration > 0:
                    try:
                        data = subprocess.check_output(
                            [ffmpeg, "-nostdin", "-v", "error", "-ss", str(duration * percent / 100),
                             "-i", str(path), "-frames:v", "1", "-vf", "scale=180:102:force_original_aspect_ratio=decrease",
                             "-f", "image2pipe", "-vcodec", "png", "-"],
                            timeout=3, stderr=subprocess.DEVNULL)
                        pix = QPixmap()
                        if pix.loadFromData(data):
                            thumb.setPixmap(pix)
                    except (OSError, subprocess.SubprocessError):
                        pass
                column.addWidget(thumb)
                caption = QLabel(f"{percent} %")
                caption.setAlignment(Qt.AlignCenter)
                column.addWidget(caption)
                strip.addLayout(column)
            grid = dialog.layout()
            grid.addWidget(thumbnails, grid.rowCount(), 0, 1, grid.columnCount())
        preview = dialog.addButton("Otevřít video", QMessageBox.ActionRole)
        while True:
            dialog.exec()
            clicked = dialog.clickedButton()
            if clicked == preview:
                if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.resolve()))):
                    QMessageBox.warning(self, "Nelze otevřít", "Nepodařilo se spustit externí přehrávač.")
                continue
            if clicked != dialog.button(QMessageBox.Yes):
                return
            break
        self.undo_stack.pop()
        index = self.files.index(path)
        if previous is None:
            self.marks.pop(path, None)
        else:
            self.marks[path] = previous
        self.index = index
        self._save_state()
        self._update_counts()
        self.load(autoplay=False)
        QMessageBox.information(self, "Akce vrácena", details + "\n\nSoubor je opět vybraný. Na disku nebyl přesunut.")

    def step(self, delta):
        if not self.files:
            return
        target = self.index + delta
        if 0 <= target < len(self.files):
            self.index = target
            self.load()

    def _set_seek_seconds(self, seconds):
        self.seek_seconds = seconds
        for value, btn in self.seek_buttons.items():
            btn.setChecked(value == seconds)
            btn.setStyleSheet("background: #16438b; color: white;" if value == seconds else "")
        self.settings.setValue("seekSeconds", seconds)
        self.settings.sync()

    def seek(self, delta):
        duration = self.player.duration()
        if duration <= 0:
            return
        target = max(0, min(self.player.position() + delta, duration))
        if target >= duration:
            self.player.pause()
        self.player.setPosition(target)

    def toggle_play(self):
        if self._is_photo():
            return
        if self.player.playbackState() == QMediaPlayer.PlayingState:
            self.player.pause()
            return
        if self.player.mediaStatus() == QMediaPlayer.EndOfMedia or (self.player.duration() > 0 and self.player.position() >= self.player.duration()):
            self.player.setPosition(0)
        self.player.play()

    def _drag_start(self):
        self.dragging = True

    def _drag_end(self):
        self.dragging = False
        self.player.setPosition(self.slider.value())

    def _on_position(self, ms):
        if self._is_photo():
            return
        if not self.dragging:
            self.slider.setValue(ms)
        self.time_label.setText(f"{fmt(ms)} / {fmt(self.player.duration())}")

    def _seek_percent(self, percent):
        if self.files and not self._is_photo() and self.player.duration() > 0:
            self.player.setPosition(self.player.duration() * percent // 100)

    def _on_duration(self, ms):
        if self._is_photo():
            return
        self.slider.setRange(0, max(0, ms))
        if ms > 0:
            self.refresh_thumbnails(ms)
        self.slider.setEnabled(ms > 0)
        self.time_label.setText(f"{fmt(self.player.position())} / {fmt(ms)}")
        self._update_details()

    def _on_state(self, playback):
        self.play_btn.setText("⏸" if playback == QMediaPlayer.PlayingState else "▶")

    def _on_error(self, error, message):
        if not self.files or self._is_photo():
            return
        path = self.files[self.index]
        if self.player.source().toLocalFile() != str(path):
            return
        self.file_label.setText(f"Nelze přehrát {path.name}: {message}")
        if getattr(self, "_error_pending", False):
            return
        self._error_pending = True
        QTimer.singleShot(0, lambda: self._show_playback_error(path, message))

    def _show_playback_error(self, path, message):
        try:
            if not self.files or self.files[self.index] != path:
                return
            self.player.pause()
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Warning)
            box.setWindowTitle("Video nelze přehrát")
            box.setTextFormat(Qt.PlainText)
            box.setText(f"{path.name}\n\n{message}")
            retry = box.addButton("Zkusit znovu", QMessageBox.ActionRole)
            skip = box.addButton("Přeskočit", QMessageBox.ActionRole)
            skip.setEnabled(self.index + 1 < len(self.files))
            external = box.addButton("Externí přehrávač", QMessageBox.ActionRole)
            reveal = box.addButton("Zobrazit soubor ve složce", QMessageBox.ActionRole)
            close = box.addButton("Zavřít", QMessageBox.RejectRole)
            box.setDefaultButton(close)
            box.setEscapeButton(close)
            box.exec()
            chosen = box.clickedButton()
            if chosen == external:
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.resolve())))
            elif chosen == reveal:
                if sys.platform == "win32":
                    subprocess.Popen(["explorer.exe", "/select," + str(path.resolve())])
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", "-R", str(path.resolve())])
                else:
                    try:
                        subprocess.run(["gdbus", "call", "--session", "--dest", "org.freedesktop.FileManager1", "--object-path", "/org/freedesktop/FileManager1", "--method", "org.freedesktop.FileManager1.ShowItems", "[" + repr(path.resolve().as_uri()) + "]", ""], check=True, timeout=3, capture_output=True)
                    except (OSError, subprocess.SubprocessError):
                        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent.resolve())))
        finally:
            self._error_pending = False
        if chosen == retry:
            self.player.setSource(QUrl())
            self.load(autoplay=True)
        elif chosen == skip:
            self.step(1)

    def show_help(self):
        QMessageBox.information(
            self, "Klávesové zkratky", self.hint_label.text().replace(" · ", "\n")
        )

    def _dest_dir(self, path, bucket):
        if bucket["id"].startswith("auto-folder:"):
            return self.folder / bucket["folder"]
        return self.folder / bucket["folder"] / Path(path).relative_to(self.folder).parent

    def _move_jobs(self, jobs):
        plans = curator.plan_moves(jobs)
        moved, errors = curator.move_planned(plans)
        dests = dict(jobs)
        return moved, [(src, dests[src], msg) for src, msg in errors]

    def _confirm_finish(self, plans, unmarked):
        box = QMessageBox(self)
        box.setWindowTitle("Dokončit")
        box.setIcon(QMessageBox.Question)
        box.setText(
            f"Přesunout označené soubory ({len(plans)}) do cílových složek?\n"
            f"Neoznačené soubory ({unmarked}) zůstanou na místě."
        )
        lines = [
            f"{src.relative_to(self.folder)}  →  {target.relative_to(self.folder)}"
            for src, target in plans[:200]
        ]
        if len(plans) > 200:
            lines.append(f"… a dalších {len(plans) - 200}")
        box.setDetailedText("\n".join(lines))
        box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        box.setDefaultButton(QMessageBox.No)
        box.setEscapeButton(QMessageBox.No)
        box.button(QMessageBox.Yes).setText("Přesunout soubory")
        box.button(QMessageBox.No).setText("Zrušit")
        return box.exec() == QMessageBox.Yes

    def finish_menu(self, pos):
        menu = QMenu(self)
        action = menu.addAction("Zrušit třídění")
        action.setEnabled(bool(self.marks))
        if menu.exec(self.finish_btn.mapToGlobal(pos)) == action:
            self.cancel_sorting()

    def cancel_sorting(self):
        if self.folder is None or not self.marks:
            return
        count = len(self.marks)
        answer = QMessageBox.question(
            self, "Zrušit třídění?",
            f"Opravdu zrušit všechna označení v aktuální složce ({count})?\n"
            "Žádné soubory nebudou přesunuty ani smazány.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        self.marks.clear()
        self.undo_stack.clear()
        self._save_state()
        self._update_counts()
        self._update_badge()

    def _check_move_space(self, jobs):
        required = {}
        locations = {}
        try:
            for src, dst in jobs:
                parent = dst.resolve()
                while not parent.exists():
                    parent = parent.parent
                if not parent.is_dir():
                    raise OSError(f"Cíl není složka: {parent}")
                source = src.stat()
                device = parent.stat().st_dev
                if source.st_dev == device:
                    continue
                required[device] = required.get(device, 0) + source.st_size
                locations[device] = parent
            shortages = []
            for device, needed in required.items():
                free = shutil.disk_usage(locations[device]).free
                if free < needed:
                    shortages.append(f"{locations[device]}\nPotřeba: {needed / 1e9:.2f} GB\nVolné: {free / 1e9:.2f} GB\nChybí: {(needed-free) / 1e9:.2f} GB")
            if shortages:
                QMessageBox.warning(self, "Nedostatek místa na disku", "\n\n".join(shortages) + "\n\nŽádný soubor nebyl přesunut.")
                return False
        except OSError as e:
            QMessageBox.warning(self, "Nelze ověřit místo na disku", str(e) + "\n\nŽádný soubor nebyl přesunut.")
            return False
        return True

    def finish(self):
        if not self.files or self.folder is None:
            return
        self._flush_note()
        by_id = {b["id"]: b for b in self.buckets}
        jobs = [
            (p, self._dest_dir(p, by_id[bid]))
            for p in self.files
            if (bid := self.marks.get(p)) in by_id
        ]
        if not jobs:
            QMessageBox.information(self, "Nic není označeno", "Nejprve označ alespoň jednu položku.")
            return
        plans = curator.plan_moves(jobs)
        if not self._confirm_finish(plans, len(self.files) - len(jobs)):
            return

        if not self._check_move_space(jobs):
            return

        reviewed_folder = self.folder
        self.player.stop()
        self.player.setSource(QUrl())  # release file handle on Windows before moving

        try:
            moved, errors = self._move_jobs(jobs)
            if errors:
                wait(700)  # shortcut: ffmpeg releases the last file handle late, one retry is enough
                retry, errors = self._move_jobs([(p, d) for p, d, _ in errors])
                moved += retry
            note_errors = []
            for src, target in moved:
                try:
                    state.move_note(src, target)
                except OSError as e:
                    note_errors.append((src, str(e)))
            for src, _ in jobs:
                if not src.exists():
                    self.marks.pop(src, None)
                    self.notes.pop(src, None)
            self.undo_stack = []
            self._save_state()
            self._rescan()
        except OSError as e:
            QMessageBox.critical(self, "Chyba složky", f"Třídění se nepodařilo dokončit:\n{e}")
            return

        summary = f"Počet přesunutých souborů: {len(moved)}."
        if errors:
            summary += "\n\nNepřesunuté soubory (označení zachováno – stiskni znovu F):\n" + "\n".join(
                f"{Path(p).name}: {msg}" for p, _, msg in errors[:10]
            )
            if len(errors) > 10:
                summary += f"\n… a dalších {len(errors) - 10}"
        if note_errors:
            summary += "\n\nSoubory s poznámkami, které se nepodařilo přesunout:\n" + "\n".join(
                f"{Path(p).name}: {msg}" for p, msg in note_errors[:10]
            )
        self._show_finish_summary(summary, reviewed_folder)

    def _show_finish_summary(self, summary, reviewed_folder):
        dialog = QDialog(self)
        dialog.setObjectName("finishSummary")
        dialog.setWindowTitle("Dokončeno")
        dialog.setMinimumWidth(360)
        layout = QVBoxLayout(dialog)

        message_row = QHBoxLayout()
        icon = QLabel()
        icon.setPixmap(dialog.style().standardIcon(QStyle.SP_MessageBoxInformation).pixmap(32, 32))
        message_row.addWidget(icon, 0, Qt.AlignTop)
        message = QLabel(summary)
        message.setTextFormat(Qt.PlainText)
        message.setWordWrap(True)
        message_row.addWidget(message, 1)
        layout.addLayout(message_row)

        buttons = QHBoxLayout()
        buttons.addStretch()
        ok = QPushButton("OK")
        open_folder = QPushButton("Otevřít složku")
        ok.setDefault(True)
        open_folder.setAutoDefault(False)
        ok.clicked.connect(dialog.accept)
        open_folder.clicked.connect(lambda: dialog.done(2))
        buttons.addWidget(ok)
        buttons.addWidget(open_folder)
        layout.addLayout(buttons)
        ok.setFocus()

        if dialog.exec() == 2:
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(reviewed_folder.resolve()))):
                QMessageBox.warning(self, "Nelze otevřít složku", str(reviewed_folder))

    def open_bucket(self, index):
        if self.folder is None:
            return
        target = self.folder / self.buckets[index]["folder"]
        if not target.is_dir():
            if QMessageBox.question(self, "Cílová složka", "Složka zatím neexistuje. Vytvořit?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                return
            try:
                target.mkdir(parents=True, exist_ok=True)
            except OSError as e:
                QMessageBox.warning(self, "Nelze vytvořit složku", str(e))
                return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(target.resolve())))

    def available_playback_rates(self):
        fps = 0.0
        if self.files and not self._is_photo():
            try:
                fps = float(self.player.metaData().value(QMediaMetaData.Key.VideoFrameRate) or 0)
            except (TypeError, ValueError):
                pass
        rates = [1.0, 1.5, 2.0, 4.0]
        if fps >= 59.9:
            rates.insert(0, 0.5)
        if fps >= 119.8:
            rates.insert(0, 0.25)
        return rates

    def apply_playback_rate(self):
        preferred = self.settings.value("playbackRate", 1.0, type=float)
        rates = self.available_playback_rates()
        actual = preferred if preferred in rates else min(rates)
        self.player.setPlaybackRate(actual)

    def show_gallery(self):
        if not self.files:
            return
        self.player.pause()
        dialog = QDialog(self)
        dialog.setWindowTitle("Galerie")
        dialog.resize(1000, 700)
        dialog.setStyleSheet("QDialog {background:#141b29;} QListWidget {background:#0b0f16;color:#e7ecf5;} QListWidget::item:selected {background:#16438b;color:white;}")
        layout = QVBoxLayout(dialog)
        filter_combo = QComboBox()
        filter_combo.addItems(["Všechna", "Označená", "Neoznačená"])
        filter_combo.setStyleSheet("QComboBox, QComboBox QAbstractItemView {background:#263348;color:#ffffff;padding:5px;}")
        filter_row = QHBoxLayout()
        filter_row.addWidget(filter_combo)
        filter_row.addStretch(1)
        layout.addLayout(filter_row)
        gallery = QListWidget()
        gallery.setViewMode(QListView.IconMode)
        gallery.setResizeMode(QListView.Adjust)
        gallery.setMovement(QListView.Static)
        gallery.setIconSize(QSize(160, 90))
        gallery.setGridSize(QSize(190, 155))
        gallery.setWordWrap(True)
        layout.addWidget(gallery)
        # Marks retain insertion order in the saved JSON sidecar.
        order = {path: i for i, path in enumerate(self.marks)}
        paths = sorted(self.files, key=lambda path: order.get(path, -1), reverse=True)
        bucket_info = {b["id"]: (b["label"], self._bucket_color(b)) for b in self.buckets}
        def refresh_item(i):
            item = gallery.item(i)
            path = paths[i]
            info = bucket_info.get(self.marks.get(path))
            item.setText((f"✓ {info[0]}\n" if info else "") + path.name)
            item.setForeground(QColor(info[1] if info else "#e7ecf5"))
            color = QColor(info[1]) if info else QColor(0, 0, 0, 0)
            if info:
                color.setAlpha(45)
            item.setBackground(color)
        for i, path in enumerate(paths):
            gallery.addItem(QListWidgetItem(path.name))
            refresh_item(i)
        gallery.setCurrentRow(paths.index(self.files[self.index]))
        gallery.scrollToTop()
        gallery.itemDoubleClicked.connect(lambda _: dialog.accept())
        buttons = QDialogButtonBox(QDialogButtonBox.Open | QDialogButtonBox.Close)
        buttons.button(QDialogButtonBox.Open).setText("Otevřít video")
        buttons.button(QDialogButtonBox.Close).setText("Zavřít")
        unmark = buttons.addButton("Zrušit označení", QDialogButtonBox.ActionRole)
        def update_unmark():
            i = gallery.currentRow()
            unmark.setEnabled(i >= 0 and not gallery.item(i).isHidden() and paths[i] in self.marks)
            buttons.button(QDialogButtonBox.Open).setEnabled(i >= 0 and not gallery.item(i).isHidden())
        def apply_filter():
            mode = filter_combo.currentIndex()
            for i, path in enumerate(paths):
                marked = path in self.marks
                gallery.item(i).setHidden((mode == 1 and not marked) or (mode == 2 and marked))
            current = gallery.currentRow()
            if current < 0 or gallery.item(current).isHidden():
                gallery.setCurrentRow(next((i for i in range(len(paths)) if not gallery.item(i).isHidden()), -1))
            update_unmark()
            gallery.scrollToTop()
        filter_combo.currentIndexChanged.connect(lambda _: apply_filter())
        def unmark_current():
            i = gallery.currentRow()
            if i < 0 or paths[i] not in self.marks:
                return
            path = paths[i]
            self.undo_stack.append((path, self.marks.pop(path), self.files.index(path)))
            self._save_state()
            self._update_counts()
            self._update_badge()
            refresh_item(i)
            apply_filter()
        unmark.clicked.connect(unmark_current)
        gallery.currentRowChanged.connect(lambda _: update_unmark())
        gallery.setContextMenuPolicy(Qt.CustomContextMenu)
        def gallery_menu(pos):
            item = gallery.itemAt(pos)
            if item is None:
                return
            gallery.setCurrentItem(item)
            if paths[gallery.currentRow()] not in self.marks:
                return
            menu = QMenu(gallery)
            action = menu.addAction("Zrušit označení")
            if menu.exec(gallery.viewport().mapToGlobal(pos)) == action:
                unmark_current()
        gallery.customContextMenuRequested.connect(gallery_menu)
        update_unmark()
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        ffmpeg, probe = shutil.which("ffmpeg"), shutil.which("ffprobe")
        queue = iter(range(len(paths)))
        process = QProcess(dialog)
        cache = getattr(self, "gallery_cache", {})
        self.gallery_cache = cache
        active = {}
        def next_item():
            if not dialog.isVisible():
                return
            for i in queue:
                path = paths[i]
                try:
                    stat = path.stat()
                    key = (str(path), stat.st_mtime_ns, stat.st_size)
                except OSError:
                    continue
                if key in cache:
                    gallery.item(i).setIcon(cache[key])
                    continue
                if curator.kind(path) != "video" or not ffmpeg or not probe:
                    continue
                active.update(i=i, key=key, path=path, phase="probe")
                process.start(probe, ["-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(path)])
                return
        def finished(*args):
            data = bytes(process.readAllStandardOutput())
            if not dialog.isVisible():
                return
            if active.get("phase") == "probe":
                try:
                    duration = float(data.strip())
                except ValueError:
                    next_item()
                    return
                active["phase"] = "image"
                process.start(ffmpeg, ["-nostdin","-v","error","-ss",str(duration*0.2),"-i",str(active["path"]),"-frames:v","1","-vf","scale=160:90:force_original_aspect_ratio=decrease","-f","image2pipe","-vcodec","png","-"])
                return
            pix = QPixmap()
            if pix.loadFromData(data):
                icon = QIcon(pix)
                cache[active["key"]] = icon
                gallery.item(active["i"]).setIcon(icon)
            next_item()
        process.finished.connect(finished)
        process.errorOccurred.connect(lambda _: QTimer.singleShot(0, next_item))
        QTimer.singleShot(0, next_item)
        result = dialog.exec()
        process.blockSignals(True)
        if process.state() != QProcess.NotRunning:
            process.kill()
            process.waitForFinished(1000)
        if result == QDialog.Accepted and gallery.currentRow() >= 0 and not gallery.currentItem().isHidden():
            self.index = self.files.index(paths[gallery.currentRow()])
            self.load(autoplay=False)
        dialog.deleteLater()

    def show_todo(self, parent):
        dialog = QDialog(parent)
        dialog.setWindowTitle("Plán úprav")
        dialog.resize(720, 480)
        layout = QVBoxLayout(dialog)
        notes = QPlainTextEdit()
        notes.setReadOnly(True)
        notes.setStyleSheet("background:#0b0f16;color:#e7ecf5;")
        try:
            content = (Path(__file__).resolve().parent / "TODO.md").read_text(encoding="utf-8")
            notes.setPlainText(content.replace("- [ ]", "☐").replace("- [x]", "✓"))
        except OSError as exc:
            notes.setPlainText("Plán úprav nelze načíst: " + str(exc))
        layout.addWidget(notes)
        close = QPushButton("Zavřít")
        close.clicked.connect(dialog.accept)
        layout.addWidget(close, 0, Qt.AlignRight)
        dialog.exec()

    def show_settings(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Nastavení")
        dialog.setStyleSheet("""
            QDialog { background: #141b29; color: #e7ecf5; }
            QLabel, QCheckBox { color: #e7ecf5; }
            QCheckBox { spacing:10px; padding:4px 0; }
            QCheckBox::indicator { width:20px; height:20px; border:2px solid #aab6c8; border-radius:4px; background:#0b0f16; }
            QCheckBox::indicator:checked { background:#60a5fa; border:2px solid #dbeafe; }
            QCheckBox::indicator:unchecked:hover { border-color:#ffffff; }
            QPushButton { background: #263348; color: #ffffff; border: 1px solid #53627a; border-radius: 6px; padding: 7px 12px; }
            QPushButton:hover { background: #394b65; }
        """)
        dialog.setMinimumWidth(440)
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Rychlost přehrávání"))
        speed = styled_combo()
        speed.setMinimumHeight(36)
        speed.view().setStyleSheet("QListView { background:#192232; border:none; outline:0; } QListView::item { padding:0 10px; color:#f1f5f9; } QListView::item:selected { background:#16438b; color:white; } QListView::item:hover { background:#34445c; }")
        for rate in self.available_playback_rates():
            speed.addItem(f"{rate:g}×", rate)
        speed.setCurrentIndex(max(0, speed.findData(self.player.playbackRate())))
        for row in range(speed.count()):
            speed.setItemData(row, QSize(150, 34), Qt.SizeHintRole)
        layout.addWidget(speed)
        layout.addWidget(QLabel("0,5× od 60 FPS; 0,25× od 120 FPS.\nU pomalejších videí se rychlost automaticky upraví.".replace("\\n", "\n")))
        thumbs = QCheckBox("Zobrazovat klikací miniatury pod časovou osou (po 10 %)")
        thumbs.setChecked(self.settings.value("timelineThumbnails", False, type=bool))
        layout.addWidget(thumbs)
        advance = QCheckBox("Po označení přejít na další video")
        advance.setChecked(self.settings.value("advanceAfterMark", True, type=bool))
        layout.addWidget(advance)
        autoplay = QCheckBox("Automaticky přehrávat další video")
        autoplay.setChecked(self.autoplay_cb.isChecked())
        layout.addWidget(autoplay)
        layout.addWidget(QLabel("Lišta ve fullscreenu – doba zobrazení"))
        fs_delay = styled_combo()
        fs_delay.setMinimumHeight(36)
        fs_delay.view().setStyleSheet("QListView { background:#192232; border:none; outline:0; } QListView::item { padding:0 10px; color:#f1f5f9; } QListView::item:selected { background:#16438b; color:white; } QListView::item:hover { background:#34445c; }")
        fs_delay.setObjectName("fullscreenHideDelay")
        for seconds in (0.2, 0.5, 1.0, 2.0, 3.0):
            fs_delay.addItem(f"{seconds:g} s".replace(".", ","), seconds)
        fs_delay.addItem("Vždy", -1.0)
        for row in range(fs_delay.count()):
            fs_delay.setItemData(row, QSize(150, 34), Qt.SizeHintRole)
        if self.settings.value("fullscreenAutoHide", True, type=bool):
            delay = self.settings.value("fullscreenHideDelay", 1.0, type=float)
            index = fs_delay.findData(delay)
            fs_delay.setCurrentIndex(index if index >= 0 else fs_delay.findData(1.0))
        else:
            fs_delay.setCurrentIndex(fs_delay.findData(-1.0))
        layout.addWidget(fs_delay)
        todo_btn = QPushButton("Plán úprav (TODO)")
        todo_btn.clicked.connect(lambda: self.show_todo(dialog))
        tools_row = QHBoxLayout()
        tools_row.addWidget(todo_btn)
        help_btn = QPushButton("Klávesové zkratky (?)")
        help_btn.clicked.connect(self.show_help)
        tools_row.addWidget(help_btn)
        tools_row.addStretch(1)
        layout.addLayout(tools_row)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() != QDialog.Accepted:
            return
        delay = fs_delay.currentData()
        self.settings.setValue("fullscreenAutoHide", delay != -1.0)
        if delay != -1.0:
            self.settings.setValue("fullscreenHideDelay", delay)
        self.settings.setValue("playbackRate", speed.currentData())
        self.apply_playback_rate()
        self.settings.setValue("timelineThumbnails", thumbs.isChecked())
        self.settings.setValue("advanceAfterMark", advance.isChecked())
        self.autoplay_cb.setChecked(autoplay.isChecked())
        self.settings.sync()
        self.clear_thumbnails()
        self.refresh_thumbnails(self.player.duration())

    def clear_thumbnails(self):
        self.thumbnail_key = None
        for process in self.thumbnail_processes:
            process.kill()
            process.deleteLater()
        self.thumbnail_processes.clear()
        while self.thumbnail_layout.count():
            widget = self.thumbnail_layout.takeAt(0).widget()
            if widget:
                widget.deleteLater()
        self.thumbnail_bar.hide()

    def refresh_thumbnails(self, duration):
        if not self.settings.value("timelineThumbnails", False, type=bool) or not self.files or self._is_photo() or duration <= 0:
            return
        path = self.files[self.index]
        key = (path, duration)
        if self.thumbnail_key == key:
            return
        self.clear_thumbnails()
        self.thumbnail_key = key
        self.thumbnail_bar.show()
        ffmpeg = shutil.which("ffmpeg")
        for percent in range(10, 100, 10):
            btn = QPushButton(f"{percent} %")
            btn.setFocusPolicy(Qt.NoFocus)
            btn.setToolTip(f"Přejít na {percent} % videa")
            btn.clicked.connect(lambda _, p=percent: self.player.setPosition(int(self.player.duration() * p / 100)))
            self.thumbnail_layout.addWidget(btn, 1)
            if ffmpeg:
                process = QProcess(self)
                self.thumbnail_processes.append(process)
                process.finished.connect(lambda *_args, p=process, b=btn, k=key: self.thumbnail_ready(p, b, k))
                process.start(ffmpeg, ["-nostdin", "-v", "error", "-ss", str(duration * percent / 100000), "-i", str(path), "-frames:v", "1", "-vf", "scale=100:56:force_original_aspect_ratio=decrease", "-f", "image2pipe", "-vcodec", "png", "-"])

    def thumbnail_ready(self, process, button, key):
        if key != self.thumbnail_key or process not in self.thumbnail_processes:
            return
        pix = QPixmap()
        if pix.loadFromData(bytes(process.readAllStandardOutput())):
            button.setIcon(QIcon(pix))
            button.setIconSize(pix.size())
            button.setText("")
        self.thumbnail_processes.remove(process)
        process.deleteLater()

    def _layout_bucket_buttons(self):
        if not hasattr(self, "bucket_buttons"):
            return
        buttons = self.bucket_buttons
        widths = [b.sizeHint().width() for b in buttons]
        gap = 6
        available = max(1, self.bucket_scroll.viewport().width())
        split = len(buttons)
        fixed_split = getattr(self, "_bucket_drag_split", None)
        if fixed_split is not None:
            split = min(len(buttons), max(1, fixed_split))
        elif sum(widths) + gap * max(0, len(widths)-1) > available and len(buttons) > 1:
            split = min(range(1, len(buttons)), key=lambda n: max(sum(widths[:n])+gap*(n-1), sum(widths[n:])+gap*(len(widths)-n-1)))
        needed = max(sum(widths[:split])+gap*max(0,split-1), sum(widths[split:])+gap*max(0,len(widths)-split-1))
        self.bucket_panel.setMinimumWidth(needed)
        extra = self.bucket_scroll.horizontalScrollBar().sizeHint().height() if needed > available else 0
        self.bucket_scroll.setFixedHeight((102 if split < len(buttons) else 48) + extra + 4)
        for row, group in enumerate((buttons[:split], buttons[split:])):
            x = 0
            for button in group:
                if button.parentWidget() is not self.bucket_panel:
                    button.setParent(self.bucket_panel)
                width = button.sizeHint().width()
                button.setGeometry(x, row * 54, width, 48)
                if button.isHidden():
                    button.show()
                x += width + gap

    def _bucket_color(self, bucket):
        scope = str(self.folder) if self.folder is not None else 'default'
        key = 'bucketColors/' + scope + '/' + bucket['id']
        color = self.settings.value(key, '', type=str)
        if color not in BUCKET_COLORS:
            color = BUCKET_COLORS[self.buckets.index(bucket) % len(BUCKET_COLORS)]
            self.settings.setValue(key, color)
        return color

    def _preview_bucket_at(self, source, point):
        buttons = self.bucket_buttons
        if source not in buttons:
            return
        if self._bucket_drag_last == point:
            return
        self._bucket_drag_last = point
        # Keep a real empty slot, and only cross the midpoint of another button.
        # Ignore the hidden dragged button itself when choosing the insertion index.
        rows = {}
        for button in buttons:
            rows.setdefault(button.geometry().center().y(), []).append(button)
        if not rows:
            return
        row = rows[min(rows, key=lambda y: abs(y - point.y()))]
        if source in row and source.geometry().contains(point):
            return
        remaining = [b for b in buttons if b is not source]
        neighbours = [b for b in row if b is not source]
        if not neighbours:
            return
        target = next((b for b in neighbours if point.x() < b.geometry().center().x()), None)
        index = remaining.index(target) if target is not None else remaining.index(neighbours[-1]) + 1
        if index == buttons.index(source):
            return
        remaining.insert(index, source)
        self.bucket_buttons = remaining
        self._layout_bucket_buttons()

    def _commit_bucket_preview(self):
        by_id = {b["id"]: b for b in self.buckets}
        for bucket in self.buckets:
            self._bucket_color(bucket)
        self.buckets = [by_id[button.bucket_id] for button in self.bucket_buttons]
        self.decision_note.setText('  ·  '.join(f"{b['label']} → {b['folder']}/" for b in self.buckets))
        self._update_counts()
        self._update_badge()
        self._save_state()

    def _reorder_buckets(self, source, target):
        if source == target:
            return
        ids = [b["id"] for b in self.buckets]
        if source not in ids or target not in ids:
            return
        for bucket in self.buckets:
            self._bucket_color(bucket)
        a, b = ids.index(source), ids.index(target)
        self.buckets.insert(b, self.buckets.pop(a))
        self._build_bucket_buttons()
        self._update_counts()
        self._update_badge()
        self._save_state()

    def _build_bucket_buttons(self):
        while self.decision_actions.count():
            item = self.decision_actions.takeAt(0)
            line = item.layout()
            if line is not None:
                while line.count():
                    line.takeAt(0)
                line.deleteLater()
        for widget in self.bucket_buttons:
            widget.hide()
            widget.deleteLater()
        self.bucket_buttons = []
        for i, bucket in enumerate(self.buckets):
            color = self._bucket_color(bucket)
            key = "W" if i == 0 else "S" if i == 1 else str(i + 1)
            btn = BucketButton(self, bucket["id"], bucket["label"])
            btn.setFocusPolicy(Qt.NoFocus)
            btn.setMinimumHeight(48)
            btn.setStyleSheet(
                f"background:{color}; border:1px solid {color}; color:#ffffff;"
                "font-size:14px; font-weight:700; padding:12px 22px; border-radius:10px;"
            )
            btn.setToolTip("")
            btn.clicked.connect(lambda _=False, bid=bucket['id']: self.mark(next(i for i, b in enumerate(self.buckets) if b['id'] == bid)))
            btn.setContextMenuPolicy(Qt.CustomContextMenu)
            btn.customContextMenuRequested.connect(lambda _, bid=bucket['id']: self.open_bucket(next(i for i, b in enumerate(self.buckets) if b['id'] == bid)))
            self.bucket_buttons.append(btn)
        self._layout_bucket_buttons()
        self.decision_note.setText(
            "  ·  ".join(f"{b['label']} → {b['folder']}/" for b in self.buckets)
        )

    def _parse_buckets(self, rows):
        if sum(not (r[0] or "").startswith("auto-folder:") for r in rows) > 9:
            raise ValueError("Nejvýše 9 ručně přidaných kategorií.")
        buckets, ids, folders = [], set(), set()
        for r, (bucket_id, label, folder) in enumerate(rows):
            label, folder = label.strip(), folder.strip()
            if not label or not folder:
                raise ValueError("Každá kategorie musí mít název a složku.")
            if any(c in folder for c in "/\\") or folder in (".", ".."):
                raise ValueError(f"Názvy složek nesmí obsahovat lomítka: {folder}")
            if folder in folders:
                raise ValueError(f"Složka je použita dvakrát: {folder}")
            bucket_id = (
                bucket_id
                or re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")
                or f"bucket{r + 1}"
            )
            if bucket_id in ids:
                bucket_id = f"{bucket_id}-{r + 1}"
            ids.add(bucket_id)
            folders.add(folder)
            buckets.append({"id": bucket_id, "label": label, "folder": folder})
        if not buckets:
            raise ValueError("Ponech alespoň jednu kategorii.")
        return buckets, folders

    def edit_buckets(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Složky")
        dlg.resize(650, 380)
        table = QTableWidget(0, 2, dlg)
        table.setHorizontalHeaderLabels(["Název", "Složka"])
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        for b in self.buckets:
            row = table.rowCount()
            table.insertRow(row)
            label = QTableWidgetItem(b["label"])
            label.setData(Qt.UserRole, b["id"])
            table.setItem(row, 0, label)
            table.setItem(row, 1, QTableWidgetItem(b["folder"]))

        add_btn = QPushButton("Přidat")
        del_btn = QPushButton("Odebrat")

        def add_row():
            row = table.rowCount()
            table.insertRow(row)
            table.setItem(row, 0, QTableWidgetItem("Nová"))
            table.setItem(row, 1, QTableWidgetItem(f"bucket{row + 1}"))

        def del_row():
            row = table.currentRow()
            if row < 0:
                return
            bucket_id = table.item(row, 0).data(Qt.UserRole)
            if bucket_id and bucket_id in self.marks.values():
                box = QMessageBox(dlg)
                box.setIcon(QMessageBox.Warning)
                box.setWindowTitle("Kategorie se používá")
                box.setText("Před odebráním kategorie zruš její označení souborů nebo je přesuň.")
                clear = box.addButton("Smazat všechna označení", QMessageBox.ActionRole)
                close = box.addButton("Zavřít", QMessageBox.RejectRole)
                box.setDefaultButton(close)
                box.setEscapeButton(close)
                box.exec()
                if box.clickedButton() != clear:
                    return
                self.cancel_sorting()
                if bucket_id in self.marks.values():
                    return
            table.removeRow(row)

        add_btn.clicked.connect(add_row)
        del_btn.clicked.connect(del_row)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        layout = QVBoxLayout(dlg)
        layout.addWidget(table)
        row_layout = QHBoxLayout()
        row_layout.addWidget(add_btn)
        row_layout.addWidget(del_btn)
        row_layout.addStretch(1)
        layout.addLayout(row_layout)
        layout.addWidget(QLabel("Rychlé přidání"))
        quick = QHBoxLayout()
        def add_preset(name):
            if table.rowCount() >= 9:
                QMessageBox.information(dlg, "Kategorie", "Nejvýše 9 kategorií.")
                return
            for row in range(table.rowCount()):
                if table.item(row, 1).text().casefold() == name.casefold():
                    table.selectRow(row)
                    return
            row = table.rowCount()
            table.insertRow(row)
            table.setItem(row, 0, QTableWidgetItem(name))
            table.setItem(row, 1, QTableWidgetItem(name))
            table.selectRow(row)
        for name in ("Třídit", "Handjob", "Ruined", "Neruined", "Jiné"):
            preset = QPushButton("+ " + name)
            preset.clicked.connect(lambda _, n=name: add_preset(n))
            quick.addWidget(preset)
        layout.addLayout(quick)
        layout.addWidget(buttons)
        if dlg.exec() != QDialog.Accepted:
            return

        rows = [
            (table.item(r, 0).data(Qt.UserRole), table.item(r, 0).text(), table.item(r, 1).text())
            for r in range(table.rowCount())
        ]
        try:
            buckets, folders = self._parse_buckets(rows)
        except ValueError as e:
            QMessageBox.warning(self, "Neplatná kategorie", str(e))
            return

        self.ignored = sorted(({b["folder"] for b in self.buckets} - folders) | set(self.ignored))
        self.buckets = buckets
        self._build_bucket_buttons()
        self._update_counts()
        if self.files:
            self._update_badge()
        self._save_state()

    def export_csv(self):
        if not self.files or self.folder is None:
            return
        by_id = {b["id"]: b for b in self.buckets}
        rows = []
        for path in self.files:
            bucket = by_id.get(self.marks.get(path))
            dest = self._dest_dir(path, bucket) / path.name if bucket else ""
            try:
                stamp = datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds")
            except OSError:
                stamp = ""
            rows.append(
                (
                    path.relative_to(self.folder).as_posix(),
                    bucket["label"] if bucket else "",
                    str(dest),
                    stamp,
                    self.notes.get(path, ""),
                )
            )
        target, _ = QFileDialog.getSaveFileName(
            self,
            "Export třídění",
            str(self.folder / "vidcurator-decisions.csv"),
            "CSV (*.csv)",
        )
        if not target:
            return
        try:
            curator.export_csv(target, rows)
        except OSError as e:
            QMessageBox.critical(self, "Export se nezdařil", str(e))
            return
        QMessageBox.information(self, "Exportováno", f"Počet exportovaných řádků: {len(rows)}. Soubor: {target}")


def main():
    app = QApplication(sys.argv)
    translator = QTranslator(app)
    if translator.load("qtbase_cs", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        app.installTranslator(translator)
    window = VidCurator()
    geometry = window.settings.value("windowGeometry")
    if geometry is not None:
        window.restoreGeometry(geometry)
    for widget in window.findChildren(QWidget):
        widget.setAcceptDrops(True)
    app.installEventFilter(window)
    window.show()
    recent = window.settings.value("recentFolders", [], type=list)
    if recent and Path(recent[0]).is_dir():
        QTimer.singleShot(0, lambda: window.open_path(Path(recent[0])))
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

