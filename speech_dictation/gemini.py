import base64
import time

from . import messages
from . import net
from . import textproc
from .batch import BatchSession, wav

URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
MODEL = "gemini-transcribe-1"
MAX_TERMS = 1000


class GeminiSession(BatchSession):
    """Sends the recording to Gemini Transcribe once it ends."""

    missing_key = messages.API_KEY_MISSING

    def __init__(self, api_key, language="", trim=True, vocabulary=""):
        super().__init__(api_key, trim)
        self._language = (language or "").strip()
        self._words = textproc.words_of(vocabulary)[:MAX_TERMS]

    def transcribe(self, pcm):
        # Smart mode leaves out filler words, as Gemini Live does.
        config = {"mode": "smart"}
        if self._language:
            config["language_codes"] = [self._language]
        if self._words:
            config["custom_vocabulary"] = self._words
        payload = {
            "model": MODEL,
            "input": [{"type": "audio", "mime_type": "audio/wav",
                       "data": base64.b64encode(wav(pcm)).decode("ascii")}],
            "generation_config": {"transcription_config": config},
            "store": False,
        }
        started = time.monotonic()
        try:
            data = net.post_json("gemini", URL, payload, {"x-goog-api-key": self._key}, timeout=60)
        except RuntimeError:
            self._log(MODEL, pcm, started)
            raise
        text = _text(data)
        self._log(MODEL, pcm, started, text)
        return text


def _text(data):
    pieces = []
    for step in data.get("steps") or []:
        for part in step.get("content") or []:
            if isinstance(part, dict) and part.get("text"):
                pieces.append(part["text"])
    return "".join(pieces).strip()
