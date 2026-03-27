"""Load environment variables from .env file."""

import os
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "Rachel")
RESEND_API_KEY = os.getenv("RESEND_API_KEY")
DIGEST_EMAIL_TO = os.getenv("DIGEST_EMAIL_TO")
DIGEST_EMAIL_FROM = os.getenv("DIGEST_EMAIL_FROM")
