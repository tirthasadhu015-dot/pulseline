"""Generate the optional Bengali, Hindi, and English IVR prompt cache."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
load_dotenv(PROJECT_ROOT / ".env")

from backend.services.voice_audio import LANGUAGES, PROMPTS, generate_prompt_audio  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate cached multilingual IVR MP3 prompts")
    parser.add_argument("--language", choices=LANGUAGES, help="Generate one language only")
    parser.add_argument("--prompt", choices=tuple(PROMPTS), help="Generate one prompt only")
    args = parser.parse_args()

    api_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    voice_id = os.getenv("ELEVENLABS_VOICE_ID", "").strip()
    model_id = os.getenv("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2").strip()
    output_format = os.getenv("ELEVENLABS_OUTPUT_FORMAT", "mp3_44100_128").strip()
    if not api_key or not voice_id:
        print("Set ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID in .env before generation.", file=sys.stderr)
        return 2

    languages = (args.language,) if args.language else LANGUAGES
    prompt_keys = (args.prompt,) if args.prompt else tuple(PROMPTS)
    failures = 0
    for language in languages:
        for prompt_key in prompt_keys:
            try:
                path, created = generate_prompt_audio(
                    language,
                    prompt_key,
                    api_key=api_key,
                    voice_id=voice_id,
                    model_id=model_id,
                    output_format=output_format,
                )
            except Exception as error:
                failures += 1
                message = getattr(
                    error,
                    "safe_message",
                    "Audio generation failed because the API or network is unavailable.",
                )
                print(f"[FAIL] {language}/{prompt_key}: {message}", file=sys.stderr)
                continue
            state = "generated" if created else "cached"
            print(f"[{state}] {path.relative_to(PROJECT_ROOT)}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
