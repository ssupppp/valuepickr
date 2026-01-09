"""
Forum data fetcher - scrapes and saves forum content
"""
import json
import os
import re
from pathlib import Path
from bs4 import BeautifulSoup
from .discourse_api import DiscourseAPI

class ForumFetcher:
    def __init__(self, data_dir: str = "data"):
        self.api = DiscourseAPI()
        self.data_dir = Path(data_dir)
        self.raw_dir = self.data_dir / "raw"
        self.processed_dir = self.data_dir / "processed"

        # Create directories
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)

    def fetch_category(self, category_slug: str, category_id: int, max_topics: int = 100) -> list:
        """Fetch all topics from a category"""
        print(f"Fetching topics from category: {category_slug}")

        topics = self.api.get_all_category_topics(category_slug, category_id)
        topics = topics[:max_topics]  # Limit for prototype

        print(f"Found {len(topics)} topics")

        # Save raw topic list
        raw_file = self.raw_dir / f"category_{category_slug}_topics.json"
        with open(raw_file, "w", encoding="utf-8") as f:
            json.dump(topics, f, indent=2, ensure_ascii=False)

        return topics

    def fetch_topic_content(self, topic_id: int, topic_title: str, max_posts: int = 100) -> dict:
        """Fetch full content of a topic"""
        print(f"  Fetching topic {topic_id}: {topic_title[:50]}...")

        try:
            posts = self.api.get_all_topic_posts(topic_id, max_posts=max_posts)

            topic_data = {
                "topic_id": topic_id,
                "title": topic_title,
                "posts": posts
            }

            # Save raw topic data
            raw_file = self.raw_dir / f"topic_{topic_id}.json"
            with open(raw_file, "w", encoding="utf-8") as f:
                json.dump(topic_data, f, indent=2, ensure_ascii=False)

            return topic_data

        except Exception as e:
            print(f"    Error fetching topic {topic_id}: {e}")
            return None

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

    def process_topic(self, topic_data: dict, category_name: str) -> list:
        """Process a topic into chunks for embedding"""
        if not topic_data:
            return []

        chunks = []
        topic_id = topic_data["topic_id"]
        topic_title = topic_data["title"]

        for post in topic_data.get("posts", []):
            # Extract post content
            html_content = post.get("cooked", "")
            text_content = self.clean_html(html_content)

            if len(text_content) < 50:  # Skip very short posts
                continue

            # Create chunk with metadata
            chunk = {
                "text": text_content,
                "metadata": {
                    "topic_id": topic_id,
                    "topic_title": topic_title,
                    "post_id": post.get("id"),
                    "post_number": post.get("post_number"),
                    "author": post.get("username", "unknown"),
                    "created_at": post.get("created_at"),
                    "category": category_name,
                    "url": f"https://forum.valuepickr.com/t/{topic_id}/{post.get('post_number', 1)}"
                }
            }

            # Split long posts into smaller chunks
            if len(text_content) > 2000:
                sub_chunks = self._split_text(text_content, max_length=1500)
                for i, sub_text in enumerate(sub_chunks):
                    sub_chunk = chunk.copy()
                    sub_chunk["text"] = sub_text
                    sub_chunk["metadata"] = chunk["metadata"].copy()
                    sub_chunk["metadata"]["chunk_index"] = i
                    chunks.append(sub_chunk)
            else:
                chunks.append(chunk)

        return chunks

    def _split_text(self, text: str, max_length: int = 1500) -> list:
        """Split text into chunks at sentence boundaries"""
        sentences = re.split(r"(?<=[.!?])\s+", text)
        chunks = []
        current_chunk = ""

        for sentence in sentences:
            if len(current_chunk) + len(sentence) < max_length:
                current_chunk += " " + sentence if current_chunk else sentence
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence

        if current_chunk:
            chunks.append(current_chunk.strip())

        return chunks

    def fetch_and_process_category(
        self,
        category_slug: str,
        category_id: int,
        category_name: str,
        max_topics: int = 50,
        max_posts_per_topic: int = 100
    ) -> list:
        """Fetch and process an entire category"""
        print(f"\n{'='*60}")
        print(f"Processing category: {category_name}")
        print(f"{'='*60}\n")

        # Fetch topic list
        topics = self.fetch_category(category_slug, category_id, max_topics)

        all_chunks = []

        for i, topic in enumerate(topics):
            print(f"\n[{i+1}/{len(topics)}]", end=" ")

            topic_data = self.fetch_topic_content(
                topic["id"],
                topic["title"],
                max_posts=max_posts_per_topic
            )

            if topic_data:
                chunks = self.process_topic(topic_data, category_name)
                all_chunks.extend(chunks)
                print(f"    -> {len(chunks)} chunks")

        # Save processed chunks
        output_file = self.processed_dir / f"chunks_{category_slug}.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(all_chunks, f, indent=2, ensure_ascii=False)

        print(f"\n{'='*60}")
        print(f"Completed! Total chunks: {len(all_chunks)}")
        print(f"Saved to: {output_file}")
        print(f"{'='*60}\n")

        return all_chunks


if __name__ == "__main__":
    fetcher = ForumFetcher()

    # Fetch Stock Opportunities category
    chunks = fetcher.fetch_and_process_category(
        category_slug="stock-opportunities",
        category_id=11,
        category_name="Stock Opportunities",
        max_topics=10,  # Start small for testing
        max_posts_per_topic=50
    )

    print(f"Total chunks created: {len(chunks)}")
