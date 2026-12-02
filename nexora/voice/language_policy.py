"""Nexora's deliberately limited voice-language policy."""

SUPPORTED_VOICE_LANGUAGES = frozenset({"en", "ur", "hi"})
MIN_SUPPORTED_PROBABILITY = 0.10
MIN_RELATIVE_PROBABILITY = 0.70

ASR_PROMPTS = {
    "en": (
        "Transcribe English speech. The speaker may naturally mix English with "
        "Urdu or Hindi. Preserve the original words; do not translate."
    ),
    "ur": (
        "Transcribe Pakistani Urdu speech, possibly mixed with English or Hindi. "
        "Roman Urdu may be spoken using Latin letters, for example: aap kaisay "
        "hain, mujhe batao, kya ho raha hai. Prefer Roman/Latin script for "
        "Urdu words, preserve English words, and do not translate."
    ),
    "hi": (
        "Transcribe Hindi speech, possibly mixed with English or Urdu. Roman Hindi "
        "may be spoken using Latin letters, for example: aap kaise hain, mujhe "
        "batao, kya ho raha hai. Preserve English words; do not translate."
    ),
}


def select_supported_language(
    detected_language: str | None,
    detected_probability: float | None,
    all_language_probs,
) -> str | None:
    """Return only en/ur/hi; allow close supported alternatives to bad detections."""
    detected = (detected_language or "").strip().lower().split("-")[0]
    if detected in SUPPORTED_VOICE_LANGUAGES:
        return detected

    probabilities = {}
    for item in all_language_probs or ():
        try:
            code, probability = item
            code = str(code).strip().lower().split("-")[0]
            if code in SUPPORTED_VOICE_LANGUAGES:
                probabilities[code] = max(
                    probabilities.get(code, 0.0), float(probability)
                )
        except (TypeError, ValueError):
            continue

    if not probabilities:
        return None

    best_language, best_probability = max(
        probabilities.items(), key=lambda pair: pair[1]
    )
    try:
        detected_probability = float(detected_probability or 0.0)
    except (TypeError, ValueError):
        detected_probability = 0.0

    required_probability = max(
        MIN_SUPPORTED_PROBABILITY,
        detected_probability * MIN_RELATIVE_PROBABILITY,
    )
    if best_probability < required_probability:
        return None
    return best_language


def asr_prompt_for_language(language: str | None) -> str:
    code = (language or "en").strip().lower().split("-")[0]
    return ASR_PROMPTS.get(code, ASR_PROMPTS["en"])


def voice_reply_instruction(language: str | None, transcript: str) -> str:
    """Create a per-turn system instruction without storing it in chat history."""
    code = (language or "en").strip().lower().split("-")[0]
    if code not in SUPPORTED_VOICE_LANGUAGES:
        code = "en"

    text = transcript or ""
    has_urdu_script = any("\u0600" <= char <= "\u06FF" for char in text)
    has_devanagari = any("\u0900" <= char <= "\u097F" for char in text)

    if has_urdu_script:
        script_rule = "Use Urdu script for Urdu words."
    elif has_devanagari:
        script_rule = "Use Devanagari script for Hindi words."
    elif code == "ur":
        script_rule = "Use Roman Urdu (Latin letters) for Urdu words."
    elif code == "hi":
        script_rule = "Use Roman Hindi (Latin letters) for Hindi words."
    else:
        script_rule = "Use English in Latin letters, preserving any Roman Urdu or Roman Hindi phrases."

    language_name = {"en": "English", "ur": "Urdu", "hi": "Hindi"}[code]
    return (
        "VOICE-MODE LANGUAGE RULES FOR THIS TURN:\n"
        f"- The detected primary spoken language is {language_name}.\n"
        "- You may use only English, Urdu, Hindi, or a natural mixture of these three.\n"
        "- Match the user's language and natural code-switching; do not translate unless asked.\n"
        f"- {script_rule}\n"
        "- Never reply in Greek, Spanish, or another unsupported language.\n"
        "- If the language is unclear, use simple English rather than guessing another language."
    )
