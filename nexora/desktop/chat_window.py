import asyncio
import threading

from PyQt6.QtCore import (
    QObject, QThread, pyqtSignal, Qt, QTimer,
    QPropertyAnimation, QEasingCurve
)
from PyQt6.QtGui import QAction, QKeyEvent
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTextBrowser,
    QPlainTextEdit, QPushButton, QLabel, QFrame, QSizePolicy,
    QMenu, QMessageBox
)

from nexora.core.brain_router import BrainRouter
from nexora.core.config import settings
from nexora.core.memory import ConversationMemory
from nexora.core.engine_catalog import ENGINE_CATALOG
from nexora.voice.language_policy import voice_reply_instruction
from nexora.providers.ollama_provider import GenerationCancelled


class ChatWorker(QObject):
    finished = pyqtSignal(str)
    failed = pyqtSignal(str)
    cancelled = pyqtSignal()

    def __init__(self, router, conversation, cancel_event=None):
        super().__init__()
        self.router = router
        self.conversation = conversation
        self.cancel_event = cancel_event or threading.Event()

    def cancel(self):
        self.cancel_event.set()

    def run(self):
        try:
            result = asyncio.run(
                self.router.chat(
                    self.conversation,
                    cancel_event=self.cancel_event,
                )
            )
            if self.cancel_event.is_set():
                self.cancelled.emit()
            else:
                self.finished.emit(result)
        except GenerationCancelled:
            self.cancelled.emit()
        except Exception as exc:
            if self.cancel_event.is_set():
                self.cancelled.emit()
            else:
                self.failed.emit(str(exc))


class ComposerInput(QPlainTextEdit):
    """Compact multi-line composer: Enter sends, Shift+Enter adds a new line."""
    sendRequested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setPlaceholderText("Message Nexora…  Ask, build, explore.")
        self.setTabChangesFocus(False)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setMinimumHeight(34)
        self.setMaximumHeight(96)
        self.setFixedHeight(36)
        self.textChanged.connect(self._adjust_height)

    def keyPressEvent(self, event: QKeyEvent):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                super().keyPressEvent(event)
            else:
                self.sendRequested.emit()
            return
        super().keyPressEvent(event)

    def _adjust_height(self):
        doc_height = int(self.document().size().height()) + 12
        target = max(36, min(96, doc_height))
        self.setFixedHeight(target)


class AnimatedButton(QPushButton):
    """Uses lightweight Qt stylesheet hover states."""
    pass


class ChatWindow(QMainWindow):
    voice_mode_requested = pyqtSignal()
    voice_mode_ended = pyqtSignal()
    assistant_response_ready = pyqtSignal(str)
    voice_turn_failed = pyqtSignal()
    output_stop_requested = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Nexora — Personal AI Workspace")
        self.resize(1160, 760)
        self.setMinimumSize(900, 620)

        self.router = BrainRouter()
        self.memory = ConversationMemory(settings.memory_enabled)
        self.thread = None
        self.worker = None
        self._generation_cancel_event = None
        self.output_playing = False
        self.voice_active = False
        self.voice_paused = False
        self.active_engine = "Spark"
        self._thinking_dots = 0

        self.thinking_timer = QTimer(self)
        self.thinking_timer.setInterval(360)
        self.thinking_timer.timeout.connect(self._animate_thinking_label)

        root = QWidget()
        root.setObjectName("Root")
        outer = QHBoxLayout(root)
        outer.setContentsMargins(12, 12, 12, 12)
        outer.setSpacing(10)

        # Left workspace navigation.
        self.sidebar = QFrame()
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setFixedWidth(190)
        side = QVBoxLayout(self.sidebar)
        side.setContentsMargins(14, 18, 14, 14)
        side.setSpacing(12)

        brand = QLabel("NEXORA")
        brand.setObjectName("Brand")
        side.addWidget(brand)
        subtitle = QLabel("PERSONAL AI WORKSPACE")
        subtitle.setObjectName("SmallMuted")
        side.addWidget(subtitle)
        side.addSpacing(14)
        side.addWidget(self._nav_label("WORKSPACE"))
        side.addWidget(self._nav_item("◈   Conversation", active=True))
        side.addWidget(self._nav_item("▦   Projects"))
        side.addWidget(self._nav_item("☆   Favorites"))
        side.addSpacing(12)
        side.addWidget(self._nav_label("LIBRARY"))
        side.addWidget(self._nav_item("▤   Documents"))
        side.addWidget(self._nav_item("⌘   Code sessions"))
        side.addStretch(1)

        privacy = QLabel("●  LOCAL SESSION\nYour chat is stored locally.")
        privacy.setObjectName("PrivacyCard")
        privacy.setWordWrap(True)
        side.addWidget(privacy)

        # Main conversation workspace.
        center = QFrame()
        center.setObjectName("ConversationPanel")
        center_layout = QVBoxLayout(center)
        center_layout.setContentsMargins(20, 16, 20, 16)
        center_layout.setSpacing(12)

        header = QHBoxLayout()
        header_titles = QVBoxLayout()
        heading = QLabel("Conversation")
        heading.setObjectName("PageTitle")
        subheading = QLabel("A workspace for thinking, building and exploring.")
        subheading.setObjectName("Muted")
        header_titles.addWidget(heading)
        header_titles.addWidget(subheading)
        header.addLayout(header_titles)
        header.addStretch(1)

        self.engine_badge = QLabel("SPARK  ·  LOCAL")
        self.engine_badge.setObjectName("EngineBadge")
        header.addWidget(self.engine_badge)

        self.voice_button = AnimatedButton("Activate Voice Mode")
        self.voice_button.setObjectName("VoiceButton")
        self.voice_button.clicked.connect(self._request_voice_mode)
        header.addWidget(self.voice_button)
        center_layout.addLayout(header)

        self.chat = QTextBrowser()
        self.chat.setObjectName("ChatView")
        self.chat.setOpenExternalLinks(False)
        self.chat.document().setDocumentMargin(10)
        self.chat.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        center_layout.addWidget(self.chat, 1)

        self.thinking_label = QLabel("Nexora is thinking")
        self.thinking_label.setObjectName("ThinkingLabel")
        self.thinking_label.hide()
        center_layout.addWidget(self.thinking_label)

        # Rounded, two-row composer with the engine selector inside it.
        self.composer_frame = QFrame()
        self.composer_frame.setObjectName("ComposerFrame")
        composer_layout = QVBoxLayout(self.composer_frame)
        composer_layout.setContentsMargins(12, 7, 12, 7)
        composer_layout.setSpacing(4)
        self.composer_frame.setMinimumHeight(82)

        self.entry = ComposerInput()
        self.entry.setObjectName("MessageInput")
        self.entry.sendRequested.connect(self.send_message)
        composer_layout.addWidget(self.entry)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(7)

        self.plus_button = AnimatedButton("+")
        self.plus_button.setObjectName("ComposerIconButton")
        self.plus_button.setFixedSize(34, 30)
        self.plus_button.setToolTip("More conversation actions")
        self._build_plus_menu()
        self.plus_button.setMenu(self.plus_menu)
        toolbar.addWidget(self.plus_button)

        helper = QLabel("Shift + Enter for a new line")
        helper.setObjectName("ComposerHint")
        toolbar.addWidget(helper)
        toolbar.addStretch(1)

        self.engine_button = AnimatedButton("Spark  ▾")
        self.engine_button.setObjectName("EngineSelectButton")
        self.engine_button.setToolTip("Choose a Nexora AI engine")
        self._build_engine_menu()
        self.engine_button.setMenu(self.engine_menu)
        toolbar.addWidget(self.engine_button)

        self.composer_voice_button = AnimatedButton("Voice")
        self.composer_voice_button.setObjectName("ComposerVoiceButton")
        self.composer_voice_button.setToolTip(
            "Open the floating Voice Mode interface. Microphone integration is a later phase."
        )
        self.composer_voice_button.clicked.connect(self._request_voice_mode)
        toolbar.addWidget(self.composer_voice_button)

        self.send_button = AnimatedButton("↑")
        self.send_button.setObjectName("SendButton")
        self.send_button.setFixedSize(38, 30)
        self.send_button.setToolTip("Send message")
        self.send_button.clicked.connect(self._handle_send_or_stop)
        toolbar.addWidget(self.send_button)

        composer_layout.addLayout(toolbar)
        center_layout.addWidget(self.composer_frame)

        composer_note = QLabel(
            "Spark is connected locally  ·  Voice interface is available as a preview"
        )
        composer_note.setObjectName("SmallMuted")
        center_layout.addWidget(composer_note)

        # Right contextual panel.
        self.context_panel = QFrame()
        self.context_panel.setObjectName("ContextPanel")
        self.context_panel.setFixedWidth(205)
        context = QVBoxLayout(self.context_panel)
        context.setContentsMargins(14, 18, 14, 14)
        context.setSpacing(10)

        context_title = QLabel("CONTEXT")
        context_title.setObjectName("SectionLabel")
        context.addWidget(context_title)

        self.active_engine_card = self._context_card(
            "ACTIVE ENGINE", "Spark", self._spark_detail()
        )
        context.addWidget(self.active_engine_card)

        self.voice_context_card = self._context_card(
            "VOICE MODE", "Off", "Orb hidden"
        )
        context.addWidget(self.voice_context_card)

        context.addWidget(
            self._context_card("MEMORY", "Local SQLite", "Saved in this project")
        )
        context.addStretch(1)

        privacy_title = QLabel("PRIVACY BOUNDARY")
        privacy_title.setObjectName("SectionLabel")
        context.addWidget(privacy_title)
        privacy_text = QLabel(
            "No webcam access, background monitoring or system commands in this phase."
        )
        privacy_text.setObjectName("Muted")
        privacy_text.setWordWrap(True)
        context.addWidget(privacy_text)

        outer.addWidget(self.sidebar)
        outer.addWidget(center, 1)
        outer.addWidget(self.context_panel)
        self.setCentralWidget(root)

        self._apply_theme()

        # Initialize the scroll animation before restoring saved messages.
        self._scroll_animation = QPropertyAnimation(
            self.chat.verticalScrollBar(), b"value", self
        )
        self._scroll_animation.setDuration(180)
        self._scroll_animation.setEasingCurve(QEasingCurve.Type.OutCubic)

        self._restore_recent()

    def _spark_detail(self):
        return f"Ollama · {settings.ollama_model}"

    def _build_engine_menu(self):
        self.engine_menu = QMenu(self)
        self.engine_menu.setObjectName("EngineMenu")

        sections = [
            ("FREE ENGINES", ["Spark", "Core"]),
            ("PLUS ENGINES", ["Insight", "Forge", "Council"]),
            ("PRO ENGINE", ["Apex"]),
        ]

        for section_index, (section_title, engine_names) in enumerate(sections):
            if section_index:
                self.engine_menu.addSeparator()
            heading_action = QAction(section_title, self)
            heading_action.setEnabled(False)
            self.engine_menu.addAction(heading_action)

            for engine_name in engine_names:
                meta = ENGINE_CATALOG[engine_name]
                if engine_name == "Spark":
                    suffix = " · Connected"
                elif meta["tier"] == "Free":
                    suffix = " · Not connected"
                else:
                    suffix = " · Locked"
                action = QAction(f"{engine_name}{suffix}", self)
                action.setData(engine_name)
                action.triggered.connect(
                    lambda checked=False, name=engine_name: self._select_engine(name)
                )
                self.engine_menu.addAction(action)

    def _select_engine(self, engine_name):
        meta = ENGINE_CATALOG[engine_name]
        if meta.get("status") == "active_local":
            self.active_engine = engine_name
            self.engine_button.setText(f"{engine_name}  ▾")
            self.engine_badge.setText(f"{engine_name.upper()}  ·  LOCAL")
            self.active_engine_card.value_label.setText(engine_name)
            self.active_engine_card.detail_label.setText(self._spark_detail())
            return

        tier = meta["tier"]
        purpose = meta["purpose"]
        if tier == "Free":
            message = (
                f"{engine_name} is part of the Free engine lineup, but its provider "
                "connection has not been implemented yet. Spark remains the active engine."
            )
        else:
            message = (
                f"{engine_name} belongs to the {tier} tier. Its model routing and "
                "subscription access are planned, but are not connected in this standalone "
                "desktop build yet. Spark remains the active engine."
            )
        QMessageBox.information(
            self, f"{engine_name} · {purpose}", message
        )

    def _build_plus_menu(self):
        self.plus_menu = QMenu(self)
        self.plus_menu.setObjectName("ComposerMoreMenu")
        new_action = QAction("New conversation", self)
        new_action.triggered.connect(self._new_conversation)
        voice_action = QAction("Open Voice Mode", self)
        voice_action.triggered.connect(self._request_voice_mode)
        shortcuts_action = QAction("Keyboard shortcuts", self)
        shortcuts_action.triggered.connect(self._show_shortcuts)
        self.plus_menu.addAction(new_action)
        self.plus_menu.addAction(voice_action)
        self.plus_menu.addSeparator()
        self.plus_menu.addAction(shortcuts_action)

    def _new_conversation(self):
        answer = QMessageBox.question(
            self,
            "Start a new conversation?",
            "This clears the current local conversation history stored by Nexora. Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.memory.clear()
        self.chat.clear()

    def _show_shortcuts(self):
        QMessageBox.information(
            self,
            "Nexora keyboard shortcuts",
            "Enter  — Send message\n"
            "Shift + Enter  — New line\n"
            "The floating orb can be dragged while Voice Mode is active.",
        )

    def _animate_chat_scroll(self):
        scrollbar = self.chat.verticalScrollBar()
        self._scroll_animation.stop()
        self._scroll_animation.setStartValue(scrollbar.value())
        self._scroll_animation.setEndValue(scrollbar.maximum())
        self._scroll_animation.start()

    def _animate_thinking_label(self):
        self._thinking_dots = (self._thinking_dots % 3) + 1
        self.thinking_label.setText("Nexora is thinking" + "." * self._thinking_dots)

    def _show_thinking(self):
        self._thinking_dots = 0
        self._animate_thinking_label()
        self.thinking_label.show()
        self.thinking_timer.start()

    def _hide_thinking(self):
        self.thinking_timer.stop()
        self.thinking_label.hide()

    def _nav_label(self, text):
        label = QLabel(text)
        label.setObjectName("SectionLabel")
        return label

    def _nav_item(self, text, active=False):
        label = QLabel(text)
        label.setObjectName("NavActive" if active else "NavItem")
        label.setMinimumHeight(32)
        return label

    def _context_card(self, title, value, detail):
        card = QFrame()
        card.setObjectName("ContextCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(4)
        top = QLabel(title)
        top.setObjectName("SmallMuted")
        main = QLabel(value)
        main.setObjectName("ContextValue")
        sub = QLabel(detail)
        sub.setObjectName("SmallMuted")
        sub.setWordWrap(True)
        layout.addWidget(top)
        layout.addWidget(main)
        layout.addWidget(sub)
        card.value_label = main
        card.detail_label = sub
        return card

    def _apply_theme(self):
        self.setStyleSheet("""
            QMainWindow, QWidget#Root { background: #0a111d; color: #edf4ff; }
            QFrame#Sidebar, QFrame#ContextPanel {
                background: #101b2a; border: 1px solid #20334a; border-radius: 16px;
            }
            QFrame#ConversationPanel {
                background: #0e1928; border: 1px solid #20334a; border-radius: 16px;
            }
            QLabel#Brand { color: #f5f9ff; font-size: 22px; font-weight: 800; letter-spacing: 2px; }
            QLabel#PageTitle { color: #f4f8ff; font-size: 21px; font-weight: 700; }
            QLabel#Muted { color: #91a5bd; font-size: 11px; }
            QLabel#SmallMuted, QLabel#SectionLabel {
                color: #758ba5; font-size: 9px; font-weight: 700; letter-spacing: 1px;
            }
            QLabel#NavItem { color: #adbed2; padding: 7px; border-radius: 7px; }
            QLabel#NavActive {
                color: #eaf4ff; background: #1b3450; padding: 7px;
                border-radius: 7px; font-weight: 600;
            }
            QLabel#PrivacyCard {
                color: #91cdb8; background: #142b2b; border: 1px solid #245047;
                border-radius: 9px; padding: 10px; font-size: 10px;
            }
            QLabel#EngineBadge {
                color: #b9e0ff; background: #18334c; border: 1px solid #285579;
                border-radius: 9px; padding: 8px 10px; font-size: 10px; font-weight: 700;
            }
            QLabel#ContextValue { color: #edf5ff; font-size: 13px; font-weight: 700; }
            QFrame#ContextCard { background: #172538; border: 1px solid #263b54; border-radius: 10px; }
            QTextBrowser#ChatView {
                background: #0c1624; color: #e8f0fb; border: 1px solid #1d3047;
                border-radius: 13px; padding: 10px; font-size: 13px;
            }
            QFrame#ComposerFrame {
                background: #121f2f; border: 1px solid #304760; border-radius: 19px;
            }
            QFrame#ComposerFrame:focus-within { border: 1px solid #5d89b2; }
            QPlainTextEdit#MessageInput {
                background: transparent; border: 0; color: #f2f7ff;
                padding: 8px 7px; font-size: 13px; selection-background-color: #37628b;
            }
            QLabel#ComposerHint { color: #70869f; font-size: 10px; padding-left: 4px; }
            QLabel#ThinkingLabel { color: #9cb4ce; font-size: 11px; padding-left: 6px; }
            QPushButton#SendButton {
                background: #d9edff; color: #122235; border: 0;
                border-radius: 17px; font-size: 21px; font-weight: 800;
            }
            QPushButton#SendButton:hover { background: #ffffff; }
            QPushButton#SendButton[stopping="true"] {
                background: #f1c7c7; color: #4a2020;
            }
            QPushButton#EngineSelectButton {
                background: #203a55; color: #d8edff; border: 1px solid #3b5d7e;
                border-radius: 9px; padding: 7px 11px; font-weight: 700;
            }
            QPushButton#EngineSelectButton:hover { background: #294968; border-color: #6794bd; }
            QPushButton#ComposerIconButton {
                background: #1b2d42; color: #d4e7f8; border: 1px solid #304b67;
                border-radius: 16px; font-size: 19px; font-weight: 500;
            }
            QPushButton#ComposerIconButton:hover { background: #29435f; }
            QPushButton#ComposerVoiceButton, QPushButton#VoiceButton {
                background: #183b52; color: #c5eaff; border: 1px solid #2d6587;
                border-radius: 9px; padding: 8px 11px; font-weight: 600;
            }
            QPushButton#ComposerVoiceButton:hover, QPushButton#VoiceButton:hover {
                background: #24516d; border-color: #5e9bc1;
            }
            QMenu#EngineMenu, QMenu#ComposerMoreMenu {
                background: #152438; color: #edf4ff; border: 1px solid #35516e;
                padding: 6px; border-radius: 10px;
            }
            QMenu#EngineMenu::item, QMenu#ComposerMoreMenu::item {
                padding: 9px 18px; border-radius: 6px;
            }
            QMenu#EngineMenu::item:selected, QMenu#ComposerMoreMenu::item:selected {
                background: #294663;
            }
            QMenu#EngineMenu::item:disabled { color: #71869f; }
            QPushButton:disabled { background: #334255; color: #93a2b5; }
        """)

    @staticmethod
    def _escape(text):
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace("\n", "<br>")
        )

    def _append_message(self, role, content):
        safe = self._escape(content)
        if role == "user":
            label = "You"
            label_color = "#CFE4F8"
        else:
            label = "Nexora"
            label_color = "#F2F7FF"

        html = (
            "<div style='margin:10px 0 14px 0;'>"
            f"<div style='color:{label_color}; font-weight:700; font-size:12px; margin-bottom:2px;'>"
            f"{label}</div>"
            f"<div style='color:#E8F0FB; font-size:13px; line-height:1.45;'>"
            f"{safe}</div>"
            "</div>"
        )
        self.chat.append(html)
        self._animate_chat_scroll()
        self.chat.verticalScrollBar().setValue(
            self.chat.verticalScrollBar().maximum()
        )

    def _restore_recent(self):
        for item in self.memory.recent(16):
            self._append_message(item["role"], item["content"])

    def _request_voice_mode(self):
        if self.voice_active:
            self.voice_mode_ended.emit()
        else:
            self.voice_mode_requested.emit()

    def set_voice_mode(self, active: bool, paused: bool = False):
        self.voice_active = active
        self.voice_paused = paused
        if not active:
            self.voice_button.setText("Activate Voice Mode")
            self.composer_voice_button.setText("Voice")
            self.voice_context_card.value_label.setText("Off")
            self.voice_context_card.detail_label.setText("Orb hidden")
        else:
            self.voice_button.setText("End Voice Mode")
            self.composer_voice_button.setText("Voice active")
            self.voice_context_card.value_label.setText(
                "Paused" if paused else "Active"
            )
            self.voice_context_card.detail_label.setText(
                "Paused · microphone closed" if paused else "Starting local voice system…"
            )

    def set_voice_paused(self, paused: bool):
        self.set_voice_mode(True, paused)

    def set_voice_status(self, status: str):
        if self.voice_active:
            self.voice_context_card.detail_label.setText(status)

    def send_voice_message(self, text: str, language: str = "en") -> bool:
        return self._submit_message(
            text, from_voice=True, voice_language=language
        )

    def _show_stop_button(self, tooltip: str):
        self.send_button.setText("■")
        self.send_button.setProperty("stopping", True)
        self.send_button.style().unpolish(self.send_button)
        self.send_button.style().polish(self.send_button)
        self.send_button.setToolTip(tooltip)
        self.send_button.setEnabled(True)

    def _show_send_button(self):
        self.send_button.setText("↑")
        self.send_button.setProperty("stopping", False)
        self.send_button.style().unpolish(self.send_button)
        self.send_button.style().polish(self.send_button)
        self.send_button.setToolTip("Send message")
        self.send_button.setEnabled(True)

    def _handle_send_or_stop(self):
        if self.thread is not None:
            self.stop_generation()
        elif self.output_playing:
            self.output_stop_requested.emit()
        else:
            self.send_message()

    def set_output_playing(self, playing: bool):
        """Show the same Stop control while Nexora is speaking aloud."""
        self.output_playing = bool(playing)
        if self.thread is None:
            if self.output_playing:
                self._show_stop_button("Stop voice output")
            else:
                self._show_send_button()

    def _set_generation_controls(self, generating: bool):
        if generating:
            self._show_stop_button("Stop generating response")
            self.entry.setEnabled(False)
        else:
            if self.output_playing:
                self._show_stop_button("Stop voice output")
            else:
                self._show_send_button()
            self.entry.setEnabled(True)

    def stop_generation(self):
        """Cancel the active Ollama request, not just the thinking animation."""
        if self.thread is None or self._generation_cancel_event is None:
            return
        if self._generation_cancel_event.is_set():
            return

        self._generation_cancel_event.set()
        if self.worker is not None:
            self.worker.cancel()

        self.send_button.setEnabled(False)
        self.send_button.setText("…")
        self.send_button.setToolTip("Stopping response…")
        self.thinking_label.setText("Stopping response…")

    def send_message(self):
        self._submit_message(self.entry.toPlainText().strip(), from_voice=False)

    def _submit_message(
        self, text: str, from_voice: bool = False,
        voice_language: str | None = None,
    ) -> bool:
        text = (text or "").strip()
        if not text or self.thread is not None:
            return False

        if not from_voice:
            self.entry.clear()
        self._append_message("user", text)
        self.memory.add("user", text)

        self._generation_cancel_event = threading.Event()
        self._set_generation_controls(True)
        self._show_thinking()

        conversation = self.memory.recent(16)
        if from_voice:
            # This instruction is request-scoped; it is not saved to SQLite.
            conversation.insert(
                0,
                {
                    "role": "system",
                    "content": voice_reply_instruction(voice_language, text),
                },
            )
        self.thread = QThread()
        self.worker = ChatWorker(
            self.router, conversation, self._generation_cancel_event
        )
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self._on_reply)
        self.worker.failed.connect(self._on_error)
        self.worker.cancelled.connect(self._on_cancelled)
        self.worker.finished.connect(self.thread.quit)
        self.worker.failed.connect(self.thread.quit)
        self.worker.cancelled.connect(self.thread.quit)
        self.thread.finished.connect(self._cleanup_worker)
        self.thread.start()
        return True

    def _finish_generation_ui(self):
        self._set_generation_controls(False)
        self._generation_cancel_event = None
        self.entry.setFocus()

    def _on_reply(self, reply):
        if (
            self._generation_cancel_event is not None
            and self._generation_cancel_event.is_set()
        ):
            self._on_cancelled()
            return
        self._hide_thinking()
        self.memory.add("assistant", reply)
        self._append_message("assistant", reply)
        self.assistant_response_ready.emit(reply)
        self._finish_generation_ui()

    def _on_error(self, message):
        self._hide_thinking()
        self._append_message("assistant", f"Local AI error: {message}")
        self.voice_turn_failed.emit()
        self._finish_generation_ui()

    def _on_cancelled(self):
        self._hide_thinking()
        self._append_message("assistant", "Response stopped.")
        self.voice_turn_failed.emit()
        self._finish_generation_ui()

    def _cleanup_worker(self):
        if self.worker is not None:
            self.worker.deleteLater()
        if self.thread is not None:
            self.thread.deleteLater()
        self.thread = None
        self.worker = None
        if self._generation_cancel_event is not None and self._generation_cancel_event.is_set():
            self._generation_cancel_event = None
        if not self.send_button.isEnabled():
            self._set_generation_controls(False)

    def closeEvent(self, event):
        self.thinking_timer.stop()
        super().closeEvent(event)
