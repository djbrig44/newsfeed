"""Score and filter articles for relevance using Claude Haiku, per topic."""

import json
import os
from dateutil import parser as dateparser
import anthropic
import config

TOPICS_DIR = os.path.join(os.path.dirname(__file__), "topics")

# Minimum score to keep an article
SCORE_THRESHOLD = 7

# Max articles to score per topic (most recent first)
MAX_INPUT = 100


def _load_filter_prompt(topic_name: str) -> str:
    """Load the scoring prompt for a topic from its filter_prompt.txt."""
    prompt_path = os.path.join(TOPICS_DIR, topic_name, "filter_prompt.txt")
    with open(prompt_path) as f:
        return f.read().strip()


def _sort_by_date(articles: list[dict]) -> list[dict]:
    """Sort articles by published date (most recent first), unparseable dates last."""
    def parse_date(a):
        try:
            return dateparser.parse(a.get("published", ""))
        except (ValueError, TypeError):
            return None

    return sorted(articles, key=lambda a: parse_date(a) or dateparser.parse("1970-01-01"), reverse=True)


def score_article(client: anthropic.Anthropic, title: str, description: str, system_prompt: str) -> dict:
    """Score a single article using Claude Haiku. Returns {"score": int, "reason": str}."""
    user_text = f"Title: {title}\nDescription: {description[:500]}"

    try:
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=150,
            system=system_prompt,
            messages=[{"role": "user", "content": user_text}],
        )
        raw = response.content[0].text.strip()

        # Strip markdown code fences if present
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1] if "\n" in raw else raw[3:]
            raw = raw.rsplit("```", 1)[0].strip()

        # Try to extract JSON object if there's extra text around it
        if not raw.startswith("{"):
            start = raw.find("{")
            end = raw.rfind("}") + 1
            if start != -1 and end > start:
                raw = raw[start:end]

        return json.loads(raw)
    except json.JSONDecodeError:
        print(f"[filter] WARNING: Could not parse score for '{title}', raw response: {raw[:200]}")
        return {"score": 0, "reason": "parse error"}
    except Exception as e:
        print(f"[filter] ERROR scoring '{title}': {e}")
        return {"score": 0, "reason": str(e)}


def filter_topic(topic_name: str, articles: list[dict]) -> list[dict]:
    """Score and filter articles for a single topic."""
    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    system_prompt = _load_filter_prompt(topic_name)
    kept = []

    # Cap input to the most recent articles
    articles = _sort_by_date(articles)[:MAX_INPUT]
    print(f"[filter:{topic_name}] Scoring {len(articles)} articles (capped at {MAX_INPUT} most recent)...")

    for article in articles:
        result = score_article(client, article["title"], article.get("description", ""), system_prompt)
        score = result.get("score", 0)
        reason = result.get("reason", "")

        # Log every score for tuning visibility
        label = "KEEP" if score >= SCORE_THRESHOLD else "DROP"
        print(f"[filter:{topic_name}] {label} ({score}/10) {article['title'][:80]} — {reason}")

        if score >= SCORE_THRESHOLD:
            article["relevance_score"] = score
            article["relevance_reason"] = reason
            kept.append(article)

    print(f"[filter:{topic_name}] Kept {len(kept)}/{len(articles)} articles")
    return kept


def filter_all_topics(topics: dict[str, list[dict]]) -> dict[str, list[dict]]:
    """Score and filter articles for all topics. Returns {topic_name: [filtered_articles]}."""
    results = {}
    for topic_name, articles in topics.items():
        if not articles:
            print(f"[filter:{topic_name}] No articles to score, skipping")
            results[topic_name] = []
            continue
        results[topic_name] = filter_topic(topic_name, articles)
    return results


if __name__ == "__main__":
    # Quick test with a sample
    sample = {
        "ai_adoption": [
            {
                "title": "How a freelance designer uses ChatGPT to write client proposals in half the time",
                "description": "A practical walkthrough of using LLMs for small business operations.",
                "link": "https://example.com/test",
                "source": "Test",
                "published": "",
                "topic": "ai_adoption",
            }
        ]
    }
    results = filter_all_topics(sample)
    for topic, articles in results.items():
        print(f"{topic}: {len(articles)} kept")
