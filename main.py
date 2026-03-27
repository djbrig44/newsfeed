"""Orchestrator — runs the full AI digest pipeline across all topics."""

import argparse
import re
import sys
import traceback
from datetime import datetime

from fetch_sources import fetch_all_topics
from filter_articles import filter_all_topics
from summarize_digest import summarize
from generate_audio import generate_audio
from publish_digest import publish
from send_digest import send_email
from storage import purge_old


def log(msg: str):
    print(f"[{datetime.now().isoformat()}] {msg}")


def run(dry_run: bool = False):
    mode = "DRY RUN" if dry_run else "FULL"
    log(f"=== AI Digest pipeline starting ({mode}) ===")

    # Step 0: Purge old dedup records
    try:
        purge_old(days=30)
    except Exception as e:
        log(f"WARNING: Dedup purge failed: {e}")

    # Step 1: Fetch articles from all topic feeds
    log("Step 1: Fetching articles from all topics...")
    try:
        all_topics = fetch_all_topics()
    except Exception as e:
        log(f"FATAL: Fetch failed — {e}")
        traceback.print_exc()
        sys.exit(1)

    total_fetched = sum(len(v) for v in all_topics.values())
    if total_fetched == 0:
        log("No new articles found across any topic. Exiting.")
        return

    # Step 2: Filter and score articles per topic
    log("Step 2: Filtering articles per topic...")
    try:
        filtered_topics = filter_all_topics(all_topics)
    except Exception as e:
        log(f"FATAL: Filtering failed — {e}")
        traceback.print_exc()
        sys.exit(1)

    total_kept = sum(len(v) for v in filtered_topics.values())
    if total_kept < 3:
        log(f"WARNING: Only {total_kept} articles passed filtering across all topics (minimum 3). Skipping today.")
        return

    # In dry-run mode, print top results per topic and stop
    if dry_run:
        log(f"\n{'='*60}")
        log(f"DRY RUN RESULTS: {total_kept} articles passed filter (score >= 7)")
        log(f"{'='*60}")
        for topic_name, articles in filtered_topics.items():
            top = sorted(articles, key=lambda a: a.get("relevance_score", 0), reverse=True)[:10]
            print(f"\n  === {topic_name} ({len(articles)} passed) ===")
            for i, a in enumerate(top, 1):
                score = a.get("relevance_score", "?")
                print(f"  {i:2d}. [{score}/10] {a['title'][:80]}")
                print(f"      Source: {a['source']}")
                print(f"      Why: {a.get('relevance_reason', 'N/A')}")
                print(f"      Link: {a['link'][:100]}")
                print()
        log("Dry run complete. Run without --dry-run for the full pipeline.")
        return

    # Cap each topic at top 15 by score (ties broken by recency)
    MAX_PER_TOPIC = 15
    for topic_name in filtered_topics:
        articles = filtered_topics[topic_name]
        if len(articles) > MAX_PER_TOPIC:
            articles.sort(key=lambda a: (
                a.get("relevance_score", 0),
                a.get("published", ""),
            ), reverse=True)
            filtered_topics[topic_name] = articles[:MAX_PER_TOPIC]
            log(f"Capped {topic_name} to top {MAX_PER_TOPIC} articles for summarization")

    # Step 3: Generate unified digest summary
    log("Step 3: Summarizing digest across all topics...")
    try:
        digest_text = summarize(filtered_topics)
    except Exception as e:
        log(f"FATAL: Summarization failed — {e}")
        traceback.print_exc()
        sys.exit(1)

    if not digest_text:
        log("ERROR: Empty digest generated. Exiting.")
        return

    # Convert plain text summary to basic HTML for email/web
    digest_html = digest_text.replace("\n\n", "</p><p>").replace("\n", "<br>")
    digest_html = f"<p>{digest_html}</p>"

    # Step 4: Generate audio (strip links and formatting so TTS reads clean text)
    log("Step 4: Generating audio...")
    audio_text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', digest_text)  # [title](url) → title
    audio_text = re.sub(r'\*\*', '', audio_text)  # strip bold markers
    audio_text = re.sub(r'https?://\S+', '', audio_text)  # strip any remaining bare URLs
    audio_path = None
    try:
        audio_path = generate_audio(audio_text)
    except Exception as e:
        log(f"WARNING: Audio generation failed (continuing without audio) — {e}")

    # Step 5: Publish to GitHub Pages
    log("Step 5: Publishing to GitHub Pages...")
    try:
        publish(digest_html, audio_path)
    except Exception as e:
        log(f"WARNING: Publish failed — {e}")
        traceback.print_exc()

    # Step 6: Send email
    log("Step 6: Sending email...")
    try:
        audio_url = None  # Replace with your hosted URL when deployed
        send_email(digest_html, audio_url=audio_url)
    except Exception as e:
        log(f"WARNING: Email send failed — {e}")
        traceback.print_exc()

    log("=== AI Digest pipeline complete ===")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI Digest daily pipeline")
    parser.add_argument("--dry-run", action="store_true",
                        help="Run fetch + filter only, print top scored articles per topic")
    args = parser.parse_args()
    run(dry_run=args.dry_run)
