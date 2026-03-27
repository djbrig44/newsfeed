"""Convert the digest summary to MP3 via ElevenLabs text-to-speech."""

import os
import requests
from datetime import date
import config

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")


def generate_audio(text: str) -> str | None:
    """Generate an MP3 from the digest text. Returns the file path or None on failure."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    today = date.today().strftime("%Y-%m-%d")
    output_path = os.path.join(OUTPUT_DIR, f"daily_brief_{today}.mp3")

    voice_id = config.ELEVENLABS_VOICE_ID or "Rachel"
    api_key = config.ELEVENLABS_API_KEY

    if not api_key:
        print("[audio] ERROR: ELEVENLABS_API_KEY not set, skipping audio generation")
        return None

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {
        "xi-api-key": api_key,
        "Content-Type": "application/json",
    }
    payload = {
        "text": text,
        "model_id": "eleven_monolingual_v1",
        "voice_settings": {
            "stability": 0.5,
            "similarity_boost": 0.75,
        },
    }

    try:
        print(f"[audio] Generating audio with voice '{voice_id}'...")
        response = requests.post(url, json=payload, headers=headers, timeout=300)
        response.raise_for_status()

        with open(output_path, "wb") as f:
            f.write(response.content)

        size_kb = os.path.getsize(output_path) / 1024
        print(f"[audio] Saved {output_path} ({size_kb:.0f} KB)")
        return output_path

    except Exception as e:
        print(f"[audio] ERROR: {e}")
        return None


if __name__ == "__main__":
    test_text = "This is a test of the AI digest audio generation system."
    path = generate_audio(test_text)
    if path:
        print(f"Audio saved to: {path}")
