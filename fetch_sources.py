"""Pull articles from RSS feeds, organized by topic."""

import os
import yaml
import feedparser
from storage import is_seen, mark_seen

TOPICS_DIR = os.path.join(os.path.dirname(__file__), "topics")


def load_feeds(topic_dir: str) -> list[dict]:
    """Read the feed list from a topic's sources.yaml."""
    sources_path = os.path.join(topic_dir, "sources.yaml")
    with open(sources_path) as f:
        data = yaml.safe_load(f)
    return data.get("feeds", [])


def fetch_topic(topic_name: str, topic_dir: str) -> list[dict]:
    """Fetch all new articles for a single topic."""
    feeds = load_feeds(topic_dir)
    articles = []

    for feed_info in feeds:
        name = feed_info["name"]
        url = feed_info["url"]
        print(f"[fetch:{topic_name}] Pulling from {name}...")

        try:
            parsed = feedparser.parse(url)
        except Exception as e:
            print(f"[fetch:{topic_name}] ERROR fetching {name}: {e}")
            continue

        count = 0
        for entry in parsed.entries:
            link = entry.get("link", "")
            if not link or is_seen(link):
                continue

            articles.append({
                "title": entry.get("title", "No title"),
                "link": link,
                "source": name,
                "description": entry.get("summary", entry.get("description", "")),
                "published": entry.get("published", entry.get("updated", "")),
                "topic": topic_name,
            })
            mark_seen(link)
            count += 1

        print(f"[fetch:{topic_name}] Got {count} new articles from {name}")

    print(f"[fetch:{topic_name}] Total new articles: {len(articles)}")
    return articles


def fetch_all_topics() -> dict[str, list[dict]]:
    """Fetch articles for every topic. Returns {topic_name: [articles]}."""
    results = {}

    for entry in sorted(os.listdir(TOPICS_DIR)):
        topic_dir = os.path.join(TOPICS_DIR, entry)
        if not os.path.isdir(topic_dir):
            continue
        sources_path = os.path.join(topic_dir, "sources.yaml")
        if not os.path.exists(sources_path):
            continue

        results[entry] = fetch_topic(entry, topic_dir)

    return results


if __name__ == "__main__":
    all_topics = fetch_all_topics()
    for topic, articles in all_topics.items():
        print(f"\n=== {topic}: {len(articles)} articles ===")
        for a in articles[:5]:
            print(f"  - [{a['source']}] {a['title']}")
