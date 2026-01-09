"""
SQLite Database for ValuePickr Forum Data
"""
import sqlite3
from pathlib import Path
from datetime import datetime
from contextlib import contextmanager

class Database:
    def __init__(self, db_path: str = "data/valuepickr.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Enable dict-like access
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_db(self):
        """Initialize database schema"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Topics table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS topics (
                    id INTEGER PRIMARY KEY,
                    title TEXT,
                    slug TEXT,
                    category_id INTEGER,
                    category_name TEXT,
                    posts_count INTEGER,
                    views INTEGER,
                    created_at DATETIME,
                    last_posted_at DATETIME,
                    url TEXT
                )
            ''')

            # Posts table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS posts (
                    id INTEGER PRIMARY KEY,
                    topic_id INTEGER,
                    post_number INTEGER,
                    username TEXT,
                    content TEXT,
                    raw_html TEXT,
                    created_at DATETIME,
                    likes INTEGER DEFAULT 0,
                    FOREIGN KEY (topic_id) REFERENCES topics(id)
                )
            ''')

            # Stocks table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS stocks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE,
                    symbol TEXT,
                    first_seen DATETIME,
                    mention_count INTEGER DEFAULT 0
                )
            ''')

            # Stock mentions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS stock_mentions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    stock_id INTEGER,
                    post_id INTEGER,
                    topic_id INTEGER,
                    context TEXT,
                    sentiment TEXT,
                    created_at DATETIME,
                    FOREIGN KEY (stock_id) REFERENCES stocks(id),
                    FOREIGN KEY (post_id) REFERENCES posts(id),
                    FOREIGN KEY (topic_id) REFERENCES topics(id)
                )
            ''')

            # Financials table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS financials (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    stock_id INTEGER,
                    post_id INTEGER,
                    metric TEXT,
                    value TEXT,
                    extracted_at DATETIME,
                    FOREIGN KEY (stock_id) REFERENCES stocks(id),
                    FOREIGN KEY (post_id) REFERENCES posts(id)
                )
            ''')

            # Sync log table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS sync_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category_id INTEGER,
                    category_name TEXT,
                    last_topic_id INTEGER,
                    last_sync DATETIME,
                    topics_fetched INTEGER,
                    posts_fetched INTEGER
                )
            ''')

            # Create indexes for faster queries
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_posts_topic ON posts(topic_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_posts_username ON posts(username)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_posts_created ON posts(created_at)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_mentions_stock ON stock_mentions(stock_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_mentions_post ON stock_mentions(post_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_financials_stock ON financials(stock_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_topics_category ON topics(category_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_topics_last_posted ON topics(last_posted_at)')

    # Topic operations
    def insert_topic(self, topic: dict):
        """Insert or update a topic"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO topics
                (id, title, slug, category_id, category_name, posts_count, views, created_at, last_posted_at, url)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                topic['id'],
                topic['title'],
                topic.get('slug', ''),
                topic.get('category_id'),
                topic.get('category_name', ''),
                topic.get('posts_count', 0),
                topic.get('views', 0),
                topic.get('created_at'),
                topic.get('last_posted_at'),
                topic.get('url', f"https://forum.valuepickr.com/t/{topic['id']}")
            ))

    def get_topic(self, topic_id: int) -> dict:
        """Get a topic by ID"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM topics WHERE id = ?', (topic_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    # Post operations
    def insert_post(self, post: dict):
        """Insert or update a post"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO posts
                (id, topic_id, post_number, username, content, raw_html, created_at, likes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                post['id'],
                post['topic_id'],
                post.get('post_number', 1),
                post.get('username', 'unknown'),
                post.get('content', ''),
                post.get('raw_html', ''),
                post.get('created_at'),
                post.get('likes', 0)
            ))

    def insert_posts_batch(self, posts: list):
        """Insert multiple posts efficiently"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.executemany('''
                INSERT OR REPLACE INTO posts
                (id, topic_id, post_number, username, content, raw_html, created_at, likes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', [(
                p['id'],
                p['topic_id'],
                p.get('post_number', 1),
                p.get('username', 'unknown'),
                p.get('content', ''),
                p.get('raw_html', ''),
                p.get('created_at'),
                p.get('likes', 0)
            ) for p in posts])

    # Stock operations
    def get_or_create_stock(self, name: str, symbol: str = None) -> int:
        """Get existing stock or create new one, return ID"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Try to find existing
            cursor.execute('SELECT id FROM stocks WHERE name = ?', (name,))
            row = cursor.fetchone()

            if row:
                return row['id']

            # Create new
            cursor.execute('''
                INSERT INTO stocks (name, symbol, first_seen, mention_count)
                VALUES (?, ?, ?, 0)
            ''', (name, symbol, datetime.now().isoformat()))

            return cursor.lastrowid

    def increment_stock_mentions(self, stock_id: int):
        """Increment mention count for a stock"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE stocks SET mention_count = mention_count + 1 WHERE id = ?
            ''', (stock_id,))

    # Stock mention operations
    def insert_mention(self, stock_id: int, post_id: int, topic_id: int, context: str, sentiment: str = None):
        """Insert a stock mention"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO stock_mentions (stock_id, post_id, topic_id, context, sentiment, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (stock_id, post_id, topic_id, context, sentiment, datetime.now().isoformat()))

    # Financial metrics operations
    def insert_financial(self, stock_id: int, post_id: int, metric: str, value: str):
        """Insert a financial metric"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO financials (stock_id, post_id, metric, value, extracted_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (stock_id, post_id, metric, value, datetime.now().isoformat()))

    # Sync log operations
    def get_last_sync(self, category_id: int) -> dict:
        """Get last sync info for a category"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM sync_log WHERE category_id = ? ORDER BY last_sync DESC LIMIT 1
            ''', (category_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def update_sync_log(self, category_id: int, category_name: str, last_topic_id: int, topics: int, posts: int):
        """Update sync log"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO sync_log (category_id, category_name, last_topic_id, last_sync, topics_fetched, posts_fetched)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (category_id, category_name, last_topic_id, datetime.now().isoformat(), topics, posts))

    # Stats
    def get_stats(self) -> dict:
        """Get database statistics"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            stats = {}
            for table in ['topics', 'posts', 'stocks', 'stock_mentions', 'financials']:
                cursor.execute(f'SELECT COUNT(*) as count FROM {table}')
                stats[table] = cursor.fetchone()['count']

            return stats


if __name__ == "__main__":
    # Test the database
    db = Database()
    print("Database initialized successfully!")
    print("Stats:", db.get_stats())
