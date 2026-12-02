import sys

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

from nexora.desktop.chat_window import ChatWindow
from nexora.desktop.floating_orb import FloatingOrb
from nexora.voice.voice_controller import VoiceController
from nexora.voice.female_tts import LocalFemaleTTS
from nexora.voice.startup_greeting import play_voice_activation_greeting


def run():
    app = QApplication(sys.argv)
    app.setApplicationName("Nexora")
    app.setQuitOnLastWindowClosed(True)

    window = ChatWindow()
    voice = VoiceController()
    female_tts = LocalFemaleTTS()
    current_language = {"code": "en"}
    activation_greeting_active = {"value": False}
    voice_started = {"value": False}

    orb = FloatingOrb(
        on_toggle=lambda: toggle_voice_pause(),
        on_open_chat=lambda: show_chat(),
        on_end_voice=lambda: end_voice_mode(),
    )

    def show_chat():
        window.showNormal()
        window.raise_()
        window.activateWindow()

    def keep_orb_on_top():
        if orb.isVisible():
            orb.raise_()

    def start_voice_mode():
        if orb.isVisible():
            return
        activation_greeting_active["value"] = True
        voice_started["value"] = False
        orb.set_paused(False)
        orb.set_status("Nexora online")
        orb.show()
        orb.raise_()
        window.set_voice_mode(True, False)
        window.set_voice_status("Nexora online · preparing local voice system…")
        window.set_output_playing(True)
        # Do not open the microphone while the greeting is playing. The mic
        # starts only after playback finishes, preventing speaker echo.
        play_voice_activation_greeting(female_tts)

    def toggle_voice_pause():
        if not orb.isVisible():
            return
        next_paused = not orb.paused
        orb.set_paused(next_paused)
        if next_paused:
            if activation_greeting_active["value"]:
                activation_greeting_active["value"] = False
            female_tts.stop()
            window.set_output_playing(False)
            if voice_started["value"]:
                voice.pause()
                voice.set_processing(False)
            window.set_voice_status("Paused · microphone closed")
        else:
            if voice_started["value"]:
                voice.resume()
            else:
                voice.start()
                voice_started["value"] = True
            orb.set_status("Listening")
            window.set_voice_status("Resuming microphone…")
        window.set_voice_paused(next_paused)

    def end_voice_mode():
        activation_greeting_active["value"] = False
        voice_started["value"] = False
        voice.stop()
        female_tts.stop()
        window.set_output_playing(False)
        orb.hide()
        window.set_voice_mode(False)

    def handle_transcript(text: str, language: str):
        current_language["code"] = language or "en"
        window.set_voice_status(
            f"Recognized · {language.upper()} · sending to Nexora"
        )
        if not window.send_voice_message(text, language):
            voice.set_processing(False)

    def speak_assistant_reply(text: str):
        if not orb.isVisible() or orb.paused:
            voice.set_processing(False)
            return
        orb.set_status("Preparing female voice")
        window.set_output_playing(True)
        female_tts.speak(text, current_language["code"])

    def on_tts_finished():
        if activation_greeting_active["value"]:
            activation_greeting_active["value"] = False
            window.set_output_playing(False)
            if orb.isVisible() and not orb.paused:
                voice.start()
                voice_started["value"] = True
            return
        window.set_output_playing(False)
        if orb.isVisible() and not orb.paused:
            orb.set_status("Listening")
            window.set_voice_status("Listening · local microphone active")
        voice.set_processing(False)

    def on_tts_error(message: str):
        if activation_greeting_active["value"]:
            activation_greeting_active["value"] = False
            window.set_output_playing(False)
            if orb.isVisible() and not orb.paused:
                # A missing greeting voice must not prevent Voice Mode from
                # starting; report the issue and continue with recognition.
                window.set_voice_status(
                    "Greeting unavailable · starting voice recognition…"
                )
                voice.start()
                voice_started["value"] = True
            return
        window.set_output_playing(False)
        window.set_voice_status("Female voice unavailable: " + message)
        if orb.isVisible() and not orb.paused:
            orb.set_status("Voice output unavailable")
        voice.set_processing(False)

    def on_voice_error(message: str):
        window.set_voice_status(message)
        if orb.isVisible():
            orb.set_status("Voice input unavailable")

    def on_voice_status(status: str):
        window.set_voice_status(status)
        if orb.isVisible() and not orb.paused:
            orb.set_status(status)

    voice.transcript_ready.connect(handle_transcript)
    voice.status_changed.connect(on_voice_status)
    voice.error.connect(on_voice_error)

    female_tts.playback_finished.connect(on_tts_finished)
    def on_tts_status(status: str):
        # Keep activation-greeting status separate from microphone status.
        if activation_greeting_active["value"]:
            return
        window.set_voice_status(status)
        if orb.isVisible() and not orb.paused:
            orb.set_status(status)

    female_tts.status_changed.connect(on_tts_status)
    female_tts.error.connect(on_tts_error)

    def stop_voice_output():
        was_activation_greeting = activation_greeting_active["value"]
        if was_activation_greeting:
            activation_greeting_active["value"] = False
        female_tts.stop()
        window.set_output_playing(False)
        if orb.isVisible() and not orb.paused:
            if was_activation_greeting and not voice_started["value"]:
                voice.start()
                voice_started["value"] = True
            else:
                voice.set_processing(False)
                orb.set_status("Listening")
                window.set_voice_status("Listening · local microphone active")

    window.output_stop_requested.connect(stop_voice_output)
    window.assistant_response_ready.connect(speak_assistant_reply)
    window.voice_turn_failed.connect(lambda: voice.set_processing(False))

    orb_keepalive = QTimer()
    orb_keepalive.setInterval(900)
    orb_keepalive.timeout.connect(keep_orb_on_top)
    orb_keepalive.start()

    window.voice_mode_requested.connect(start_voice_mode)
    window.voice_mode_ended.connect(end_voice_mode)
    window.show()
    orb.hide()

    app.aboutToQuit.connect(voice.stop)
    app.aboutToQuit.connect(female_tts.stop)
    app.aboutToQuit.connect(orb.close)
    sys.exit(app.exec())
