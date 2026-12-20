"""Optional, pre-generated multilingual IVR prompt audio cache."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Any
from urllib.parse import quote
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

PROJECT_ROOT = Path(__file__).resolve().parents[2]
STATIC_ROOT = PROJECT_ROOT / "frontend" / "static"


class VoiceAudioError(RuntimeError):
    """A safe, user-readable synthesis failure without request credentials."""

    def __init__(self, reason: str, message: str):
        super().__init__(message)
        self.reason = reason
        self.safe_message = message


def _request_audio(request: Request, *, timeout_seconds: float, retries: int) -> bytes:
    last_error: Exception | None = None
    for _attempt in range(max(0, retries) + 1):
        try:
            with urlopen(request, timeout=max(0.1, timeout_seconds)) as response:
                audio_bytes = response.read()
            if not audio_bytes:
                raise VoiceAudioError("empty_response", "ElevenLabs returned empty audio. Try again.")
            return audio_bytes
        except HTTPError as error:
            if error.code in {401, 403}:
                error.close()
                raise VoiceAudioError(
                    "invalid_api_key", "ElevenLabs rejected the API credentials. Check ELEVENLABS_API_KEY."
                ) from None
            if error.code == 429:
                error.close()
                raise VoiceAudioError(
                    "rate_limited", "ElevenLabs is rate-limiting audio requests. Please try again shortly."
                ) from None
            if 400 <= error.code < 500:
                error.close()
                raise VoiceAudioError(
                    "request_rejected", "ElevenLabs could not process this audio request. Check the voice and model settings."
                ) from None
            error.close()
            last_error = error
        except (URLError, TimeoutError, OSError) as error:
            last_error = error
    raise VoiceAudioError(
        "network_error", "ElevenLabs audio is temporarily unavailable. Use the text or device speech fallback."
    ) from last_error
LANGUAGES = ("bn", "hi", "en")
PROMPTS: dict[str, dict[str, str]] = {
    "welcome": {
        "bn": "PulseLine-এ স্বাগতম। স্বাস্থ্যসেবা খুঁজতে আপনার ভাষা বেছে নিন।",
        "hi": "PulseLine में आपका स्वागत है। स्वास्थ्य सेवा खोजने के लिए अपनी भाषा चुनें।",
        "en": "Welcome to PulseLine. Choose your language to find nearby healthcare.",
    },
    "language_selection": {
        "bn": "বাংলার জন্য এক চাপুন, হিন্দির জন্য দুই চাপুন, ইংরেজির জন্য তিন চাপুন।",
        "hi": "हिंदी के लिए एक दबाएं, बंगाली के लिए दो दबाएं, अंग्रेज़ी के लिए तीन दबाएं।",
        "en": "Press one for English, two for Bengali, or three for Hindi.",
    },
    "booking_confirmation": {
        "bn": "আপনার অনুরোধটি কাছের স্বাস্থ্যসেবা কেন্দ্রে পাঠানো হয়েছে। একজন প্রতিনিধি শীঘ্রই যোগাযোগ করবেন।",
        "hi": "आपका अनुरोध पास के स्वास्थ्य केंद्र को भेज दिया गया है। एक प्रतिनिधि जल्द आपसे संपर्क करेगा।",
        "en": "Your request has been sent to a nearby care provider. A representative will contact you soon.",
    },
    "error_retry": {
        "bn": "দুঃখিত, অনুরোধটি সম্পূর্ণ করা যায়নি। অনুগ্রহ করে আবার চেষ্টা করুন।",
        "hi": "क्षमा करें, अनुरोध पूरा नहीं हुआ। कृपया फिर से कोशिश करें।",
        "en": "Sorry, the request could not be completed. Please try again.",
    },
}


def prompt_text(language: str, prompt_key: str) -> str:
    """Return a configured localized prompt or raise ValueError for unknown keys."""
    language = language.strip().lower()
    if language not in LANGUAGES or prompt_key not in PROMPTS:
        raise ValueError("Unsupported IVR language or prompt key")
    return PROMPTS[prompt_key][language]


def normalize_readout_text(text: str) -> str:
    """Normalize whitespace and Unicode before building a cache key."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip()


def readout_cache_path(
    text: str,
    language: str,
    voice_id: str,
    *,
    cache_dir: Path,
) -> Path:
    language = language.strip().lower()
    if language not in LANGUAGES:
        raise ValueError("Unsupported voice language")
    normalized = normalize_readout_text(text)
    if not normalized or len(normalized) > 1200:
        raise ValueError("Readout text must contain 1 to 1200 characters")
    key = hashlib.sha256(
        f"{normalized}\0{language}\0{voice_id.strip()}".encode("utf-8")
    ).hexdigest()
    return Path(cache_dir) / f"{key}.mp3"


def get_or_create_readout(
    text: str,
    language: str,
    *,
    api_key: str,
    voice_id: str,
    cache_dir: Path,
    model_id: str = "eleven_multilingual_v2",
    output_format: str = "mp3_44100_128",
    timeout_seconds: float = 1.5,
    retries: int = 1,
) -> tuple[Path, bool]:
    """Return cached MP3 or synthesize one with ElevenLabs."""
    if not api_key.strip() or not voice_id.strip():
        raise VoiceAudioError(
            "missing_credentials", "Set ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID to enable ElevenLabs audio."
        )
    path = readout_cache_path(text, language, voice_id, cache_dir=cache_dir)
    if path.is_file() and path.stat().st_size:
        return path, False

    model_id = model_id.strip() or "eleven_multilingual_v2"
    output_format = output_format.strip() or "mp3_44100_128"
    endpoint = (
        "https://api.elevenlabs.io/v1/text-to-speech/"
        f"{quote(voice_id.strip(), safe='')}?output_format={quote(output_format, safe='')}"
    )
    body = json.dumps(
        {"text": normalize_readout_text(text), "model_id": model_id},
        ensure_ascii=False,
    ).encode("utf-8")
    req = Request(
        endpoint,
        data=body,
        headers={
            "xi-api-key": api_key,
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    audio_bytes = _request_audio(
        req, timeout_seconds=timeout_seconds, retries=retries
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(".mp3.tmp")
    try:
        temp_path.write_bytes(audio_bytes)
        temp_path.replace(path)
    finally:
        temp_path.unlink(missing_ok=True)
    return path, True


def prompt_digest(
    language: str,
    prompt_key: str,
    *,
    voice_id: str,
    model_id: str,
    output_format: str = "mp3_44100_128",
) -> str:
    """Hash all synthesis inputs so changed text/config gets a new cache file."""
    payload = {
        "language": language.strip().lower(),
        "prompt_key": prompt_key,
        "text": prompt_text(language, prompt_key),
        "voice_id": voice_id,
        "model_id": model_id,
        "output_format": output_format,
    }
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()[:16]


def prompt_audio_path(
    language: str,
    prompt_key: str,
    *,
    voice_id: str,
    model_id: str,
    output_format: str = "mp3_44100_128",
    static_root: Path = STATIC_ROOT,
) -> Path:
    """Resolve the content-addressed static path for a prompt."""
    language = language.strip().lower()
    if language not in LANGUAGES or prompt_key not in PROMPTS:
        raise ValueError("Unsupported IVR language or prompt key")
    digest = prompt_digest(
        language,
        prompt_key,
        voice_id=voice_id,
        model_id=model_id,
        output_format=output_format,
    )
    return Path(static_root) / "audio" / "ivr" / language / f"{prompt_key}-{digest}.mp3"


def resolve_voice_prompt(
    language: str,
    prompt_key: str,
    *,
    voice_id: str,
    model_id: str,
    output_format: str = "mp3_44100_128",
    static_root: Path = STATIC_ROOT,
) -> dict[str, Any]:
    """Return an asset path or an explicit non-error speech fallback signal."""
    if not voice_id.strip():
        return {"available": False, "fallback": "browser_speech", "audio_path": None}
    try:
        path = prompt_audio_path(
            language,
            prompt_key,
            voice_id=voice_id,
            model_id=model_id,
            output_format=output_format,
            static_root=static_root,
        )
    except ValueError:
        return {"available": False, "fallback": "browser_speech", "audio_path": None}
    if not path.is_file():
        return {"available": False, "fallback": "browser_speech", "audio_path": None}
    return {"available": True, "fallback": None, "audio_path": path}


def generate_prompt_audio(
    language: str,
    prompt_key: str,
    *,
    api_key: str,
    voice_id: str,
    model_id: str = "eleven_multilingual_v2",
    output_format: str = "mp3_44100_128",
    static_root: Path = STATIC_ROOT,
) -> tuple[Path, bool]:
    """Generate one cached MP3; return (path, was_created)."""
    from urllib.parse import urlencode

    if not api_key.strip() or not voice_id.strip():
        raise VoiceAudioError(
            "missing_credentials", "Set ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID in .env first."
        )
    model_id = model_id.strip() or "eleven_multilingual_v2"
    output_format = output_format.strip() or "mp3_44100_128"
    path = prompt_audio_path(
        language,
        prompt_key,
        voice_id=voice_id,
        model_id=model_id,
        output_format=output_format,
        static_root=static_root,
    )
    if path.is_file() and path.stat().st_size > 0:
        return path, False

    endpoint = (
        "https://api.elevenlabs.io/v1/text-to-speech/"
        f"{quote(voice_id, safe='')}?{urlencode({'output_format': output_format})}"
    )
    body = json.dumps(
        {"text": prompt_text(language, prompt_key), "model_id": model_id},
        ensure_ascii=False,
    ).encode("utf-8")
    request = Request(
        endpoint,
        data=body,
        headers={
            "xi-api-key": api_key,
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    audio_bytes = _request_audio(request, timeout_seconds=8.0, retries=1)

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(".mp3.tmp")
    try:
        temporary_path.write_bytes(audio_bytes)
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)
    return path, True
