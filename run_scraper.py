"""
Script to scrape forum data and build vector store
"""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from scraper.fetch_forum import ForumFetcher
from rag.vectorstore import VectorStore


def main():
    print("=" * 60)
    print("ValuePickr Forum Scraper")
    print("=" * 60)

    # Initialize fetcher
    fetcher = ForumFetcher(data_dir="data")

    # Fetch Stock Opportunities category
    # Adjust max_topics and max_posts_per_topic based on your needs
    chunks = fetcher.fetch_and_process_category(
        category_slug="stock-opportunities",
        category_id=11,
        category_name="Stock Opportunities",
        max_topics=30,  # Start with 30 topics
        max_posts_per_topic=50  # Up to 50 posts per topic
    )

    if not chunks:
        print("No chunks created. Exiting.")
        return

    # Build vector store
    print("\n" + "=" * 60)
    print("Building Vector Store")
    print("=" * 60 + "\n")

    vectorstore = VectorStore()
    vectorstore.add_chunks(chunks)

    stats = vectorstore.get_stats()
    print(f"\nVector store ready with {stats['total_documents']} documents")
    print(f"Persisted to: {stats['persist_dir']}")

    print("\n" + "=" * 60)
    print("Done! You can now run: streamlit run app.py")
    print("=" * 60)


if __name__ == "__main__":
    main()
