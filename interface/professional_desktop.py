
import sys
import os
import json
import math
import html

from pathlib import Path

from PySide6.QtCore import (
    Qt, QTimer, QProcess, QRectF,
    QProcessEnvironment
)

from PySide6.QtGui import (
    QColor, QPainter, QPen,
    QPixmap, QIcon, QAction,
    QLinearGradient, QRadialGradient
)

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QTextBrowser,
    QPlainTextEdit, QStackedWidget,
    QFrame, QGridLayout, QMessageBox,
    QSystemTrayIcon, QMenu, QComboBox,
    QScrollArea, QDialog, QDialogButtonBox,
    QInputDialog, QStyle
)


ROOT = Path(__file__).resolve().parents[1]

DARK = {
    "bg": "#090e17",
    "panel": "#121e2d",
    "field": "#192b40",
    "border": "#25374b",
    "text": "#e5f5ff",
    "muted": "#829bb3",
    "accent": "#35d9ee",
    "success": "#45d9a4"
}

LIGHT = {
    "bg": "#edf2f7",
    "panel": "#ffffff",
    "field": "#e4edf5",
    "border": "#c5d3e0",
    "text": "#142539",
    "muted": "#536b82",
    "accent": "#007eaa",
    "success": "#16865c"
}


def application_icon():
    pixmap = QPixmap(128, 128)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(
        QPainter.RenderHint.Antialiasing
    )

    painter.setBrush(QColor("#080c14"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(
        QRectF(2, 2, 124, 124), 26, 26
    )

    painter.setPen(QPen(QColor("#38d9f5"), 4))
    painter.drawEllipse(QRectF(18, 18, 92, 92))
    painter.drawEllipse(QRectF(28, 28, 72, 72))

    points = [
        (32,64), (43,64), (50,48),
        (58,82), (66,40), (74,77),
        (82,57), (90,64), (96,64)
    ]

    for a, b in zip(points, points[1:]):
        painter.drawLine(a[0], a[1], b[0], b[1])

    painter.end()

    return QIcon(pixmap)


class IntelligenceOrb(QWidget):

    def __init__(self):
        super().__init__()

        self.setMinimumHeight(260)

        self.phase = 0.0
        self.active = False
        self.activity = 0
        self.color = "#38d9f5"

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(35)

    def tick(self):
        self.phase += 0.035

        if self.activity:
            self.activity -= 1

        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        cx = self.width() / 2
        cy = self.height() / 2

        radius = min(
            self.width(), self.height()
        ) * 0.36

        color = QColor(
            self.color if self.active else "#536b82"
        )

        glow = QRadialGradient(
            cx, cy, radius * 1.5
        )

        inner = QColor(color)
        inner.setAlpha(55)

        outer = QColor(color)
        outer.setAlpha(0)

        glow.setColorAt(0, inner)
        glow.setColorAt(1, outer)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(glow)

        painter.drawEllipse(QRectF(
            cx-radius*1.5,
            cy-radius*1.5,
            radius*3,
            radius*3
        ))

        painter.setBrush(Qt.BrushStyle.NoBrush)

        pulse = (
            math.sin(self.phase * 2) * 3
            if self.active else 0
        )

        for index, scale in enumerate(
            (1.0, 0.86, 0.70, 0.54)
        ):
            r = radius * scale + pulse

            pen_color = QColor(color)
            pen_color.setAlpha(90 + index * 40)

            painter.setPen(QPen(pen_color, 1.5))

            rect = QRectF(
                cx-r, cy-r, r*2, r*2
            )

            if index == 0:
                for segment in range(8):
                    painter.drawArc(
                        rect,
                        int(
                            segment * 45 * 16
                            + self.phase * 220
                        ),
                        30 * 16
                    )

            elif index == 1:
                painter.drawArc(
                    rect,
                    int(-self.phase * 350),
                    280 * 16
                )

            else:
                painter.drawEllipse(rect)

        painter.setPen(QPen(color, 2.4))

        amplitude = (
            radius * 0.27
            if self.activity
            else radius * 0.055
        )

        previous = None

        for i in range(81):
            x = cx - radius * 0.63
            x += i / 80 * radius * 1.26

            y = cy + (
                math.sin(i * 0.32 + self.phase * 8)
                * amplitude
                * math.sin(i / 80 * math.pi)
            )

            if previous:
                painter.drawLine(
                    int(previous[0]),
                    int(previous[1]),
                    int(x),
                    int(y)
                )

            previous = (x, y)

        painter.end()


class GhostProfessional(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "GHOST-141 | Professional Edition"
        )

        self.resize(1280, 820)
        self.setMinimumSize(960, 650)

        self.icon = application_icon()
        self.setWindowIcon(self.icon)

        self.theme = DARK
        self.process = None
        self.wire_buffer = b""
        self.output_buffer = ""

        self.pending_prompt = None
        self.secret_prompt = False
        self.ready = False
        self.authenticated = False
        self.closing = False

        self.command_buttons = []
        self.navigation = {}
        self.pages = {}
        self.chat_history = []
        self.login_lines = []
        self.prompt_dialog = None
        self.guest_session = False
        self.sidebar_collapsed = False
        self.backend_failed = False
        self.last_user_command = None


        self.build()
        self.apply_theme()
        self.setup_tray()

        self.update_controls()

        QTimer.singleShot(300, self.start_backend)

    def build(self):
        central = QWidget()
        self.setCentralWidget(central)

        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        header = QFrame()
        header.setObjectName("panel")

        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(
            24, 15, 24, 15
        )

        logo = QLabel("GHOST-141")
        logo.setObjectName("logo")

        header_layout.addWidget(logo)
        header_layout.addStretch()

        self.header_status = QLabel("OFFLINE")
        self.header_status.setObjectName("muted")

        header_layout.addWidget(self.header_status)

        outer.addWidget(header)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("panel")
        sidebar.setFixedWidth(220)
        self.sidebar = sidebar

        side = QVBoxLayout(sidebar)
        side.setContentsMargins(12, 20, 12, 16)
        side.setSpacing(7)

        self.profile_label = QLabel(
            "GHOST-141\nPersonal assistant"
        )
        self.profile_label.setObjectName("muted")

        collapse = QPushButton("Toggle navigation")
        collapse.clicked.connect(self.toggle_sidebar)
        side.addWidget(collapse)
        side.addWidget(self.profile_label)
        side.addSpacing(20)

        names = [
            "Overview",
            "Conversation",
            "Media center",
            "System controls",
            "Memory",
            "Voice settings",
            "Preferences",
            "Help",
        ]

        self.stack = QStackedWidget()

        for name in names:
            button = QPushButton(name)
            button.setObjectName("navigation")
            button.setCheckable(True)

            button.clicked.connect(
                lambda checked=False, n=name:
                self.show_page(n)
            )

            side.addWidget(button)
            self.navigation[name] = button

            page = QWidget()
            layout = QVBoxLayout(page)
            layout.setContentsMargins(
                26, 22, 26, 20
            )
            layout.setSpacing(14)

            self.pages[name] = (page, layout)
            self.stack.addWidget(page)

        side.addStretch()

        self.start_button = QPushButton(
            "Start assistant"
        )
        self.start_button.clicked.connect(
            self.start_backend
        )
        side.addWidget(self.start_button)

        self.logout_button = self.action_button(
            "Logout", "logout"
        )
        side.addWidget(self.logout_button)

        minimize = QPushButton("Minimize to tray")
        minimize.clicked.connect(self.hide_to_tray)
        side.addWidget(minimize)

        body.addWidget(sidebar)
        body.addWidget(self.stack, 1)

        outer.addLayout(body, 1)

        self.build_overview()
        self.build_conversation()
        self.build_media()
        self.build_system()
        self.build_memory()
        self.build_voice()
        self.build_preferences()
        self.build_logs()
        self.build_help()

        # Global command and authentication input

        bottom = QFrame()
        bottom.setObjectName("panel")
        self.command_panel = bottom

        bottom_layout = QVBoxLayout(bottom)
        bottom_layout.setContentsMargins(
            20, 12, 20, 16
        )

        self.prompt_label = QLabel(
            "Connecting to assistant..."
        )
        self.prompt_label.setWordWrap(True)
        self.prompt_label.setObjectName("muted")

        bottom_layout.addWidget(self.prompt_label)

        input_row = QHBoxLayout()

        self.input = QLineEdit()
        self.input.setPlaceholderText(
            "Ask Ghost-141 anything..."
        )
        self.input.setMinimumHeight(46)
        self.input.returnPressed.connect(self.submit)

        self.send_button = QPushButton("SEND")
        self.send_button.setObjectName("primary")
        self.send_button.setMinimumHeight(46)
        self.send_button.clicked.connect(self.submit)

        input_row.addWidget(self.input, 1)
        input_row.addWidget(self.send_button)

        bottom_layout.addLayout(input_row)
        outer.addWidget(bottom)

        self.show_page("Overview")
        self.command_panel.hide()

    # GHOST141_UX_92

    def toggle_sidebar(self):
        self.sidebar_collapsed = not self.sidebar_collapsed
        self.sidebar.setFixedWidth(
            155 if self.sidebar_collapsed else 220
        )
        self.profile_label.setVisible(
            not self.sidebar_collapsed
        )

    def prepare_command(self, prefix):
        if not self.can_command():
            return
        self.show_page("Conversation")
        self.input.setText(prefix)
        self.input.setFocus()
        self.input.setCursorPosition(len(prefix))

    def build_help(self):
        _, layout = self.pages["Help"]

        self.heading(
            layout,
            "How can we help?",
            "Discover what Ghost-141 can do."
        )

        search = QLineEdit()
        search.setPlaceholderText("Search commands...")
        layout.addWidget(search)

        reference = QTextBrowser()
        layout.addWidget(reference, 1)

        commands = [
            ("Applications", "Open Chrome / Open Notepad"),
            ("Music and video", "Play a song on YouTube"),
            ("Creator videos", "Play latest video of a creator"),
            ("Web search", "Search for artificial intelligence"),
            ("Weather", "Weather in Delhi"),
            ("News", "Latest news"),
            ("Computer", "Screenshot / Volume 60"),
            ("Files", "Open Downloads"),
            ("Memory", "Remember information / Recall information"),
            ("Email", "Draft an email"),
            ("Reminders", "Remind me in 10 minutes"),
            ("Identity", "Verify my identity"),
            ("Knowledge", "Explain machine learning"),
            ("Voice", "Stop / Mute yourself"),
            ("Session", "Logout / Exit")
        ]

        def render(query=""):
            query = query.casefold()
            items = []

            for category, example in commands:
                if query in (category + " " + example).casefold():
                    items.append(
                        "<h3>" + html.escape(category) +
                        "</h3><p>" + html.escape(example) +
                        "</p>"
                    )

            reference.setHtml(
                "".join(items) or "<p>No matching commands.</p>"
            )

        search.textChanged.connect(render)
        render()

    def present_prompt(self):
        import re

        if not self.running() or self.closing:
            return

        prompt = self.pending_prompt

        if prompt is None or prompt in (">> ", "Guest >> "):
            return

        if self.prompt_dialog is not None:
            return

        dialog = QDialog(self)
        self.prompt_dialog = dialog

        dialog.setWindowTitle("Ghost-141 | Secure workspace")
        dialog.setMinimumWidth(440)
        dialog.setWindowModality(Qt.WindowModality.WindowModal)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(28, 28, 28, 28)
        layout.setSpacing(14)

        title = QLabel("GHOST-141")
        title.setObjectName("logo")
        layout.addWidget(title)

        selected = []

        def choose(value):
            selected.append(value)
            dialog.accept()

        def option(label, value):
            button = QPushButton(label)
            button.setMinimumHeight(44)
            button.clicked.connect(
                lambda checked=False, v=value: choose(v)
            )
            layout.addWidget(button)

        clean = prompt.strip()
        lower = clean.lower()

        if clean == "Select:":
            self.guest_session = False
            self.clear_chat()
            self.heading(
                layout,
                "Welcome back",
                "Choose your personal profile to continue."
            )

            profiles = []

            for line in reversed(self.login_lines):
                match = re.match(r"^\s*\[(\d+)\]\s+(.+?)\s*$", line)

                if match:
                    number, name = match.groups()
                    if not any(p[0] == number for p in profiles):
                        profiles.append((number, name))

                if "GHOST-141 PROFESSIONAL" in line:
                    break

            for number, name in sorted(
                profiles, key=lambda p: int(p[0])
            ):
                option(name + "  |  Sign in", number)

            option("Create a new profile", "n")
            option("Continue as guest", "g")
            option("Exit application", "q")

        elif self.secret_prompt:
            self.heading(
                layout,
                "Secure authentication"
                if "pin" in lower else "Private credential",
                clean
            )

            field = QLineEdit()
            field.setEchoMode(QLineEdit.EchoMode.Password)
            field.setPlaceholderText("Enter securely")
            field.setMinimumHeight(46)
            layout.addWidget(field)

            submit = QPushButton("Continue")
            submit.setObjectName("primary")
            submit.clicked.connect(lambda: choose(field.text()))
            field.returnPressed.connect(lambda: choose(field.text()))
            layout.addWidget(submit)
            field.setFocus()

        elif re.search(r"\\[y/n\\]", lower):
            self.heading(layout, "Your preferences", clean)
            option("Yes, continue", "y")
            option("No, skip", "n")

        elif clean == "Select [1/2/3]:":
            self.heading(
                layout, "Preferred language",
                "Choose how Ghost-141 communicates."
            )
            option("English", "1")
            option("Hindi", "2")
            option("Automatic", "3")

        else:
            self.heading(layout, "Configure Ghost-141", clean)

            context = QLabel(
                "\\n".join(self.login_lines[-12:])
            )
            context.setTextFormat(Qt.TextFormat.PlainText)
            context.setWordWrap(True)
            context.setObjectName("muted")
            layout.addWidget(context)

            field = QLineEdit()
            field.setPlaceholderText("Enter your preference")
            layout.addWidget(field)

            submit = QPushButton("Continue")
            submit.setObjectName("primary")
            submit.clicked.connect(lambda: choose(field.text()))
            field.returnPressed.connect(lambda: choose(field.text()))
            layout.addWidget(submit)
            field.setFocus()

        cancel = QPushButton("Cancel session")
        cancel.clicked.connect(dialog.reject)
        layout.addWidget(cancel)

        result = dialog.exec()
        self.prompt_dialog = None

        if self.pending_prompt != prompt or not self.running():
            return

        if result == QDialog.DialogCode.Accepted and selected:
            self.answer(selected[0])
        else:
            self.process.closeWriteChannel()

    def heading(self, layout, title, subtitle=""):
        label = QLabel(title)
        label.setObjectName("heading")
        layout.addWidget(label)

        if subtitle:
            sub = QLabel(subtitle)
            sub.setWordWrap(True)
            sub.setObjectName("muted")
            layout.addWidget(sub)

    def action_button(self, title, command):
        button = QPushButton(title)

        button.clicked.connect(
            lambda checked=False, c=command:
            self.send_command(c)
        )

        self.command_buttons.append(button)

        return button

    def action_grid(self, layout, actions):
        grid = QGridLayout()
        grid.setSpacing(12)

        for i, (title, command) in enumerate(actions):
            button = self.action_button(
                title, command
            )
            button.setMinimumHeight(62)

            grid.addWidget(
                button, i // 2, i % 2
            )

        layout.addLayout(grid)

    def build_overview(self):
        _, layout = self.pages["Overview"]

        self.heading(
            layout,
            "Your intelligent workspace",
            "Welcome to Ghost-141. Your personal AI assistant."
        )

        self.orb = IntelligenceOrb()
        self.orb.setMinimumHeight(180)
        self.orb.setMaximumHeight(290)
        layout.addWidget(self.orb, 1)

        welcome = QLabel("How can I assist you today?")
        welcome.setObjectName("heading")
        welcome.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(welcome)

        hint = QLabel("Say your wake word or choose an action below.")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setObjectName("muted")
        layout.addWidget(hint)

        grid = QGridLayout()
        grid.setSpacing(10)

        actions = [
            ("Play music", "play "),
            ("Search the web", "search for "),
            ("Check weather", "weather in "),
            ("Draft an email", "draft email "),
            ("Open an application", "open "),
            ("Personal memory", "remember ")
        ]

        for i, (label, prefix) in enumerate(actions):
            button = QPushButton(label)
            button.setMinimumHeight(52)
            button.clicked.connect(
                lambda checked=False, p=prefix:
                self.prepare_command(p)
            )
            self.command_buttons.append(button)
            grid.addWidget(button, i // 3, i % 3)

        layout.addLayout(grid)

        self.orb_status = QLabel("OFFLINE")
        self.orb_status.setObjectName("orbStatus")
        self.orb_status.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        layout.addWidget(self.orb_status)

        cards = QHBoxLayout()

        self.status_cards = {}

        for title in (
            "Backend",
            "Authentication",
            "Voice mode"
        ):
            frame = QFrame()
            frame.setObjectName("card")

            card_layout = QVBoxLayout(frame)

            caption = QLabel(title)
            caption.setObjectName("muted")

            value = QLabel("Not connected")
            value.setWordWrap(True)

            card_layout.addWidget(caption)
            card_layout.addWidget(value)

            self.status_cards[title] = value

            cards.addWidget(frame)

        layout.addLayout(cards)

        self.last_response = QLabel(
            "Waiting for the assistant."
        )
        self.last_response.setWordWrap(True)
        self.last_response.setObjectName("response")

        layout.addWidget(self.last_response)

    def build_conversation(self):
        _, layout = self.pages["Conversation"]

        self.heading(
            layout,
            "Conversation",
            "Talk naturally with Ghost-141."
        )

        self.chat = QTextBrowser()
        self.chat.setOpenExternalLinks(False)
        layout.addWidget(self.chat, 1)

        clear = QPushButton("Clear conversation")
        clear.clicked.connect(self.clear_chat)
        layout.addWidget(clear)

    def build_media(self):
        _, layout = self.pages["Media center"]

        self.heading(
            layout,
            "Media center",
            "Find videos, songs and creator uploads."
        )

        self.media_query = QLineEdit()
        self.media_query.setPlaceholderText(
            "Song, video or creator name"
        )

        layout.addWidget(self.media_query)

        for title, prefix in (
            ("Play on YouTube", "play "),
            ("Search YouTube", "search "),
            ("Latest creator video", "play latest video of ")
        ):
            button = QPushButton(title)

            button.clicked.connect(
                lambda checked=False, p=prefix:
                self.media_action(p)
            )

            self.command_buttons.append(button)
            layout.addWidget(button)

        self.action_grid(layout, [
            ("Play / pause", "play pause media"),
            ("Next track", "next track"),
            ("Previous track", "previous track"),
            ("Stop assistant speech", "stop")
        ])

        self.media_status = QLabel(
            "No media operation reported."
        )
        self.media_status.setWordWrap(True)
        self.media_status.setObjectName("response")

        layout.addWidget(self.media_status)
        layout.addStretch()

    def build_system(self):
        _, layout = self.pages["System controls"]

        self.heading(
            layout,
            "System controls",
            "Quick access to supported Windows actions."
        )

        self.action_grid(layout, [
            ("Open Chrome", "open chrome"),
            ("Open Calculator", "open calculator"),
            ("Open Downloads", "open downloads"),
            ("Take screenshot", "screenshot"),
            ("Volume 30%", "volume 30"),
            ("Volume 70%", "volume 70"),
            ("Open Notepad", "open notepad"),
            ("Stop assistant speech", "stop")
        ])

        layout.addStretch()

    def build_memory(self):
        _, layout = self.pages["Memory"]

        self.heading(
            layout,
            "Personal memory",
            "Manage remembered information through the assistant."
        )

        self.memory_input = QLineEdit()
        self.memory_input.setPlaceholderText(
            "Information to remember or recall"
        )

        layout.addWidget(self.memory_input)

        for title, prefix in (
            ("Remember information", "remember "),
            ("Recall information", "what do you remember about "),
            ("Forget information", "forget ")
        ):
            button = QPushButton(title)

            button.clicked.connect(
                lambda checked=False, p=prefix:
                self.memory_action(p)
            )

            self.command_buttons.append(button)
            layout.addWidget(button)

        note = QLabel(
            "Memory operations use the existing backend. "
            "Any confirmation requested by the assistant "
            "will appear in the input area."
        )
        note.setWordWrap(True)
        note.setObjectName("muted")

        layout.addWidget(note)
        layout.addStretch()

    def build_voice(self):
        _, layout = self.pages["Voice settings"]

        self.heading(
            layout,
            "Voice intelligence",
            "Configure your personal listening preferences."
        )

        self.voice_info = QLabel(
            "Voice mode has not been reported."
        )
        self.voice_info.setObjectName("response")
        self.voice_info.setWordWrap(True)

        layout.addWidget(self.voice_info)

        info = QLabel(
            "Personal mode verifies your registered voice.\n\n"
            "Shared mode accepts commands from other speakers.\n\n"
            "Voice registration and mode selection are available "
            "during authenticated session startup."
        )
        info.setWordWrap(True)

        layout.addWidget(info)

        settings = QPushButton(
            "Restart to open voice settings"
        )

        settings.clicked.connect(
            self.restart_for_settings
        )

        self.command_buttons.append(settings)
        layout.addWidget(settings)

        layout.addStretch()

    def build_preferences(self):
        _, layout = self.pages["Preferences"]

        self.heading(
            layout,
            "Preferences",
            "Personalize your desktop experience."
        )

        layout.addWidget(QLabel("Appearance"))

        selector = QComboBox()
        selector.addItems([
            "Ghost Dark",
            "Arctic Light"
        ])

        selector.currentIndexChanged.connect(
            self.change_theme
        )

        layout.addWidget(selector)

        layout.addWidget(QLabel(
            "Closing the window ends the backend session. "
            "Use Minimize to tray to keep it running."
        ))

        self.action_grid(layout, [
            ("Mute assistant", "mute yourself"),
            ("Unmute assistant", "unmute"),
            ("Stop speech", "stop"),
            ("Open Calculator", "open calculator")
        ])

        about = QPushButton("About Ghost-141")

        about.clicked.connect(
            lambda: QMessageBox.information(
                self,
                "About",
                "GHOST-141 Professional Edition\n\n"
                "Developed by Jatin Verma, India\n"
                "Copyright (c) 2026 Jatin Verma.\n\n"
                "Python | PySide6 | Groq | Whisper"
            )
        )

        layout.addWidget(about)
        layout.addStretch()

    def build_logs(self):
        self.logs = QPlainTextEdit(self)
        self.logs.hide()
        self.logs.setReadOnly(True)
        self.logs.document().setMaximumBlockCount(1)

    def show_page(self, name):
        page, _ = self.pages[name]
        self.stack.setCurrentWidget(page)

        for title, button in self.navigation.items():
            button.setChecked(title == name)

    def change_theme(self, index):
        self.theme = DARK if index == 0 else LIGHT
        self.apply_theme()

    def apply_theme(self):
        t = self.theme

        self.setStyleSheet(f"""
            QWidget {{
                background: {t["bg"]};
                color: {t["text"]};
                font-family: "Segoe UI";
                font-size: 13px;
            }}

            QFrame#panel, QFrame#card {{
                background: {t["panel"]};
            }}

            QFrame#card {{
                border: 1px solid {t["border"]};
                border-radius: 10px;
            }}

            QLabel {{
                background: transparent;
            }}

            QLabel#logo {{
                font-size: 27px;
                font-weight: 700;
                color: {t["accent"]};
            }}

            QLabel#heading {{
                font-size: 25px;
                font-weight: 600;
            }}

            QLabel#muted {{
                color: {t["muted"]};
            }}

            QLabel#orbStatus {{
                font-size: 15px;
                font-weight: 600;
                color: {t["accent"]};
            }}

            QLabel#response {{
                padding: 16px;
                background: {t["panel"]};
                border-radius: 8px;
            }}

            QPushButton {{
                background: {t["field"]};
                border: 1px solid {t["border"]};
                border-radius: 7px;
                padding: 10px;
                min-height: 20px;
            }}

            QPushButton:hover {{
                border-color: {t["accent"]};
            }}

            QPushButton:disabled {{
                color: {t["muted"]};
                border-color: transparent;
            }}

            QPushButton#navigation {{
                text-align: left;
                border: none;
                background: transparent;
                padding: 12px;
            }}

            QPushButton#navigation:checked {{
                background: {t["field"]};
                color: {t["accent"]};
                font-weight: 600;
            }}

            QPushButton#primary {{
                background: {t["accent"]};
                color: {t["bg"]};
                font-weight: 700;
                padding-left: 25px;
                padding-right: 25px;
            }}

            QLineEdit, QComboBox {{
                background: {t["field"]};
                border: 1px solid {t["border"]};
                border-radius: 8px;
                padding: 10px;
            }}

            QTextBrowser, QPlainTextEdit {{
                background: {t["panel"]};
                border: 1px solid {t["border"]};
                border-radius: 8px;
                padding: 12px;
            }}

            QScrollBar:vertical {{
                background: {t["bg"]};
                width: 9px;
            }}

            QScrollBar::handle:vertical {{
                background: {t["border"]};
                border-radius: 4px;
                min-height: 25px;
            }}
        """)

        self.orb.color = t["accent"]

        self.render_chat()

    # =================================================
    # EXISTING PHASE 9 BACKEND BRIDGE
    # =================================================

    def start_backend(self):
        if self.running():
            return

        self.ready = False
        self.authenticated = False
        self.guest_session = False
        self.backend_failed = False
        self.login_lines.clear()
        self.command_panel.hide()
        self.pending_prompt = None
        self.secret_prompt = False
        self.wire_buffer = b""
        self.output_buffer = ""

        self.input.clear()

        self.process = QProcess(self)

        environment = (
            QProcessEnvironment.systemEnvironment()
        )

        environment.insert(
            "PYTHONIOENCODING", "utf-8"
        )
        environment.insert(
            "PYTHONUNBUFFERED", "1"
        )

        self.process.setProcessEnvironment(
            environment
        )

        self.process.setWorkingDirectory(
            str(ROOT)
        )

        self.process.setProcessChannelMode(
            QProcess.ProcessChannelMode.MergedChannels
        )

        self.process.readyReadStandardOutput.connect(
            self.read_backend
        )

        self.process.finished.connect(
            self.backend_finished
        )

        self.process.errorOccurred.connect(
            self.backend_error
        )

        executable = Path(sys.executable)

        if executable.name.lower() == "pythonw.exe":
            executable = executable.with_name(
                "python.exe"
            )

        self.process.start(
            str(executable),
            [
                "-u",
                str(ROOT / "desktop_session.py")
            ]
        )

        self.set_status("CONNECTING")
        self.update_controls()

    def running(self):
        return (
            self.process is not None
            and self.process.state()
            != QProcess.ProcessState.NotRunning
        )

    def read_backend(self):
        self.wire_buffer += bytes(
            self.process.readAllStandardOutput()
        )

        while b"\n" in self.wire_buffer:
            raw, self.wire_buffer = (
                self.wire_buffer.split(b"\n", 1)
            )

            line = raw.decode(
                "utf-8", errors="replace"
            )

            try:
                event = json.loads(line)

                if not isinstance(event, dict):
                    raise ValueError()

            except (ValueError, TypeError):
                event = {
                    "kind": "output",
                    "text": line + "\n"
                }

            self.handle_event(event)

    def handle_event(self, event):
        kind = event.get("kind")
        text = str(event.get("text", ""))

        if kind == "output":
            self.output_buffer += text

            while "\n" in self.output_buffer:
                line, self.output_buffer = (
                    self.output_buffer.split("\n", 1)
                )
                self.handle_line(line)

        elif kind == "prompt":
            if self.output_buffer:
                self.handle_line(self.output_buffer)
                self.output_buffer = ""

            self.pending_prompt = text

            self.secret_prompt = bool(
                event.get("secret", False)
            )

            self.input.clear()

            self.input.setEchoMode(
                QLineEdit.EchoMode.Password
                if self.secret_prompt
                else QLineEdit.EchoMode.Normal
            )

            self.prompt_label.setText(
                text or "Enter your response"
            )

            if self.secret_prompt:
                self.set_status("SECURE INPUT REQUIRED")

            elif not self.ready:
                self.set_status("AWAITING INPUT")

            if text == ">> ":
                self.command_panel.show()
                self.input.setFocus()
            elif text == "Guest >> ":
                self.guest_session = True
                self.command_panel.show()
                self.prompt_label.setText("Guest mode: time, date, help or back")
                self.input.setFocus()
            else:
                self.command_panel.hide()
                QTimer.singleShot(0, self.present_prompt)

        elif kind == "status":
            self.set_status(text)

        elif kind == "error":
            self.backend_failed = True
            self.logs.appendPlainText(text)
            self.last_response.setText(
                "The assistant encountered an error. Please restart."
            )
            self.set_status("BACKEND ERROR")

        elif kind == "finished":
            self.ready = False
            self.authenticated = False

        self.update_controls()

    def handle_line(self, line):
        line = line.strip()

        if not line:
            return

        self.logs.appendPlainText(line)

        if not self.ready:
            self.login_lines.append(line)
            self.login_lines = self.login_lines[-150:]

        if "[AUTH] Authentication successful." in line:
            self.authenticated = True

            self.status_cards[
                "Authentication"
            ].setText("Verified")

            self.profile_label.setText(
                "Authenticated session"
            )

        elif "[BRAIN] Authenticated session:" in line:
            name = line.split(":", 1)[1].strip()

            self.profile_label.setText(
                name + "\nAuthenticated session"
            )

        elif "Ready. Say the wake word" in line:
            self.ready = True
            self.command_panel.show()
            self.show_page("Overview")
            self.orb.active = True
            self.set_status("ASSISTANT READY")

            self.status_cards[
                "Backend"
            ].setText("Running")

        elif "[VOICE AI] Listening mode:" in line:
            mode = line.split(":")[-1].strip()

            self.status_cards[
                "Voice mode"
            ].setText(mode)

            self.voice_info.setText(
                "Current voice mode: " + mode
            )

        elif "[VOICE] Command recognized." in line:
            self.orb.activity = 80

        elif line.startswith("[MEDIA"):
            self.media_status.setText(line)
            self.orb.activity = 45

        if line.startswith("[GHOST-141]"):
            message = line.split("]", 1)[1].strip()

            if message.startswith("<-"):
                command = message[2:].strip()
                if command != self.last_user_command:
                    self.add_chat("YOU", command)
                self.last_user_command = None
            else:
                self.add_chat("GHOST-141", message)

                self.last_response.setText(message)
                self.orb.activity = 70

        elif line.startswith("[CONFIRM]"):
            self.add_chat(
                "GHOST-141",
                "Approval required: " + line.split("]", 1)[1].strip()
            )

        elif line.startswith("Proposed value:"):
            self.add_chat("GHOST-141", line)

        elif self.guest_session and line != "Guest >>":
            self.add_chat("GHOST-141", line)

    def set_status(self, text):
        self.header_status.setText(text)
        self.orb_status.setText(text)

    def add_chat(self, role, text):
        if role.upper() != "YOU":
            text = text.replace("\\n", "\n")
        self.chat_history.append((role, text))

        if len(self.chat_history) > 500:
            self.chat_history = (
                self.chat_history[-500:]
            )

        self.render_chat()

    def render_chat(self):
        t = self.theme
        fragments = []

        if not self.chat_history:
            self.chat.setHtml(
                '<p style="color:' + t["muted"] +
                ';text-align:center;">'
                'Your conversation starts here.</p>'
            )
            return

        for role, text in self.chat_history:
            user = role == "YOU"
            safe = html.escape(text).replace("\\n", "<br>")
            align = "right" if user else "left"
            background = t["field"] if user else t["panel"]
            name = "You" if user else "Ghost-141"

            fragments.append(
                f'<table width="100%" cellspacing="8">'
                f'<tr><td align="{align}">'
                f'<table width="78%" cellpadding="12" '
                f'bgcolor="{background}"><tr><td>'
                f'<span style="color:{t["accent"]};'
                f'font-weight:600;">{name}</span>'
                f'<p style="color:{t["text"]};">{safe}</p>'
                f'</td></tr></table>'
                f'</td></tr></table>'
            )

        self.chat.setHtml("".join(fragments))
        bar = self.chat.verticalScrollBar()
        bar.setValue(bar.maximum())

    def clear_chat(self):
        self.chat_history.clear()
        self.chat.clear()

    def submit(self):
        if self.pending_prompt is None:
            return

        value = self.input.text().strip()

        if not value:
            return

        command = self.pending_prompt in (">> ", "Guest >> ")

        if self.answer(value):
            self.input.clear()
            if command:
                self.last_user_command = value
                self.add_chat("YOU", value)
                self.show_page("Conversation")

    def answer(self, value):
        if not self.running():
            return False

        if self.pending_prompt is None:
            return False

        payload = json.dumps({
            "kind": "answer",
            "value": str(value)
        }) + "\n"

        result = self.process.write(
            payload.encode("utf-8")
        )

        if result < 0:
            return False

        self.pending_prompt = None
        self.secret_prompt = False

        self.input.setEchoMode(
            QLineEdit.EchoMode.Normal
        )

        self.prompt_label.setText(
            "Waiting for assistant..."
        )

        self.update_controls()

        return True

    def send_command(self, command):
        if not self.can_command():
            self.statusBar().showMessage(
                "Wait for the assistant command prompt.",
                4000
            )
            return

        if self.answer(command):
            self.last_user_command = command
            self.add_chat("YOU", command)
            self.show_page("Conversation")

    def can_command(self):
        return (
            self.running()
            and self.ready
            and self.authenticated
            and self.pending_prompt == ">> "
            and not self.secret_prompt
        )

    def media_action(self, prefix):
        query = self.media_query.text().strip()

        if query:
            self.send_command(
                prefix + query + " on YouTube"
            )

    def memory_action(self, prefix):
        value = self.memory_input.text().strip()

        if value:
            self.send_command(prefix + value)

    def restart_for_settings(self):
        if not self.can_command():
            return

        answer = QMessageBox.question(
            self,
            "Voice settings",
            "End the session? Start the assistant again "
            "and choose y when voice settings are offered."
        )

        if answer == QMessageBox.StandardButton.Yes:
            self.send_command("logout")

    def update_controls(self):
        running = self.running()

        enabled = (
            running
            and self.pending_prompt is not None
        )

        self.input.setEnabled(enabled)
        self.send_button.setEnabled(enabled)

        self.start_button.setEnabled(not running)

        for button in self.command_buttons:
            button.setEnabled(self.can_command())

    def backend_error(self, error):
        self.backend_failed = True
        self.logs.appendPlainText(
            self.process.errorString()
        )

        self.set_status("BACKEND ERROR")
        self.update_controls()

    def backend_finished(self, *args):
        self.ready = False
        self.authenticated = False
        self.pending_prompt = None
        self.secret_prompt = False

        self.input.clear()

        self.input.setEchoMode(
            QLineEdit.EchoMode.Normal
        )

        self.orb.active = False

        self.set_status("OFFLINE")

        self.status_cards[
            "Backend"
        ].setText("Stopped")

        self.status_cards[
            "Authentication"
        ].setText("Not authenticated")

        self.status_cards[
            "Voice mode"
        ].setText("Not connected")

        self.profile_label.setText(
            "GHOST-141\nPersonal assistant"
        )

        self.prompt_label.setText(
            "Select Start assistant to reconnect."
        )

        self.clear_chat()
        self.last_response.setText("Session ended.")
        self.media_status.setText("No active session.")
        self.command_panel.hide()
        self.guest_session = False

        if self.prompt_dialog:
            self.prompt_dialog.reject()

        if self.backend_failed:
            self.set_status("BACKEND ERROR")
            self.show_page("Overview")

        self.update_controls()

        if self.closing:
            self.close()

    # =================================================
    # SYSTEM TRAY AND SESSION LIFECYCLE
    # =================================================

    def setup_tray(self):
        self.tray = None

        if not QSystemTrayIcon.isSystemTrayAvailable():
            return

        self.tray = QSystemTrayIcon(
            self.icon, self
        )

        self.tray.setToolTip("Ghost-141")

        menu = QMenu(self)

        show_action = QAction(
            "Open Ghost-141", self
        )
        show_action.triggered.connect(
            self.restore_window
        )

        exit_action = QAction(
            "Exit Ghost-141", self
        )
        exit_action.triggered.connect(self.close)

        menu.addAction(show_action)
        menu.addAction(exit_action)

        self.tray.setContextMenu(menu)

        self.tray.activated.connect(
            self.tray_activated
        )

        self.tray.show()

    def tray_activated(self, reason):
        if reason == (
            QSystemTrayIcon.ActivationReason.Trigger
        ):
            self.restore_window()

    def restore_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def hide_to_tray(self):
        if self.tray:
            self.hide()
        else:
            self.showMinimized()

    def closeEvent(self, event):
        if not self.running():
            if self.tray:
                self.tray.hide()

            event.accept()
            return

        event.ignore()

        if self.closing:
            return

        answer = QMessageBox.question(
            self,
            "Exit Ghost-141",
            "End the assistant session and close?"
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.closing = True

        if self.can_command():
            self.answer("exit")
        else:
            self.process.closeWriteChannel()

        QTimer.singleShot(
            5000, self.force_close
        )

    def force_close(self):
        if self.running():
            self.process.kill()

        else:
            self.close()


def run():
    app = QApplication(sys.argv)

    app.setApplicationName(
        "Ghost-141 Professional"
    )

    app.setWindowIcon(application_icon())

    window = GhostProfessional()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    run()
