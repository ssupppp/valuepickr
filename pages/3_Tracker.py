"""
Activity Tracker - Monitor forum activity and trends
"""
import streamlit as st
import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from database.db import Database
from database.queries import StockQueries, PostQueries, TrackerQueries

st.set_page_config(page_title="Tracker - ValuePickr", page_icon="📈", layout="wide")

st.title("📈 Activity Tracker")
st.markdown("Monitor forum activity, trending stocks, and active discussions.")

# Initialize database
@st.cache_resource
def get_db():
    return Database()

db = get_db()
stock_queries = StockQueries(db)
post_queries = PostQueries(db)
tracker_queries = TrackerQueries(db)

# Sidebar - Time period selection
with st.sidebar:
    st.header("Time Period")
    period = st.selectbox(
        "Select period",
        options=[7, 14, 30, 60, 90],
        format_func=lambda x: f"Last {x} days",
        index=2
    )

    st.divider()

    # Refresh button
    if st.button("Refresh Data", type="primary"):
        st.cache_resource.clear()
        st.rerun()

# Activity Summary
st.header("Activity Summary")
summary = tracker_queries.get_activity_summary(days=period)

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("New Posts", summary['new_posts'])
with col2:
    st.metric("Active Topics", summary['active_topics'])
with col3:
    st.metric("Active Users", summary['active_users'])
with col4:
    st.metric("Stock Mentions", summary['new_stock_mentions'])

st.divider()

# Two column layout
left_col, right_col = st.columns(2)

with left_col:
    # Trending Stocks
    st.subheader(f"🔥 Trending Stocks (Last {period} Days)")

    trending = stock_queries.get_trending_stocks(days=period, limit=10)

    if trending:
        for i, stock in enumerate(trending, 1):
            with st.container(border=True):
                cols = st.columns([1, 3, 1])
                with cols[0]:
                    st.markdown(f"**#{i}**")
                with cols[1]:
                    st.markdown(f"**{stock['name']}**")
                with cols[2]:
                    st.metric("Mentions", stock['recent_mentions'], label_visibility="collapsed")
    else:
        st.info("No trending stocks found for this period.")

    # New Stocks Discovered
    st.subheader("🆕 Newly Discovered Stocks")
    new_stocks = tracker_queries.get_new_stocks(days=period, limit=5)

    if new_stocks:
        for stock in new_stocks:
            st.markdown(f"- **{stock['name']}** (first seen: {stock['first_seen'][:10] if stock['first_seen'] else 'Unknown'})")
    else:
        st.info("No new stocks discovered in this period.")

with right_col:
    # Most Active Topics
    st.subheader(f"📝 Most Active Topics (Last {period} Days)")

    active_topics = post_queries.get_active_topics(days=period, limit=10)

    if active_topics:
        for topic in active_topics:
            with st.container(border=True):
                st.markdown(f"**{topic['title'][:50]}...**" if len(topic.get('title', '')) > 50 else f"**{topic.get('title', 'Unknown')}**")
                cols = st.columns(3)
                with cols[0]:
                    st.caption(f"📊 {topic['recent_posts']} new posts")
                with cols[1]:
                    st.caption(f"👁️ {topic.get('views', 0)} views")
                with cols[2]:
                    if topic.get('url'):
                        st.markdown(f"[View →]({topic['url']})")
    else:
        st.info("No active topics found for this period.")

    # Top Contributors
    st.subheader(f"👥 Top Contributors (Last {period} Days)")

    contributors = post_queries.get_top_contributors(days=period, limit=10)

    if contributors:
        for i, user in enumerate(contributors, 1):
            st.markdown(f"{i}. **{user['username']}** - {user['post_count']} posts")
    else:
        st.info("No contributor data for this period.")

st.divider()

# Recent Posts
st.header("📜 Recent Posts")

recent_posts = post_queries.get_recent_posts(limit=20)

if recent_posts:
    for post in recent_posts:
        with st.expander(f"**{post['topic_title'][:60]}...** - {post['username']}"):
            st.caption(f"Posted: {post['created_at'][:10] if post['created_at'] else 'Unknown'}")
            content = post.get('content', '')
            st.markdown(content[:500] + "..." if len(content) > 500 else content)
            if post.get('topic_url'):
                st.markdown(f"[Read on forum]({post['topic_url']})")
else:
    st.info("No recent posts found. Try scraping some forum data first!")
