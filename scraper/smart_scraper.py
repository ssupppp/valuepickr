"""
Smart Scraper - Fetches forum data with entity extraction and database storage
"""
import re
import sys
from pathlib import Path
from datetime import datetime, timedelta
from bs4 import BeautifulSoup

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from scraper.discourse_api import DiscourseAPI
from scraper.entity_extractor import EntityExtractor
from database.db import Database


class SmartScraper:
    """Smart scraper with entity extraction and database storage"""

    def __init__(self, db_path: str = "data/valuepickr.db"):
        self.api = DiscourseAPI()
        self.extractor = EntityExtractor()
        self.db = Database(db_path)

        # Default: only fetch posts from last 2 years
        self.cutoff_date = datetime.now() - timedelta(days=730)

    def clean_html(self, html_content: str) -> str:
        """Convert HTML to clean text"""
        if not html_content:
            return ""

        soup = BeautifulSoup(html_content, "html.parser")

        # Remove script and style elements
        for element in soup(["script", "style"]):
            element.decompose()

        # Get text
        text = soup.get_text(separator=" ", strip=True)

        # Clean up whitespace
        text = re.sub(r"\s+", " ", text)

        return text.strip()

    def should_fetch_topic(self, topic: dict) -> bool:
        """Check if topic should be fetched based on date"""
        last_posted = topic.get('last_posted_at', '')
        if not last_posted:
            return False

        try:
            # Parse ISO date
            last_date = datetime.fromisoformat(last_posted.replace('Z', '+00:00'))
            last_date = last_date.replace(tzinfo=None)  # Make naive for comparison
            return last_date > self.cutoff_date
        except (ValueError, TypeError):
            return False

    def process_post(self, post: dict, topic_id: int, topic_title: str, category_name: str) -> dict:
        """Process a single post - extract entities and prepare for storage"""
        raw_html = post.get('cooked', '')
        clean_content = self.clean_html(raw_html)

        # Skip very short posts
        if len(clean_content) < 30:
            return None

        # Extract entities
        entities = self.extractor.extract_all(clean_content, topic_title)

        return {
            'id': post.get('id'),
            'topic_id': topic_id,
            'post_number': post.get('post_number', 1),
            'username': post.get('username', 'unknown'),
            'content': clean_content,
            'raw_html': raw_html,
            'created_at': post.get('created_at'),
            'likes': post.get('like_count', 0),
            'stocks': entities['stocks'],
            'financials': entities['financials']
        }

    def save_post_with_entities(self, post_data: dict):
        """Save post and its extracted entities to database"""
        if not post_data:
            return

        # Save post
        self.db.insert_post(post_data)

        # Process stock mentions
        for stock in post_data.get('stocks', []):
            stock_id = self.db.get_or_create_stock(stock['name'])
            self.db.increment_stock_mentions(stock_id)
            self.db.insert_mention(
                stock_id=stock_id,
                post_id=post_data['id'],
                topic_id=post_data['topic_id'],
                context=stock['context']
            )

            # Link financials to this stock if found in same post
            for financial in post_data.get('financials', []):
                self.db.insert_financial(
                    stock_id=stock_id,
                    post_id=post_data['id'],
                    metric=financial['metric'],
                    value=financial['value']
                )

    def scrape_topic(self, topic_id: int, topic_title: str, category_name: str, max_posts: int = 100) -> int:
        """Scrape a single topic and save to database"""
        print(f"    Fetching topic {topic_id}: {topic_title[:40]}...")

        try:
            posts = self.api.get_all_topic_posts(topic_id, max_posts=max_posts)
            processed_count = 0

            for post in posts:
                post_data = self.process_post(post, topic_id, topic_title, category_name)
                if post_data:
                    self.save_post_with_entities(post_data)
                    processed_count += 1

            return processed_count

        except Exception as e:
            print(f"    Error: {e}")
            return 0

    def scrape_category(
        self,
        category_slug: str,
        category_id: int,
        category_name: str,
        max_topics: int = 50,
        max_posts_per_topic: int = 100
    ) -> dict:
        """Scrape an entire category"""
        print(f"\n{'='*60}")
        print(f"Scraping: {category_name}")
        print(f"{'='*60}\n")

        # Get topics
        topics = self.api.get_all_category_topics(category_slug, category_id)
        print(f"Found {len(topics)} total topics")

        # Filter by date and limit
        recent_topics = [t for t in topics if self.should_fetch_topic(t)]
        print(f"Topics with recent activity: {len(recent_topics)}")

        topics_to_process = recent_topics[:max_topics]
        print(f"Processing: {len(topics_to_process)} topics\n")

        total_posts = 0

        for i, topic in enumerate(topics_to_process):
            print(f"[{i+1}/{len(topics_to_process)}]", end=" ")

            # Save topic metadata
            topic['category_name'] = category_name
            self.db.insert_topic(topic)

            # Scrape posts
            posts_count = self.scrape_topic(
                topic['id'],
                topic['title'],
                category_name,
                max_posts_per_topic
            )
            total_posts += posts_count
            print(f"      -> {posts_count} posts saved")

        # Update sync log
        if topics_to_process:
            self.db.update_sync_log(
                category_id=category_id,
                category_name=category_name,
                last_topic_id=topics_to_process[-1]['id'],
                topics=len(topics_to_process),
                posts=total_posts
            )

        print(f"\n{'='*60}")
        print(f"Category complete: {len(topics_to_process)} topics, {total_posts} posts")
        print(f"{'='*60}\n")

        return {
            'category': category_name,
            'topics_processed': len(topics_to_process),
            'posts_processed': total_posts
        }

    def get_stats(self) -> dict:
        """Get scraping statistics"""
        return self.db.get_stats()


def main():
    """Main function to run the scraper"""
    print("=" * 60)
    print("ValuePickr Smart Scraper")
    print("=" * 60)

    scraper = SmartScraper()

    # Scrape Stock Opportunities category
    result = scraper.scrape_category(
        category_slug="stock-opportunities",
        category_id=11,
        category_name="Stock Opportunities",
        max_topics=30,  # Start with 30 topics
        max_posts_per_topic=50  # Up to 50 posts per topic
    )

    print("\n" + "=" * 60)
    print("Scraping Complete!")
    print("=" * 60)
    print(f"\nResults:")
    print(f"  Topics: {result['topics_processed']}")
    print(f"  Posts: {result['posts_processed']}")

    print(f"\nDatabase Stats:")
    stats = scraper.get_stats()
    for table, count in stats.items():
        print(f"  {table}: {count}")

    print("\nDone! You can now run the app.")


if __name__ == "__main__":
    main()
