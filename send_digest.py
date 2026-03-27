"""Email the digest via Resend."""

import resend
from datetime import date
import config


def send_email(digest_html: str, audio_url: str | None = None) -> bool:
    """Send the digest email. Returns True on success."""
    resend.api_key = config.RESEND_API_KEY

    if not resend.api_key:
        print("[email] ERROR: RESEND_API_KEY not set, skipping email")
        return False

    today = date.today().strftime("%B %d, %Y")
    subject = f"AI Digest — {today}"

    # Add audio link to the email body if available
    body = digest_html
    if audio_url:
        body += f"""
<hr style="margin: 24px 0;">
<p style="font-size: 14px; color: #666;">
    🎧 <a href="{audio_url}" style="color: #2563eb;">Listen to today's audio brief</a>
</p>
"""

    # Wrap in a simple email template
    html_body = f"""
<div style="max-width: 600px; margin: 0 auto; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #1a1a1a; padding: 20px;">
    <h1 style="font-size: 22px; border-bottom: 2px solid #2563eb; padding-bottom: 8px;">AI Digest — {today}</h1>
    {body}
    <hr style="margin: 24px 0;">
    <p style="font-size: 12px; color: #999;">You're receiving this because you subscribed to the AI Digest daily brief.</p>
</div>
"""

    try:
        result = resend.Emails.send({
            "from": config.DIGEST_EMAIL_FROM,
            "to": [config.DIGEST_EMAIL_TO],
            "subject": subject,
            "html": html_body,
        })
        print(f"[email] Sent to {config.DIGEST_EMAIL_TO} — ID: {result.get('id', 'unknown')}")
        return True
    except Exception as e:
        print(f"[email] ERROR: {e}")
        return False


if __name__ == "__main__":
    send_email("<p>This is a test digest.</p>", audio_url="https://example.com/test.mp3")
