"""
futuristic_ui.py — JANU AI Desktop UI (Futuristic Theme)
Features a dark aesthetic, animated 4-point sparkling star avatar,
glassmorphic floating input capsule, quick suggestion chips, and futuristic glowing indicators.
"""

import sys
import os
import threading
import math
import random
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QScrollArea, QLabel, QFrame, QSizePolicy,
    QSystemTrayIcon, QMenu, QAction, QLineEdit, QGraphicsDropShadowEffect
)
from PyQt5.QtCore import Qt, QTimer, QSize, pyqtSignal, QObject, QPointF
from PyQt5.QtGui import (
    QFont, QColor, QPalette, QIcon, QPixmap, QPainter, QBrush, QPen,
    QLinearGradient, QRadialGradient, QPainterPath
)

# ------------------------------------------------------------------ #
#  Design System & Palette                                           #
# ------------------------------------------------------------------ #

FONT_PRIMARY = "Segoe UI"
FONT_BOLD = "Segoe UI Semibold"

COLOR_BG_DARK       = QColor("#0E0E11")  # Deep Space Dark
COLOR_SURFACE_DARK  = QColor("#1E1F24")  # Card Surface
COLOR_SURFACE_HOVER = QColor("#2A2B32")
COLOR_BORDER        = QColor("#33353D")
COLOR_TEXT_MAIN     = QColor("#E3E3E3")
COLOR_TEXT_MUTED    = QColor("#9AA0A6")

# Vibrant Gradients
COLOR_GLOW_BLUE   = QColor("#4285F4")
COLOR_GLOW_PURPLE = QColor("#9B51E0")
COLOR_GLOW_CYAN   = QColor("#00E5FF")
COLOR_GLOW_PINK   = QColor("#E8710A")

COLOR_USER_BUBBLE   = QColor("#282A36")
COLOR_JANU_BUBBLE   = QColor("#18191D")


# ------------------------------------------------------------------ #
#  Signal Bridge                                                     #
# ------------------------------------------------------------------ #

class Signals(QObject):
    add_message   = pyqtSignal(str, str)
    set_status    = pyqtSignal(str)
    set_listening = pyqtSignal(bool)


# ------------------------------------------------------------------ #
#  Animated ✦ Star Avatar Widget                                     #
# ------------------------------------------------------------------ #

class JanuStarAvatar(QWidget):
    """Animated 4-point sparkling star logo."""

    def __init__(self, size: int = 40):
        super().__init__()
        self.setFixedSize(size, size)
        self._angle = 0.0
        self._pulse = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(30)  # ~33 FPS

    def _animate(self):
        self._angle = (self._angle + 2.5) % 360
        self._pulse = (math.sin(math.radians(self._angle * 2)) + 1.0) / 2.0  # 0..1
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w, h = self.width(), self.height()
        cx, cy = w / 2.0, h / 2.0
        r = min(w, h) / 2.0 - 2.0

        # Outer Radial Aura Glow
        glow_r = r * (0.85 + 0.15 * self._pulse)
        radial = QRadialGradient(cx, cy, glow_r)
        radial.setColorAt(0.0, QColor(66, 133, 244, 140))
        radial.setColorAt(0.5, QColor(155, 81, 224, 80))
        radial.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.setBrush(QBrush(radial))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(cx, cy), glow_r, glow_r)

        # Draw 4-point Star Path
        star_path = QPainterPath()
        star_r = r * 0.75
        inner_r = star_r * 0.22

        for i in range(8):
            angle_rad = math.radians(i * 45 - 90)
            cur_r = star_r if i % 2 == 0 else inner_r
            x = cx + cur_r * math.cos(angle_rad)
            y = cy + cur_r * math.sin(angle_rad)
            if i == 0:
                star_path.moveTo(x, y)
            else:
                star_path.lineTo(x, y)
        star_path.closeSubpath()

        # Multi-color Linear Gradient
        grad = QLinearGradient(cx - star_r, cy - star_r, cx + star_r, cy + star_r)
        grad.setColorAt(0.0, COLOR_GLOW_CYAN)
        grad.setColorAt(0.4, COLOR_GLOW_BLUE)
        grad.setColorAt(0.8, COLOR_GLOW_PURPLE)
        grad.setColorAt(1.0, COLOR_GLOW_PINK)

        painter.setBrush(QBrush(grad))
        painter.setPen(Qt.NoPen)
        painter.drawPath(star_path)


# ------------------------------------------------------------------ #
#  Chat Bubble Widget                                                #
# ------------------------------------------------------------------ #

class ChatBubble(QFrame):
    def __init__(self, text: str, role: str):
        super().__init__()
        is_user = (role == "user")

        outer = QHBoxLayout(self)
        outer.setContentsMargins(16, 6, 16, 6)
        outer.setSpacing(12)

        if not is_user:
            avatar = JanuStarAvatar(size=36)
            outer.addWidget(avatar, alignment=Qt.AlignTop)

        # Content container
        content_box = QVBoxLayout()
        content_box.setSpacing(4)

        if not is_user:
            sender_name = QLabel("JANU ✦")
            sender_name.setFont(QFont(FONT_BOLD, 10))
            sender_name.setStyleSheet("color: #4285F4; font-weight: bold;")
            content_box.addWidget(sender_name)

        label = QLabel()
        label.setWordWrap(True)
        label.setTextFormat(Qt.RichText)
        label.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.LinksAccessibleByMouse)

        # Format message content with clean HTML spacing
        formatted_html = text.replace("\n", "<br>")
        label.setText(formatted_html)
        label.setFont(QFont(FONT_PRIMARY, 11))
        label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        label.setMaximumWidth(590)

        if is_user:
            label.setStyleSheet(f"""
                QLabel {{
                    background-color: {COLOR_USER_BUBBLE.name()};
                    color: {COLOR_TEXT_MAIN.name()};
                    border-radius: 18px;
                    border-top-right-radius: 4px;
                    padding: 12px 18px;
                    border: 1px solid #3E4252;
                }}
            """)
            outer.addStretch()
            outer.addWidget(label)
        else:
            label.setStyleSheet(f"""
                QLabel {{
                    background-color: {COLOR_JANU_BUBBLE.name()};
                    color: {COLOR_TEXT_MAIN.name()};
                    border-radius: 18px;
                    border-top-left-radius: 4px;
                    padding: 12px 18px;
                    border: 1px solid {COLOR_BORDER.name()};
                }}
            """)
            content_box.addWidget(label)
            outer.addLayout(content_box)
            outer.addStretch()


# ------------------------------------------------------------------ #
#  Quick Action Suggestion Chips                                     #
# ------------------------------------------------------------------ #

class SuggestionChip(QPushButton):
    def __init__(self, icon_str: str, label_str: str, click_cb):
        super().__init__(f"{icon_str}  {label_str}")
        self.click_cb = click_cb
        self.setFont(QFont(FONT_PRIMARY, 10))
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLOR_SURFACE_DARK.name()};
                color: {COLOR_TEXT_MAIN.name()};
                border: 1px solid {COLOR_BORDER.name()};
                border-radius: 16px;
                padding: 8px 16px;
            }}
            QPushButton:hover {{
                background-color: {COLOR_SURFACE_HOVER.name()};
                border: 1px solid {COLOR_GLOW_BLUE.name()};
                color: #FFFFFF;
            }}
        """)
        self.clicked.connect(lambda: self.click_cb(label_str))


# ------------------------------------------------------------------ #
#  Main Window — Futuristic UI Layout                                #
# ------------------------------------------------------------------ #

class JanuWindow(QMainWindow):
    def __init__(self, signals: Signals, on_mic_toggle, on_text_send):
        super().__init__()
        self.signals = signals
        self.on_mic_toggle = on_mic_toggle
        self.on_text_send  = on_text_send
        self._mic_active   = False

        self._setup_window()
        self._setup_ui()
        self._connect_signals()
        self._setup_tray()
        self._add_welcome_banner()

    def _setup_window(self):
        self.setWindowTitle("JANU AI /// Futuristic Assistant")
        self.setMinimumSize(780, 800)
        self.resize(840, 900)

        self.setStyleSheet(f"""
            QMainWindow, QWidget {{
                background-color: {COLOR_BG_DARK.name()};
                color: {COLOR_TEXT_MAIN.name()};
                font-family: "{FONT_PRIMARY}", sans-serif;
            }}
            QScrollArea {{ border: none; background: transparent; }}
            QScrollBar:vertical {{
                background: transparent; width: 6px; margin: 0;
            }}
            QScrollBar::handle:vertical {{
                background: #2B2C33;
                min-height: 25px; border-radius: 3px;
            }}
            QScrollBar::handle:vertical:hover {{ background: {COLOR_GLOW_BLUE.name()}; }}
            QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
        """)

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # --- Glassmorphic Header Bar ---
        header = QFrame()
        header.setFixedHeight(64)
        header.setStyleSheet(f"""
            QFrame {{
                background-color: #141518;
                border-bottom: 1px solid {COLOR_BORDER.name()};
            }}
        """)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(20, 0, 20, 0)

        logo_avatar = JanuStarAvatar(size=36)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_box.setAlignment(Qt.AlignVCenter)

        app_title = QLabel("JANU AI ✦ Futuristic Voice Assistant")
        app_title.setFont(QFont(FONT_BOLD, 13))
        app_title.setStyleSheet("color: #FFFFFF; font-weight: bold;")

        self.status_label = QLabel("● Ready")
        self.status_label.setFont(QFont(FONT_PRIMARY, 9))
        self.status_label.setStyleSheet(f"color: {COLOR_TEXT_MUTED.name()};")

        title_box.addWidget(app_title)
        title_box.addWidget(self.status_label)

        header_layout.addWidget(logo_avatar)
        header_layout.addSpacing(10)
        header_layout.addLayout(title_box)
        header_layout.addStretch()

        # Voice Indicator Badge
        self.voice_badge = QLabel("🎙️ Voice Active")
        self.voice_badge.setFont(QFont(FONT_PRIMARY, 9))
        self.voice_badge.setStyleSheet("""
            background: #1A342B; color: #00E676; border-radius: 12px;
            padding: 4px 12px; border: 1px solid #00C853;
        """)
        self.voice_badge.setVisible(False)
        header_layout.addWidget(self.voice_badge)

        main_layout.addWidget(header)

        # --- Quick Action Suggestion Chips Container ---
        chips_frame = QFrame()
        chips_frame.setStyleSheet("background: transparent; border: none;")
        chips_layout = QHBoxLayout(chips_frame)
        chips_layout.setContentsMargins(20, 12, 20, 4)
        chips_layout.setSpacing(10)

        chips_data = [
            ("📄", "Document RAG", self._on_chip_click),
            ("🔒", "Personal Memory", self._on_chip_click),
            ("💻", "System Commands", self._on_chip_click),
            ("❓", "janu yaru", self._on_chip_click),
        ]
        for icon_s, label_s, cb in chips_data:
            chip_btn = SuggestionChip(icon_s, label_s, cb)
            chips_layout.addWidget(chip_btn)
        chips_layout.addStretch()

        main_layout.addWidget(chips_frame)

        # --- Scrollable Chat Area ---
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self.chat_container = QWidget()
        self.chat_layout = QVBoxLayout(self.chat_container)
        self.chat_layout.setSpacing(16)
        self.chat_layout.setContentsMargins(16, 12, 16, 16)
        self.chat_layout.addStretch()

        self.scroll_area.setWidget(self.chat_container)
        main_layout.addWidget(self.scroll_area)

        # --- Capsule Floating Input Box ---
        input_container = QFrame()
        input_container.setFixedHeight(90)
        input_container.setStyleSheet("background: transparent; border: none;")

        input_outer = QHBoxLayout(input_container)
        input_outer.setContentsMargins(20, 8, 20, 20)

        # Glowing Capsule Frame
        capsule_frame = QFrame()
        capsule_frame.setFixedHeight(56)
        capsule_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {COLOR_SURFACE_DARK.name()};
                border: 1px solid {COLOR_BORDER.name()};
                border-radius: 28px;
            }}
            QFrame:hover {{
                border: 1px solid {COLOR_GLOW_BLUE.name()};
            }}
        """)

        capsule_layout = QHBoxLayout(capsule_frame)
        capsule_layout.setContentsMargins(16, 0, 8, 0)
        capsule_layout.setSpacing(10)

        # Text Input Field
        self.text_input = QLineEdit()
        self.text_input.setPlaceholderText("Ask JANU anything or enter voice command...")
        self.text_input.setFont(QFont(FONT_PRIMARY, 11))
        self.text_input.setStyleSheet(f"""
            QLineEdit {{
                background: transparent;
                color: {COLOR_TEXT_MAIN.name()};
                border: none;
            }}
        """)
        self.text_input.returnPressed.connect(self._on_send_text)

        # Mic Toggle Button
        self.mic_btn = QPushButton("🎙")
        self.mic_btn.setFixedSize(40, 40)
        self.mic_btn.setFont(QFont(FONT_PRIMARY, 16))
        self.mic_btn.setCursor(Qt.PointingHandCursor)
        self.mic_btn.setToolTip("Toggle Voice Input ('Oi Janu')")
        self.mic_btn.setStyleSheet(self._mic_style(False))
        self.mic_btn.clicked.connect(self._on_mic_click)

        # Send Button
        send_btn = QPushButton("✦")
        send_btn.setFixedSize(40, 40)
        send_btn.setFont(QFont(FONT_BOLD, 18))
        send_btn.setCursor(Qt.PointingHandCursor)
        send_btn.setToolTip("Send Message")
        send_btn.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                            stop:0 {COLOR_GLOW_BLUE.name()}, stop:1 {COLOR_GLOW_PURPLE.name()});
                color: white;
                border-radius: 20px;
                border: none;
            }}
            QPushButton:hover {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                            stop:0 {COLOR_GLOW_CYAN.name()}, stop:1 {COLOR_GLOW_BLUE.name()});
            }}
            QPushButton:pressed {{
                background: {COLOR_GLOW_BLUE.darker(120).name()};
            }}
        """)
        send_btn.clicked.connect(self._on_send_text)

        capsule_layout.addWidget(self.text_input)
        capsule_layout.addWidget(self.mic_btn)
        capsule_layout.addWidget(send_btn)

        input_outer.addWidget(capsule_frame)
        main_layout.addWidget(input_container)

    # ------------------------------------------------------------------ #
    #  Signal Connectors & Handlers                                     #
    # ------------------------------------------------------------------ #

    def _connect_signals(self):
        self.signals.add_message.connect(self._add_bubble)
        self.signals.set_status.connect(self._set_status)
        self.signals.set_listening.connect(self._set_listening)

    def _setup_tray(self):
        self.tray = QSystemTrayIcon(self)
        pix = QPixmap(32, 32)
        pix.fill(COLOR_GLOW_BLUE)
        self.tray.setIcon(QIcon(pix))
        self.tray.setToolTip("JANU AI /// Futuristic Assistant")

        menu = QMenu()
        show_action = QAction("Open JANU AI", self)
        quit_action = QAction("Exit", self)
        show_action.triggered.connect(self.showNormal)
        quit_action.triggered.connect(QApplication.instance().quit)
        menu.addAction(show_action)
        menu.addAction(quit_action)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_click)
        self.tray.show()

    def _add_welcome_banner(self):
        welcome = (
            "✨ **Welcome to JANU AI!**\n"
            "நான் JANU 🤖 உங்கள் தமிழ் AI Assistant.\n\n"
            "• **RAG System**: `knowledge_docs/` -ல் உள்ள document-களில் இருந்து தகவல்களைத் தேடும்.\n"
            "• **Personal Secrets**: உங்கள் தனிப்பட்ட விவரங்களைப் பாதுகாப்பாகச் சேமிக்கும்.\n"
            "• **Voice Trigger**: \"Oi Janu\" என்று சொல்லிக் கட்டளைகள் பெறலாம்!"
        )
        self._add_bubble(welcome, "janu")

    def _add_bubble(self, text: str, role: str):
        bubble = ChatBubble(text, role)
        count = self.chat_layout.count()
        self.chat_layout.insertWidget(count - 1, bubble)
        QTimer.singleShot(50, self._scroll_to_bottom)

    def _set_status(self, text: str):
        self.status_label.setText(f"● {text}")
        if "Listening" in text:
            self.status_label.setStyleSheet(f"color: {COLOR_GLOW_CYAN.name()}; font-weight: bold;")
        elif "Thinking" in text:
            self.status_label.setStyleSheet(f"color: {COLOR_GLOW_PURPLE.name()}; font-weight: bold;")
        else:
            self.status_label.setStyleSheet(f"color: {COLOR_TEXT_MUTED.name()};")

    def _set_listening(self, active: bool):
        self.voice_badge.setVisible(active)

    def _on_mic_click(self):
        self._mic_active = not self._mic_active
        self.mic_btn.setStyleSheet(self._mic_style(self._mic_active))
        self.voice_badge.setVisible(self._mic_active)
        self.on_mic_toggle(self._mic_active)

    def _on_send_text(self):
        text = self.text_input.text().strip()
        if not text:
            return
        self.text_input.clear()
        self._add_bubble(text, "user")
        threading.Thread(target=self.on_text_send, args=(text,), daemon=True).start()

    def _on_chip_click(self, label_text: str):
        if label_text == "Document RAG":
            self.text_input.setText("janu guide document")
        elif label_text == "Personal Memory":
            self.text_input.setText("janu en gmail password sollu")
        elif label_text == "System Commands":
            self.text_input.setText("open notepad")
        else:
            self.text_input.setText(label_text)
        self.text_input.setFocus()

    def _on_tray_click(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self.showNormal()

    def _scroll_to_bottom(self):
        sb = self.scroll_area.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _mic_style(self, active: bool) -> str:
        if active:
            return f"""
                QPushButton {{
                    background: #D32F2F; color: white;
                    border-radius: 20px; border: 1px solid #FF5252;
                }}
                QPushButton:hover {{ background: #FF1744; }}
            """
        return f"""
            QPushButton {{
                background: transparent;
                color: {COLOR_TEXT_MUTED.name()};
                border-radius: 20px;
                border: none;
            }}
            QPushButton:hover {{
                background: {COLOR_SURFACE_HOVER.name()};
                color: {COLOR_TEXT_MAIN.name()};
            }}
        """

    def closeEvent(self, event):
        self.hide()
        self.tray.showMessage(
            "JANU AI",
            "JANU AI active in background tray.",
            QSystemTrayIcon.Information, 2000
        )
        event.ignore()


def create_app(on_mic_toggle, on_text_send):
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("JANU AI")
    app.setQuitOnLastWindowClosed(False)

    signals = Signals()
    window  = JanuWindow(signals, on_mic_toggle, on_text_send)
    return app, window, signals
