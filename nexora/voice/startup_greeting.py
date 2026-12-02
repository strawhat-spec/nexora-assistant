"""One-time spoken greeting when the user activates Voice Mode."""

STARTUP_GREETING_TEXT = "Nexora online!"
STARTUP_GREETING_LANGUAGE = "en"


def play_voice_activation_greeting(tts) -> None:
    """Use the installed English female Piper voice for Voice Mode activation."""
    tts.speak(
        STARTUP_GREETING_TEXT,
        STARTUP_GREETING_LANGUAGE,
        friendly=True,
    )
