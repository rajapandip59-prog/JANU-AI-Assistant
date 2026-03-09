"""
ui.py — JANU AI Desktop UI
Dark-themed PyQt5 chat interface with mic button, listening indicator,
chat bubbles, and system tray support.
"""

import sys
import threading
import math
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QScrollArea, QLabel, QFrame, QSizePolicy,
    QSystemTrayIcon, QMenu, QAction, QLineEdit
)
from PyQt5.QtCore import Qt, QTimer, QSize, pyqtSignal, QObject, QThread
from PyQt5.QtGui import (
    QFont, QColor, QPalette, QIcon, QPixmap, QPainter, QBrush, QPen
)

# ------------------------------------------------------------------ #
#  Signal Bridge (thread-safe UI updates)                             #
# ------------------------------------------------------------------ #

class Signals(QObject):
    add_message   = pyqtSignal(str, str)   # (text, role: 'user'|'janu')
    set_status    = pyqtSignal(str)        # status bar text
    set_listening = pyqtSignal(bool)       # True = listening indicator on


# ------------------------------------------------------------------ #
#  Chat Bubble Widget                                                  #
# ------------------------------------------------------------------ #

class ChatBubble(QFrame):
    def __init__(self, text: str, role: str):
        super().__init__()
        is_user = (role == "user")

        outer = QHBoxLayout(self)
        outer.setContentsMargins(20, 8, 20, 8)
        outer.setSpacing(12)

        # Avatar for Janu (Bot)
        if not is_user:
            avatar = JarvisWidget()
            outer.addWidget(avatar, alignment=Qt.AlignTop)

        label = QLabel(text)
        label.setWordWrap(True)
        label.setTextFormat(Qt.RichText)
        label.setText(text.replace("\n", "<br>"))
        label.setFont(QFont("Segoe UI", 11))
        label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        label.setMaximumWidth(560)

        if is_user:
            label.setStyleSheet("""
                QLabel {
                    background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
                        stop:0 #6366F1, stop:1 #A855F7);
                    color: white;
                    border-radius: 20px;
                    border-bottom-right-radius: 4px;
                    padding: 12px 18px;
                }
            """)
            outer.addStretch()
            outer.addWidget(label)
        else:
            label.setStyleSheet("""
                QLabel {
                    background: #1E293B;
                    color: #F3F4F6;
                    border-radius: 20px;
                    border-bottom-left-radius: 4px;
                    padding: 12px 18px;
                    border: 1px solid #334155;
                }
            """)
            outer.addWidget(label)
            outer.addStretch()


# ------------------------------------------------------------------ #
#  Listening Indicator                                                 #
# ------------------------------------------------------------------ #

class ListeningDot(QLabel):
    """Animated pulsing dot that shows when JANU is listening."""

    def __init__(self):
        super().__init__("● ● ●")
        self.setFont(QFont("Segoe UI", 14))
        self.setAlignment(Qt.AlignCenter)
        self._phase = 0
        self._timer = QTimer()
        self._timer.timeout.connect(self._pulse)
        self.setVisible(False)

    def start(self):
        self.setVisible(True)
        self._timer.start(400)

    def stop(self):
        self._timer.stop()
        self.setVisible(False)

    def _pulse(self):
        colors = ["#818CF8", "#C084FC", "#E879F9"]
        self._phase = (self._phase + 1) % 3
        c = colors[self._phase]
        self.setStyleSheet(f"color: {c};")


# ------------------------------------------------------------------ #
#  AI Animation Widget (Jarvis-style)                                  #
# ------------------------------------------------------------------ #

class JarvisWidget(QWidget):
    """A Jarvis-style animated circle for the AI avatar."""
    def __init__(self):
        super().__init__()
        self.setFixedSize(40, 40)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update)
        self._angle = 0
        self.start()

    def start(self):
        self._timer.start(30) # ~33 FPS

    def stop(self):
        self._timer.stop()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        center_x, center_y = self.width() / 2, self.height() / 2
        radius = min(center_x, center_y) - 2

        painter.translate(center_x, center_y)
        painter.rotate(self._angle)
        
        # Draw rotating arcs
        for i in range(4):
            painter.rotate(i * 90)
            pen = QPen(QColor(129, 140, 248, 150), 2.5) # #818CF8
            painter.setPen(pen)
            arc_length = 16 * 30 # 30 degrees
            painter.drawArc(
                int(-radius), int(-radius), int(radius * 2), int(radius * 2),
                0, arc_length
            )

        # Draw pulsing inner circle
        pulse_alpha = (self._angle % 90) * 2
        pulse_color = QColor(192, 132, 252, min(pulse_alpha, 200)) # #C084FC
        painter.setBrush(QBrush(pulse_color))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(int(-radius/2), int(-radius/2), int(radius), int(radius))

        self._angle = (self._angle + 2) % 360

# ------------------------------------------------------------------ #
#  Voice Activity Widget                                               #
# ------------------------------------------------------------------ #

class VoiceActivityWidget(QWidget):
    """An animated visualizer for voice activity."""
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(40)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update)
        self._phase = 0
        self.setVisible(False)
    
    def start(self):
        self.setVisible(True)
        self._timer.start(80)

    def stop(self):
        self._timer.stop()
        self.setVisible(False)

    def paintEvent(self, event):
        import random
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        
        num_bars = 24
        bar_width = self.width() / (num_bars * 1.5)
        max_height = self.height() * 0.8
        
        center_x = self.width() / 2
        total_width = num_bars * bar_width * 1.5
        start_x = center_x - total_width / 2

        for i in range(num_bars):
            # Create a symmetric, wave-like pattern
            distance_from_center = abs(i - num_bars / 2)
            dampening = 1 - (distance_from_center / (num_bars / 2))**2
            
            # Sinusoidal wave + random noise
            wave = (1 + self._sin((self._phase + i*0.8)/2))/2 # Sin returns -1 to 1, map to 0 to 1
            rand_factor = random.uniform(0.7, 1.0)
            
            bar_height = max_height * wave * dampening * rand_factor
            bar_height = max(2, bar_height) # Minimum height

            x_pos = start_x + i * bar_width * 1.5
            y_pos = (self.height() - bar_height) / 2
            
            # Gradient color
            color = QColor("#818CF8")
            color.setAlphaF(0.5 + wave * 0.5)
            
            painter.setBrush(QBrush(color))
            painter.drawRect(int(x_pos), int(y_pos), int(bar_width), int(bar_height))

        self._phase = (self._phase + 1)
        
    def _sin(self, val):
        return math.sin(val)



# ------------------------------------------------------------------ #
#  Main Window                                                         #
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
        self._add_welcome_message()

    # ------------------------------------------------------------------ #
    #  Setup                                                               #
    # ------------------------------------------------------------------ #

    def _setup_window(self):
        self.setWindowTitle("JANU AI — உங்கள் Tamil Assistant")
        self.setMinimumSize(680, 720)
        self.resize(720, 800)
        # Dark background for whole window
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #0F172A;
                color: #F3F4F6;
                font-family: "Segoe UI", sans-serif;
            }
            QScrollArea { border: none; background: #0F172A; }
            QScrollBar:vertical {
                background: transparent; width: 8px; margin: 0px;
            }
            QScrollBar::handle:vertical {
                background: #334155; min-height: 20px; border-radius: 4px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0;
            }
            QScrollBar::handle:vertical:hover { background: #475569; }
            QScrollBar::sub-page:vertical, QScrollBar::add-page:vertical {
                background: transparent;
            }
        """)

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setSpacing(0)
        root.setContentsMargins(0, 0, 0, 0)

        # --- Header ---
        header = QFrame()
        header.setFixedHeight(64)
        header.setStyleSheet("""
            QFrame {
                background: #1E293B;
                border-bottom: 1px solid #334155;
            }
        """)
        hlayout = QHBoxLayout(header)
        hlayout.setContentsMargins(20, 8, 20, 8)

        # Logo / title
        title_label = QLabel("🤖  JANU AI")
        title_label.setFont(QFont("Segoe UI", 16, QFont.Bold))
        title_label.setStyleSheet("color: #818CF8;")

        self.status_label = QLabel("● Ready")
        self.status_label.setFont(QFont("Segoe UI", 10))
        self.status_label.setStyleSheet("color: #3FB950;")

        hlayout.addWidget(title_label)
        hlayout.addStretch()
        hlayout.addWidget(self.status_label)
        root.addWidget(header)

        # --- Chat area ---
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self.chat_container = QWidget()
        self.chat_layout = QVBoxLayout(self.chat_container)
        self.chat_layout.setSpacing(16)
        self.chat_layout.setContentsMargins(0, 12, 0, 12)
        self.chat_layout.addStretch()

        self.scroll_area.setWidget(self.chat_container)
        root.addWidget(self.scroll_area)

        # --- Listening indicator ---
        self.listening_dot = ListeningDot()
        root.addWidget(self.listening_dot)

        # --- Input row ---
        input_frame = QFrame()
        input_frame.setFixedHeight(70)
        input_frame.setStyleSheet("""
            QFrame {
                background: #1E293B;
                border-top: 1px solid #334155;
            }
        """)
        input_layout = QHBoxLayout(input_frame)
        input_layout.setContentsMargins(16, 12, 16, 12)
        input_layout.setSpacing(10)

        # Text input
        self.text_input = QLineEdit()
        self.text_input.setPlaceholderText("Type a message... (அல்லது mic பயன்படுத்தவும்)")
        self.text_input.setFont(QFont("Segoe UI", 11))
        self.text_input.setFixedHeight(42)
        self.text_input.setStyleSheet("""
            QLineEdit {
                background: #334155;
                color: #F3F4F6;
                border: 1px solid #475569;
                border-radius: 21px;
                padding: 0 20px;
            }
            QLineEdit:focus { border: 1px solid #818CF8; background: #475569; }
        """)
        self.text_input.returnPressed.connect(self._on_send_text)

        # Send button
        send_btn = QPushButton("➤")
        send_btn.setFixedSize(42, 42)
        send_btn.setFont(QFont("Segoe UI", 14))
        send_btn.setCursor(Qt.PointingHandCursor)
        send_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #6366F1, stop:1 #A855F7);
                color: white;
                border-radius: 21px;
                border: none;
            }
            QPushButton:hover { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #4F46E5, stop:1 #9333EA); }
            QPushButton:pressed { background: #4338ca; }
        """)
        send_btn.clicked.connect(self._on_send_text)

        # Mic button
        self.mic_btn = QPushButton("🎙️")
        self.mic_btn.setFixedSize(42, 42)
        self.mic_btn.setFont(QFont("Segoe UI", 16))
        self.mic_btn.setCursor(Qt.PointingHandCursor)
        self.mic_btn.setToolTip("Mic ON/OFF")
        self.mic_btn.setStyleSheet(self._mic_style(False))
        self.mic_btn.clicked.connect(self._on_mic_click)

        input_layout.addWidget(self.text_input)
        input_layout.addWidget(send_btn)
        input_layout.addWidget(self.mic_btn)
        root.addWidget(input_frame)

    def _connect_signals(self):
        self.signals.add_message.connect(self._add_bubble)
        self.signals.set_status.connect(self._set_status)
        self.signals.set_listening.connect(self._set_listening)

    def _setup_tray(self):
        """System tray icon so JANU can run in background."""
        self.tray = QSystemTrayIcon(self)
        # Use a simple colored pixmap as icon if no icon file
        pix = QPixmap(32, 32)
        pix.fill(QColor("#6C63FF"))
        self.tray.setIcon(QIcon(pix))
        self.tray.setToolTip("JANU AI")

        menu = QMenu()
        show_action = QAction("Show", self)
        quit_action = QAction("Quit", self)
        show_action.triggered.connect(self.show)
        quit_action.triggered.connect(QApplication.quit)
        menu.addAction(show_action)
        menu.addAction(quit_action)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_click)
        self.tray.show()

    def _add_welcome_message(self):
        welcome = (
            "வணக்கம்! நான் JANU 🤖\n"
            "உங்கள் Tamil AI Assistant!\n\n"
            "\"Oi Janu\" என்று சொல்லி தொடங்குங்கள்,\n"
            "அல்லது கீழே type செய்யுங்கள் 😊"
        )
        self._add_bubble(welcome, "janu")

    # ------------------------------------------------------------------ #
    #  Slots                                                               #
    # ------------------------------------------------------------------ #

    def _add_bubble(self, text: str, role: str):
        bubble = ChatBubble(text, role)
        # Insert before the trailing stretch
        count = self.chat_layout.count()
        self.chat_layout.insertWidget(count - 1, bubble)
        # Scroll to bottom
        QTimer.singleShot(50, self._scroll_to_bottom)

    def _set_status(self, text: str):
        self.status_label.setText(text)
        color = "#34D399" if "Ready" in text else "#818CF8"
        self.status_label.setStyleSheet(f"color: {color};")

    def _set_listening(self, active: bool):
        if active:
            self.listening_dot.start()
        else:
            self.listening_dot.stop()

    def _on_mic_click(self):
        self._mic_active = not self._mic_active
        self.mic_btn.setStyleSheet(self._mic_style(self._mic_active))
        self.on_mic_toggle(self._mic_active)

    def _on_send_text(self):
        text = self.text_input.text().strip()
        if not text:
            return
        self.text_input.clear()
        self._add_bubble(text, "user")
        threading.Thread(target=self.on_text_send, args=(text,), daemon=True).start()

    def _on_tray_click(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self.show()
            self.raise_()

    def _scroll_to_bottom(self):
        sb = self.scroll_area.verticalScrollBar()
        sb.setValue(sb.maximum())

    # ------------------------------------------------------------------ #
    #  Helpers                                                             #
    # ------------------------------------------------------------------ #

    def _mic_style(self, active: bool) -> str:
        if active:
            return """
                QPushButton {
                    background: #EF4444;
                    color: white;
                    border-radius: 21px;
                    border: none;
                }
                QPushButton:hover { background: #DC2626; }
            """
        return """
            QPushButton {
                background: #334155;
                color: #9CA3AF;
                border-radius: 21px;
                border: 1px solid #475569;
            }
            QPushButton:hover { background: #475569; color: #F3F4F6; }
        """

    def closeEvent(self, event):
        """Minimize to tray instead of quitting."""
        event.ignore()
        self.hide()
        self.tray.showMessage(
            "JANU AI",
            "System tray-ல் இயங்குகிறேன்! 😊",
            QSystemTrayIcon.Information,
            2000,
        )


# ------------------------------------------------------------------ #
#  App factory                                                         #
# ------------------------------------------------------------------ #

def create_app(on_mic_toggle, on_text_send):
    """Create and return (app, window, signals) ready to run."""
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("JANU AI")
    app.setQuitOnLastWindowClosed(False)

    # Global dark palette
    palette = QPalette()
    palette.setColor(QPalette.Window,          QColor("#0F172A"))
    palette.setColor(QPalette.WindowText,      QColor("#F3F4F6"))
    palette.setColor(QPalette.Base,            QColor("#1E293B"))
    palette.setColor(QPalette.Text,            QColor("#F3F4F6"))
    palette.setColor(QPalette.Button,          QColor("#1E293B"))
    palette.setColor(QPalette.ButtonText,      QColor("#F3F4F6"))
    palette.setColor(QPalette.Highlight,       QColor("#818CF8"))
    palette.setColor(QPalette.HighlightedText, QColor("#FFFFFF"))
    app.setPalette(palette)

    signals = Signals()
    window  = JanuWindow(signals, on_mic_toggle, on_text_send)
    return app, window, signals
