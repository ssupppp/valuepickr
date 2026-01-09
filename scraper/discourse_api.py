"""
Discourse API client for ValuePickr forum
"""
import requests
import time
from typing import Optional

class DiscourseAPI:
    def __init__(self, base_url: str = "https://forum.valuepickr.com"):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "ValuePickr-RAG-Bot/1.0 (Educational Purpose)"
        })
        self.request_delay = 1.0  # seconds between requests
        self.last_request_time = 0

    def _rate_limit(self):
        """Ensure we don't hit rate limits"""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.request_delay:
            time.sleep(self.request_delay - elapsed)
        self.last_request_time = time.time()

    def _get(self, endpoint: str, params: Optional[dict] = None) -> dict:
        """Make a GET request to the API"""
        self._rate_limit()
        url = f"{self.base_url}{endpoint}"
        response = self.session.get(url, params=params, timeout=30)
        response.raise_for_status()
        return response.json()

    def get_categories(self) -> list:
        """Get all forum categories"""
        data = self._get("/categories.json")
        categories = data.get("category_list", {}).get("categories", [])
        return categories

    def get_category_topics(self, category_slug: str, category_id: int, page: int = 0) -> dict:
        """Get topics in a category"""
        endpoint = f"/c/{category_slug}/{category_id}.json"
        params = {"page": page} if page > 0 else None
        return self._get(endpoint, params)

    def get_all_category_topics(self, category_slug: str, category_id: int, max_pages: int = 50) -> list:
        """Get all topics in a category (paginated)"""
        all_topics = []
        page = 0

        while page < max_pages:
            print(f"  Fetching page {page + 1}...")
            data = self.get_category_topics(category_slug, category_id, page)
            topics = data.get("topic_list", {}).get("topics", [])

            if not topics:
                break

            all_topics.extend(topics)
            page += 1

            # Check if there are more pages
            more_topics_url = data.get("topic_list", {}).get("more_topics_url")
            if not more_topics_url:
                break

        return all_topics

    def get_topic(self, topic_id: int) -> dict:
        """Get a single topic with its posts"""
        return self._get(f"/t/{topic_id}.json")

    def get_topic_posts(self, topic_id: int, post_ids: list) -> dict:
        """Get specific posts from a topic"""
        params = {"post_ids[]": post_ids}
        return self._get(f"/t/{topic_id}/posts.json", params)

    def get_all_topic_posts(self, topic_id: int, max_posts: int = 500) -> list:
        """Get all posts from a topic (handles pagination)"""
        # First request gets topic info and first batch of posts
        topic_data = self.get_topic(topic_id)

        post_stream = topic_data.get("post_stream", {})
        all_post_ids = post_stream.get("stream", [])
        posts = post_stream.get("posts", [])

        # Limit posts if needed
        if len(all_post_ids) > max_posts:
            all_post_ids = all_post_ids[:max_posts]

        # Get IDs of posts we already have
        fetched_ids = {p["id"] for p in posts}

        # Fetch remaining posts in batches
        remaining_ids = [pid for pid in all_post_ids if pid not in fetched_ids]

        batch_size = 20
        for i in range(0, len(remaining_ids), batch_size):
            batch = remaining_ids[i:i + batch_size]
            print(f"    Fetching posts {i + 1}-{min(i + batch_size, len(remaining_ids))} of {len(remaining_ids)}...")

            try:
                batch_data = self.get_topic_posts(topic_id, batch)
                batch_posts = batch_data.get("post_stream", {}).get("posts", [])
                posts.extend(batch_posts)
            except Exception as e:
                print(f"    Warning: Failed to fetch batch: {e}")
                continue

        return posts


if __name__ == "__main__":
    # Test the API
    api = DiscourseAPI()

    print("Fetching categories...")
    categories = api.get_categories()
    for cat in categories[:5]:
        print(f"  - {cat['name']} ({cat['topic_count']} topics)")
