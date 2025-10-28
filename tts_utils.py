# tts_utils.py
import os
from gtts import gTTS
from tempfile import NamedTemporaryFile

def synthesize_to_mp3(text: str, lang: str = "en") -> bytes:
    """
    Convert text into speech (MP3 bytes) using Google Text-to-Speech (gTTS).

    Args:
        text (str): Text to convert into speech.
        lang (str): Language code (default: English = 'en').

    Returns:
        bytes: MP3 audio content as bytes.
    """
    if not text or not text.strip():
        raise ValueError("⚠️ synthesize_to_mp3() called with empty text.")

    try:
        tts = gTTS(text=text.strip(), lang=lang)
        with NamedTemporaryFile(suffix=".mp3", delete=True) as tmp:
            tts.save(tmp.name)
            tmp.seek(0)
            data = tmp.read()
        return data

    except Exception as e:
        print(f"❌ [TTS ERROR] Failed to synthesize text: {e}")
        # Return a silent MP3 fallback if needed
        return b""
