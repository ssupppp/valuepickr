"""
Build vector embeddings from SQLite database
Run this after scraping to enable RAG-powered chat
"""
import sqlite3
from pathlib import Path

from rag.vectorstore import VectorStore


def get_posts_with_context(db_path: str = "data/valuepickr.db") -> list:
    """Fetch posts with topic metadata from SQLite"""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()
    cursor.execute('''
        SELECT
            p.id as post_id,
            p.topic_id,
            p.username,
            p.content,
            p.created_at,
            p.likes,
            t.title as topic_title,
            t.category_name,
            t.url as topic_url
        FROM posts p
        JOIN topics t ON p.topic_id = t.id
        WHERE p.content IS NOT NULL AND LENGTH(p.content) > 50
        ORDER BY p.created_at DESC
    ''')

    posts = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return posts


def chunk_text(text: str, max_length: int = 1000, overlap: int = 100) -> list:
    """Split text into overlapping chunks at sentence boundaries"""
    if len(text) <= max_length:
        return [text]

    chunks = []
    sentences = text.replace('!', '.').replace('?', '.').split('.')

    current_chunk = ""
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        if len(current_chunk) + len(sentence) + 1 <= max_length:
            current_chunk += sentence + ". "
        else:
            if current_chunk:
                chunks.append(current_chunk.strip())
            current_chunk = sentence + ". "

    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    return chunks if chunks else [text[:max_length]]


def build_chunks(posts: list) -> list:
    """Convert posts to chunks with metadata"""
    chunks = []

    for post in posts:
        text_chunks = chunk_text(post['content'])

        for i, text in enumerate(text_chunks):
            chunks.append({
                'text': text,
                'metadata': {
                    'post_id': post['post_id'],
                    'topic_id': post['topic_id'],
                    'topic_title': post['topic_title'],
                    'author': post['username'],
                    'category': post['category_name'],
                    'url': post['topic_url'],
                    'likes': post['likes'],
                    'chunk_index': i
                }
            })

    return chunks


def main():
    db_path = "data/valuepickr.db"

    if not Path(db_path).exists():
        print("Error: Database not found. Run the scraper first:")
        print("  python -m scraper.smart_scraper")
        return

    print("Building vector embeddings...")
    print("-" * 40)

    # Step 1: Fetch posts
    print("Fetching posts from database...")
    posts = get_posts_with_context(db_path)
    print(f"  Found {len(posts)} posts")

    if not posts:
        print("No posts found. Run the scraper first.")
        return

    # Step 2: Build chunks
    print("Chunking posts...")
    chunks = build_chunks(posts)
    print(f"  Created {len(chunks)} chunks")

    # Step 3: Build vector store
    print("Building vector store (this may take a minute)...")
    vectorstore = VectorStore()
    vectorstore.clear()  # Start fresh
    vectorstore.add_chunks(chunks)

    # Done
    print("-" * 40)
    stats = vectorstore.get_stats()
    print(f"Done! Vector store contains {stats['total_documents']} documents")
    print(f"Location: {stats['persist_dir']}")
    print("\nYou can now run: streamlit run app.py")


if __name__ == "__main__":
    main()
