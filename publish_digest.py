"""Write daily HTML output for GitHub Pages."""

import os
from datetime import date

DOCS_DIR = os.path.join(os.path.dirname(__file__), "docs")
ARCHIVE_DIR = os.path.join(DOCS_DIR, "archive")


def publish(digest_html: str, audio_path: str | None = None) -> str:
    """Write the digest as index.html and archive it. Returns the index path."""
    os.makedirs(ARCHIVE_DIR, exist_ok=True)

    today = date.today()
    today_str = today.strftime("%Y-%m-%d")
    today_display = today.strftime("%B %d, %Y")

    # Build audio player embed if audio exists
    audio_block = ""
    if audio_path:
        audio_filename = os.path.basename(audio_path)
        audio_block = f"""
    <div style="margin: 20px 0; padding: 16px; background: #f0f4ff; border-radius: 8px;">
        <p style="margin: 0 0 8px 0; font-weight: 600;">Listen to today's brief:</p>
        <audio controls style="width: 100%;">
            <source src="../output/{audio_filename}" type="audio/mpeg">
            Your browser does not support the audio element.
        </audio>
    </div>
"""

    # Full HTML page
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Digest — {today_display}</title>
    <style>
        body {{
            max-width: 680px;
            margin: 40px auto;
            padding: 0 20px;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            line-height: 1.7;
            color: #1a1a1a;
            background: #fafafa;
        }}
        h1 {{
            font-size: 24px;
            border-bottom: 3px solid #2563eb;
            padding-bottom: 8px;
        }}
        a {{ color: #2563eb; }}
        hr {{ border: none; border-top: 1px solid #ddd; margin: 24px 0; }}
        .meta {{ font-size: 13px; color: #888; margin-bottom: 24px; }}
        .archive-link {{ margin-top: 32px; font-size: 14px; }}
    </style>
</head>
<body>
    <h1>AI Digest</h1>
    <p class="meta">{today_display}</p>
    {audio_block}
    <div class="content">
        {digest_html}
    </div>
    <hr>
    <p class="archive-link"><a href="archive/">Browse archive</a></p>
</body>
</html>"""

    # Write index.html (always latest)
    index_path = os.path.join(DOCS_DIR, "index.html")
    with open(index_path, "w") as f:
        f.write(html)

    # Write archived copy
    archive_path = os.path.join(ARCHIVE_DIR, f"{today_str}.html")
    with open(archive_path, "w") as f:
        f.write(html)

    print(f"[publish] Wrote {index_path}")
    print(f"[publish] Archived {archive_path}")
    return index_path


if __name__ == "__main__":
    publish("<p>This is a test digest for GitHub Pages.</p>")
