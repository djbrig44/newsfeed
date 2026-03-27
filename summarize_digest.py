"""Generate a unified daily digest from multiple topics using Claude Sonnet."""

import anthropic
import config
from datetime import date

TOPIC_LABELS = {
    "ai_adoption": "AI Adoption & Tools",
    "music_marketing": "Music Marketing & Promotion",
}

SYSTEM_PROMPT = """You are a concise, insightful journalist writing a daily digest that covers multiple topics. Your tone is practical, clear, and conversational — no hype.

Write the digest in this structure:

1. **Intro** (2-3 sentences framing the day's highlights across all topics)

2. **Per-topic sections** — each clearly labeled with its topic name:
   - For each topic, cover the top 3-5 articles:
     - **Title** (linked to source)
     - Source name
     - 2-3 sentence summary
     - "Why it matters" — one sentence, practical angle

3. **Cross-Topic Insights** — 1-2 observations connecting themes across topics (e.g. "AI tools showing up in music marketing workflows"). Only include this if genuine connections exist — don't force it.

4. **Closing** — one sentence sign-off

Target length: under 1200 words (this will be read aloud as an 8-10 minute audio brief).
Do NOT use markdown headers with #. Use bold text and line breaks for structure.
Write in a way that sounds natural when read aloud."""


def summarize(topics: dict[str, list[dict]]) -> str:
    """Generate the full unified digest from all topics' filtered articles."""
    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    today = date.today().strftime("%B %d, %Y")

    # Build the article blocks per topic
    all_blocks = ""
    total = 0
    for topic_name, articles in topics.items():
        if not articles:
            continue
        label = TOPIC_LABELS.get(topic_name, topic_name.replace("_", " ").title())
        all_blocks += f"\n--- TOPIC: {label} ---\n"
        for i, a in enumerate(articles, 1):
            all_blocks += f"""
Article {i}:
Title: {a['title']}
Source: {a['source']}
Link: {a['link']}
Description: {a.get('description', 'N/A')[:600]}
Relevance: {a.get('relevance_reason', 'N/A')}
"""
            total += 1

    if total == 0:
        print("[summarize] No articles to summarize")
        return ""

    user_prompt = f"""Today is {today}. Here are the filtered articles organized by topic:

{all_blocks}

Write the full daily digest now. Use the topic labels provided as section headers."""

    try:
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=3000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )
        summary = response.content[0].text
        print(f"[summarize] Generated digest: {len(summary)} chars, ~{len(summary.split())} words")
        return summary
    except Exception as e:
        print(f"[summarize] ERROR: {e}")
        return ""


if __name__ == "__main__":
    sample = {
        "ai_adoption": [
            {
                "title": "How a freelance designer uses ChatGPT to write client proposals",
                "source": "Ben's Bites",
                "link": "https://example.com/1",
                "description": "A practical walkthrough of using LLMs for small business operations.",
                "relevance_reason": "Practical AI use case for freelancers",
                "topic": "ai_adoption",
            }
        ],
        "music_marketing": [
            {
                "title": "How indie artists are using TikTok to drive Spotify streams",
                "source": "Hypebot",
                "link": "https://example.com/2",
                "description": "Practical strategies for independent musicians on TikTok.",
                "relevance_reason": "Direct music promotion tactics",
                "topic": "music_marketing",
            }
        ],
    }
    print(summarize(sample))
