"""
futuristic_ui.py — JANU AI Desktop UI (Futuristic Theme)
A futuristic, dark-themed PyQt5 chat interface with glowing effects,
animated backgrounds, and a dynamic AI avatar.
"""

import sys
import threading
import math
import random
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QScrollArea, QLabel, QFrame, QSizePolicy,
    QSystemTrayIcon, QMenu, QAction, QLineEdit
)
from PyQt5.QtCore import Qt, QTimer, QSize, pyqtSignal, QObject, QPointF
from PyQt5.QtGui import (
    QFont, QColor, QPalette, QIcon, QPixmap, QPainter, QBrush, QPen,
    QLinearGradient, QPainterPath
)

# ------------------------------------------------------------------ #
#  Constants & Configuration                                         #
# ------------------------------------------------------------------ #

FONT_PRIMARY = "Roboto"
FONT_BOLD = "Roboto"
COLOR_BACKGROUND = QColor("#0D0B1A")
COLOR_PRIMARY = QColor("#8A2BE2")
COLOR_ACCENT = QColor("#00BFFF")
COLOR_TEXT = QColor("#E0E0E0")
COLOR_BUBBLE_USER = QColor("#8A2BE2")
COLOR_BUBBLE_JANU = QColor("#1C1A2E")
COLOR_BORDER = QColor("#2A283E")

# ------------------------------------------------------------------ #
#  Signal Bridge                                                     #
# ------------------------------------------------------------------ #

class Signals(QObject):
    add_message   = pyqtSignal(str, str)
    set_status    = pyqtSignal(str)
    set_listening = pyqtSignal(bool)

# ------------------------------------------------------------------ #
#  Chat Bubble Widget                                                #
# ------------------------------------------------------------------ #

class ChatBubble(QFrame):
    def __init__(self, text: str, role: str):
        super().__init__()
        is_user = (role == "user")

        outer = QHBoxLayout(self)
        outer.setContentsMargins(20, 8, 20, 8)
        outer.setSpacing(12)

        if not is_user:
            avatar = JarvisWidget()
            outer.addWidget(avatar, alignment=Qt.AlignTop)

        label = QLabel(text)
        label.setWordWrap(True)
        label.setTextFormat(Qt.RichText)
        label.setText(text.replace("\n", "<br>"))
        label.setFont(QFont(FONT_PRIMARY, 11))
        label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        label.setMaximumWidth(580)

        if is_user:
            label.setStyleSheet(f"""
                QLabel {{
                    background: {COLOR_BUBBLE_USER.name()};
                    color: white;
                    border-radius: 18px;
                    border-bottom-right-radius: 4px;
                    padding: 14px 20px;
                    border: 1px solid {COLOR_PRIMARY.darker(120).name()};
                }}
            """)
            outer.addStretch()
            outer.addWidget(label)
        else:
            label.setStyleSheet(f"""
                QLabel {{
                    background: {COLOR_BUBBLE_JANU.name()};
                    color: {COLOR_TEXT.name()};
                    border-radius: 18px;
                    border-bottom-left-radius: 4px;
                    padding: 14px 20px;
                    border: 1px solid {COLOR_BORDER.name()};
                }}
            """)
            outer.addWidget(label)
            outer.addStretch()

# ------------------------------------------------------------------ #
#  Listening Indicator                                               #
# ------------------------------------------------------------------ #

class ListeningDot(QLabel):
    def __init__(self):
        super().__init__("● ● ●")
        self.setFont(QFont(FONT_BOLD, 16))
        self.setAlignment(Qt.AlignCenter)
        self._phase = 0
        self._timer = QTimer()
        self._timer.timeout.connect(self._pulse)
        self.setVisible(False)

    def start(self):
        self.setVisible(True)
        self._timer.start(300)

    def stop(self):
        self._timer.stop()
        self.setVisible(False)

    def _pulse(self):
        colors = [COLOR_PRIMARY.lighter(120), COLOR_ACCENT, COLOR_PRIMARY.lighter(140)]
        self._phase = (self._phase + 1) % 3
        c = colors[self._phase]
        self.setStyleSheet(f"color: {c.name()};")

# ------------------------------------------------------------------ #
#  AI Animation Widget (Futuristic)                                  #
# ------------------------------------------------------------------ #

class JarvisWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(44, 44)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update)
        self._angle = 0
        self.start()

    def start(self):
        self._timer.start(25) # ~40 FPS

    def stop(self):
        self._timer.stop()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        center_x, center_y = self.width() / 2, self.height() / 2
        radius = min(center_x, center_y) - 3

        painter.translate(center_x, center_y)
        
        # Inner pulsing core
        pulse_val = (math.sin(self._angle * 0.05) + 1) / 2 # 0-1 sine wave
        core_radius = radius * (0.4 + pulse_val * 0.3)
        grad = QLinearGradient(0, -core_radius, 0, core_radius)
        grad.setColorAt(0, COLOR_ACCENT.lighter(150))
        grad.setColorAt(1, COLOR_ACCENT)
        painter.setBrush(QBrush(grad))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(0, 0), core_radius, core_radius)

        # Rotating outer arcs
        painter.rotate(self._angle)
        for i in range(6):
            painter.rotate(i * 60)
            pen = QPen(COLOR_PRIMARY.lighter(120), 2)
            pen.setCapStyle(Qt.RoundCap)
            painter.setPen(pen)
            arc_length = 16 * 15 # 15 degrees
            painter.drawArc(
                int(-radius), int(-radius), int(radius * 2), int(radius * 2),
                0, arc_length
            )
        
        self._angle = (self._angle + 2) % 360

# ------------------------------------------------------------------ #
#  Main Window                                                       #
# ------------------------------------------------------------------ #

class JanuWindow(QMainWindow):
    def __init__(self, signals: Signals, on_mic_toggle, on_text_send):
        super().__init__()
        self.signals = signals
        self.on_mic_toggle = on_mic_toggle
        self.on_text_send  = on_text_send
        self._mic_active   = False
        self._grid_offset = 0

        self._setup_window()
        self._setup_ui()
        self._connect_signals()
        self._setup_tray()
        self._add_welcome_message()

        #self._bg_timer = QTimer(self)
        #self._bg_timer.timeout.connect(self._animate_background)
        #self._bg_timer.start(40) # ~25 FPS
        
    def _animate_background(self):
        self._grid_offset = (self._grid_offset + 0.5) % 60
        self.centralWidget().update()

    #def paintEvent(self, event):
    #    painter = QPainter(self)
    #    painter.setRenderHint(QPainter.Antialiasing)
    #    
    #    # Background Gradient
    #    grad = QLinearGradient(0, 0, 0, self.height())
    #    grad.setColorAt(0, COLOR_BACKGROUND.darker(150))
    #    grad.setColorAt(1, COLOR_BACKGROUND)
    #    painter.fillRect(self.rect(), grad)

    #    # Animated Grid
    #    pen = QPen(COLOR_BORDER.lighter(110))
    #    pen.setWidth(1)
    #    painter.setPen(pen)
    #    
    #    spacing = 60
    #    for i in range(int(self.width() / spacing) + 1):
    #        x = i * spacing
    #        painter.drawLine(x, 0, x, self.height())
    #    for i in range(int(self.height() / spacing) + 1):
    #        y = i * spacing + (self._grid_offset - spacing)
    #        painter.drawLine(0, y, self.width(), y)


    def _setup_window(self):
        self.setWindowTitle("JANU AI /// Futuristic Edition")
        self.setMinimumSize(720, 760)
        self.resize(780, 850)
        
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowFlags(self.windowFlags() | Qt.FramelessWindowHint)

        self.setStyleSheet(f"""
            QMainWindow, QWidget {{
                background-color: transparent;
                color: {COLOR_TEXT.name()};
                font-family: "{FONT_PRIMARY}", sans-serif;
            }}
            QScrollArea {{ border: none; background: transparent; }}
            QScrollBar:vertical {{
                background: transparent; width: 6px; margin: 0;
            }}
            QScrollBar::handle:vertical {{
                background: {COLOR_BORDER.name()};
                min-height: 25px; border-radius: 3px;
            }}
            QScrollBar::handle:vertical:hover {{ background: {COLOR_PRIMARY.name()}; }}
            QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
        """)

    def _setup_ui(self):
        # We need a container widget for the background painting to work correctly
        container = QWidget()
        container.setAutoFillBackground(False)
        self.setCentralWidget(container)
        
        root = QVBoxLayout(container)
        root.setSpacing(0)
        root.setContentsMargins(1, 1, 1, 1) # Thin border

        # --- Custom Title Bar ---
        title_bar = QFrame()
        title_bar.setFixedHeight(48)
        title_bar.setStyleSheet(f"background: {COLOR_BACKGROUND.darker(120).name()};")
        title_layout = QHBoxLayout(title_bar)
        
        title_label = QLabel("  🚀 JANU A.I.")
        title_label.setFont(QFont(FONT_BOLD, 16, QFont.Bold))
        title_label.setStyleSheet(f"color: {COLOR_PRIMARY.lighter(120).name()};")
        
        self.status_label = QLabel("● Ready")
        self.status_label.setFont(QFont(FONT_PRIMARY, 10))
        self.status_label.setStyleSheet(f"color: {COLOR_ACCENT.name()};")

        close_btn = QPushButton("✕")
        close_btn.setFixedSize(48, 48)
        close_btn.clicked.connect(self.close)
        close_btn.setStyleSheet("QPushButton { border: none; font-size: 20px; } QPushButton:hover { background: #E81123; }")

        title_layout.addWidget(title_label)
        title_layout.addStretch()
        title_layout.addWidget(self.status_label)
        title_layout.addSpacing(20)
        title_layout.addWidget(close_btn)
        root.addWidget(title_bar)
        
        self.title_bar = title_bar
        self._mouse_pressed = False
        self._drag_pos = None

        # --- Chat area ---
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self.chat_container = QWidget()
        self.chat_layout = QVBoxLayout(self.chat_container)
        self.chat_layout.setSpacing(16)
        self.chat_layout.setContentsMargins(12, 12, 12, 12)
        self.chat_layout.addStretch()
        self.scroll_area.setWidget(self.chat_container)
        root.addWidget(self.scroll_area)

        # --- Input row ---
        input_frame = QFrame()
        input_frame.setFixedHeight(75)
        input_frame.setStyleSheet(f"""
            QFrame {{
                background: {COLOR_BACKGROUND.darker(120).name()};
                border-top: 1px solid {COLOR_BORDER.name()};
            }}
        """)
        input_layout = QHBoxLayout(input_frame)
        input_layout.setContentsMargins(16, 0, 16, 0)
        input_layout.setSpacing(12)

        self.text_input = QLineEdit()
        self.text_input.setPlaceholderText("Transmit message...")
        self.text_input.setFont(QFont(FONT_PRIMARY, 11))
        self.text_input.setFixedHeight(46)
        self.text_input.setStyleSheet(f"""
            QLineEdit {{
                background: {COLOR_BUBBLE_JANU.name()};
                color: {COLOR_TEXT.name()};
                border: 1px solid {COLOR_BORDER.name()};
                border-radius: 23px;
                padding: 0 22px;
            }}
            QLineEdit:focus {{
                border: 1px solid {COLOR_PRIMARY.name()};
            }}
        """)
        self.text_input.returnPressed.connect(self._on_send_text)

        send_btn = QPushButton("➤")
        send_btn.setFixedSize(46, 46)
        send_btn.setFont(QFont(FONT_BOLD, 16))
        send_btn.setCursor(Qt.PointingHandCursor)
        send_btn.setStyleSheet(f"""
            QPushButton {{
                background: {COLOR_PRIMARY.name()};
                color: white;
                border-radius: 23px;
            }}
            QPushButton:hover {{ background: {COLOR_PRIMARY.lighter(110).name()}; }}
            QPushButton:pressed {{ background: {COLOR_PRIMARY.darker(110).name()}; }}
        """)
        send_btn.clicked.connect(self._on_send_text)

        self.mic_btn = QPushButton("🎙")
        self.mic_btn.setFixedSize(46, 46)
        self.mic_btn.setFont(QFont(FONT_PRIMARY, 18))
        self.mic_btn.setCursor(Qt.PointingHandCursor)
        self.mic_btn.setToolTip("Toggle Voice Input")
        self.mic_btn.setStyleSheet(self._mic_style(False))
        self.mic_btn.clicked.connect(self._on_mic_click)

        input_layout.addWidget(self.text_input)
        input_layout.addWidget(send_btn)
        input_layout.addWidget(self.mic_btn)
        root.addWidget(input_frame)

    # ... (mouse events for window dragging) ...
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.title_bar.geometry().contains(event.pos()):
            self._mouse_pressed = True
            self._drag_pos = event.globalPos() - self.pos()
            event.accept()

    def mouseMoveEvent(self, event):
        if self._mouse_pressed:
            self.move(event.globalPos() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._mouse_pressed = False
        self._drag_pos = None

    def _connect_signals(self):
        self.signals.add_message.connect(self._add_bubble)
        self.signals.set_status.connect(self._set_status)
        self.signals.set_listening.connect(self._set_listening)

    def _setup_tray(self):
        self.tray = QSystemTrayIcon(self)
        pix = QPixmap(32, 32)
        pix.fill(COLOR_PRIMARY)
        self.tray.setIcon(QIcon(pix))
        self.tray.setToolTip("JANU AI")

        menu = QMenu()
        show_action = QAction("Interface", self)
        quit_action = QAction("Shutdown", self)
        show_action.triggered.connect(self.showNormal)
        quit_action.triggered.connect(QApplication.instance().quit)
        menu.addAction(show_action)
        menu.addAction(quit_action)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_click)
        self.tray.show()

    def _add_welcome_message(self):
        welcome = (
            "SYSTEM ONLINE. நான் JANU 🤖\n"
            "உங்கள் தமிழ் AI Assistant. Queries await."
        )
        self._add_bubble(welcome, "janu")

    def _add_bubble(self, text: str, role: str):
        bubble = ChatBubble(text, role)
        count = self.chat_layout.count()
        self.chat_layout.insertWidget(count - 1, bubble)
        QTimer.singleShot(50, self._scroll_to_bottom)

    def _set_status(self, text: str):
        self.status_label.setText(f"● {text}")
        color = COLOR_ACCENT if "Ready" in text else COLOR_PRIMARY.lighter(130)
        self.status_label.setStyleSheet(f"color: {color.name()};")

    def _set_listening(self, active: bool):
        # This is now handled by VoiceActivityWidget, but we keep the hook
        pass 

    def _on_mic_click(self):
        self._mic_active = not self._mic_active
        self.mic_btn.setStyleSheet(self._mic_style(self._mic_active))
        self.on_mic_toggle(self._mic_active)

    def _on_send_text(self):
        text = self.text_input.text().strip()
        if not text: return
        self.text_input.clear()
        self._add_bubble(text, "user")
        threading.Thread(target=self.on_text_send, args=(text,), daemon=True).start()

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
                    border-radius: 23px; border: 1px solid #F44336;
                }}
                QPushButton:hover {{ background: #E53935; }}
            """
        return f"""
            QPushButton {{
                background: {COLOR_BUBBLE_JANU.name()};
                color: {COLOR_TEXT.darker(120).name()};
                border: 1px solid {COLOR_BORDER.name()};
                border-radius: 23px;
            }}
            QPushButton:hover {{ background: {COLOR_BORDER.name()}; color: {COLOR_TEXT.name()}; }}
        """

    def closeEvent(self, event):
        self.hide()
        self.tray.showMessage(
            "JANU AI",
            "Background process active.",
            QSystemTrayIcon.Information, 2000
        )
        event.ignore()

def create_app(on_mic_toggle, on_text_send):
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("JANU AI")
    app.setQuitOnLastWindowClosed(False)

    try:
        QFont(FONT_PRIMARY)
    except Exception:
        print(f"Warning: Primary font '{FONT_PRIMARY}' not found. Falling back to default.")
    
    signals = Signals()
    window  = JanuWindow(signals, on_mic_toggle, on_text_send)
    return app, window, signals
