"""
Common database queries for the ValuePickr system
"""
from datetime import datetime, timedelta
from .db import Database


class StockQueries:
    """Queries related to stocks and financials"""

    def __init__(self, db: Database):
        self.db = db

    def get_all_stocks(self, limit: int = 100) -> list:
        """Get all stocks ordered by mention count"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM stocks
                ORDER BY mention_count DESC
                LIMIT ?
            ''', (limit,))
            return [dict(row) for row in cursor.fetchall()]

    def get_stock_by_name(self, name: str) -> dict:
        """Get stock by name (case-insensitive)"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM stocks WHERE LOWER(name) = LOWER(?)
            ''', (name,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def search_stocks(self, query: str, limit: int = 20) -> list:
        """Search stocks by name"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM stocks
                WHERE name LIKE ?
                ORDER BY mention_count DESC
                LIMIT ?
            ''', (f'%{query}%', limit))
            return [dict(row) for row in cursor.fetchall()]

    def get_stock_financials(self, stock_id: int) -> list:
        """Get all financial metrics for a stock"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT f.*, p.username, p.created_at as post_date, t.title as topic_title
                FROM financials f
                JOIN posts p ON f.post_id = p.id
                JOIN topics t ON p.topic_id = t.id
                WHERE f.stock_id = ?
                ORDER BY f.extracted_at DESC
            ''', (stock_id,))
            return [dict(row) for row in cursor.fetchall()]

    def get_latest_metrics(self, stock_id: int) -> dict:
        """Get latest value for each metric for a stock"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT metric, value, MAX(extracted_at) as latest
                FROM financials
                WHERE stock_id = ?
                GROUP BY metric
            ''', (stock_id,))
            return {row['metric']: row['value'] for row in cursor.fetchall()}

    def get_stock_mentions_with_context(self, stock_id: int, limit: int = 50) -> list:
        """Get stock mentions with post context"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT sm.*, p.username, p.content, p.created_at, t.title as topic_title, t.url as topic_url
                FROM stock_mentions sm
                JOIN posts p ON sm.post_id = p.id
                JOIN topics t ON sm.topic_id = t.id
                WHERE sm.stock_id = ?
                ORDER BY p.created_at DESC
                LIMIT ?
            ''', (stock_id, limit))
            return [dict(row) for row in cursor.fetchall()]

    def get_trending_stocks(self, days: int = 30, limit: int = 20) -> list:
        """Get most mentioned stocks in recent days"""
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT s.*, COUNT(sm.id) as recent_mentions
                FROM stocks s
                JOIN stock_mentions sm ON s.id = sm.stock_id
                WHERE sm.created_at > ?
                GROUP BY s.id
                ORDER BY recent_mentions DESC
                LIMIT ?
            ''', (cutoff, limit))
            return [dict(row) for row in cursor.fetchall()]


class PostQueries:
    """Queries related to posts and topics"""

    def __init__(self, db: Database):
        self.db = db

    def get_recent_posts(self, limit: int = 50) -> list:
        """Get most recent posts"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT p.*, t.title as topic_title, t.url as topic_url
                FROM posts p
                JOIN topics t ON p.topic_id = t.id
                ORDER BY p.created_at DESC
                LIMIT ?
            ''', (limit,))
            return [dict(row) for row in cursor.fetchall()]

    def get_posts_by_topic(self, topic_id: int) -> list:
        """Get all posts for a topic"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM posts
                WHERE topic_id = ?
                ORDER BY post_number
            ''', (topic_id,))
            return [dict(row) for row in cursor.fetchall()]

    def search_posts(self, query: str, limit: int = 50) -> list:
        """Search posts by content"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT p.*, t.title as topic_title, t.url as topic_url
                FROM posts p
                JOIN topics t ON p.topic_id = t.id
                WHERE p.content LIKE ?
                ORDER BY p.created_at DESC
                LIMIT ?
            ''', (f'%{query}%', limit))
            return [dict(row) for row in cursor.fetchall()]

    def get_active_topics(self, days: int = 30, limit: int = 20) -> list:
        """Get most active topics in recent days"""
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT t.*, COUNT(p.id) as recent_posts
                FROM topics t
                JOIN posts p ON t.id = p.topic_id
                WHERE p.created_at > ?
                GROUP BY t.id
                ORDER BY recent_posts DESC
                LIMIT ?
            ''', (cutoff, limit))
            return [dict(row) for row in cursor.fetchall()]

    def get_top_contributors(self, days: int = 30, limit: int = 20) -> list:
        """Get most active contributors in recent days"""
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT username, COUNT(*) as post_count
                FROM posts
                WHERE created_at > ?
                GROUP BY username
                ORDER BY post_count DESC
                LIMIT ?
            ''', (cutoff, limit))
            return [dict(row) for row in cursor.fetchall()]

    def get_posts_for_stock(self, stock_name: str, limit: int = 50) -> list:
        """Get posts mentioning a specific stock"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT p.*, t.title as topic_title, t.url as topic_url
                FROM posts p
                JOIN topics t ON p.topic_id = t.id
                JOIN stock_mentions sm ON p.id = sm.post_id
                JOIN stocks s ON sm.stock_id = s.id
                WHERE LOWER(s.name) = LOWER(?)
                ORDER BY p.created_at DESC
                LIMIT ?
            ''', (stock_name, limit))
            return [dict(row) for row in cursor.fetchall()]


class TrackerQueries:
    """Queries for activity tracking"""

    def __init__(self, db: Database):
        self.db = db

    def get_activity_summary(self, days: int = 7) -> dict:
        """Get activity summary for dashboard"""
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()

        with self.db.get_connection() as conn:
            cursor = conn.cursor()

            # New posts count
            cursor.execute('SELECT COUNT(*) as count FROM posts WHERE created_at > ?', (cutoff,))
            new_posts = cursor.fetchone()['count']

            # Active topics
            cursor.execute('''
                SELECT COUNT(DISTINCT topic_id) as count FROM posts WHERE created_at > ?
            ''', (cutoff,))
            active_topics = cursor.fetchone()['count']

            # Active users
            cursor.execute('''
                SELECT COUNT(DISTINCT username) as count FROM posts WHERE created_at > ?
            ''', (cutoff,))
            active_users = cursor.fetchone()['count']

            # New stock mentions
            cursor.execute('SELECT COUNT(*) as count FROM stock_mentions WHERE created_at > ?', (cutoff,))
            new_mentions = cursor.fetchone()['count']

            return {
                'period_days': days,
                'new_posts': new_posts,
                'active_topics': active_topics,
                'active_users': active_users,
                'new_stock_mentions': new_mentions
            }

    def get_new_stocks(self, days: int = 30, limit: int = 10) -> list:
        """Get newly discovered stocks"""
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM stocks
                WHERE first_seen > ?
                ORDER BY first_seen DESC
                LIMIT ?
            ''', (cutoff, limit))
            return [dict(row) for row in cursor.fetchall()]
