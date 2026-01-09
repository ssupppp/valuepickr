"""
Stock Dashboard - View and research stocks discussed on forum
"""
import streamlit as st
import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from database.db import Database
from database.queries import StockQueries, PostQueries

st.set_page_config(page_title="Stocks - ValuePickr", page_icon="📊", layout="wide")

st.title("📊 Stock Research Dashboard")
st.markdown("Explore stocks discussed on ValuePickr forum with extracted financial metrics.")

# Initialize database
@st.cache_resource
def get_db():
    return Database()

db = get_db()
stock_queries = StockQueries(db)
post_queries = PostQueries(db)

# Sidebar - Search and filters
with st.sidebar:
    st.header("Search Stocks")
    search_query = st.text_input("Search by name", placeholder="e.g., IDFC, Bank, Finance")

    st.divider()

    st.header("Quick Filters")
    show_trending = st.checkbox("Show Trending (30 days)", value=True)

    min_mentions = st.slider("Minimum Mentions", 0, 50, 5)

# Main content
if search_query:
    stocks = stock_queries.search_stocks(search_query)
    st.subheader(f"Search Results: '{search_query}'")
elif show_trending:
    stocks = stock_queries.get_trending_stocks(days=30, limit=30)
    st.subheader("Trending Stocks (Last 30 Days)")
else:
    stocks = stock_queries.get_all_stocks(limit=50)
    st.subheader("All Stocks by Mentions")

# Filter by minimum mentions
stocks = [s for s in stocks if s.get('mention_count', 0) >= min_mentions or s.get('recent_mentions', 0) >= min_mentions]

if not stocks:
    st.info("No stocks found. Try scraping some forum data first!")
else:
    # Display stocks in a grid
    cols = st.columns(3)

    for i, stock in enumerate(stocks):
        with cols[i % 3]:
            with st.container(border=True):
                st.subheader(stock['name'])

                mentions = stock.get('mention_count', 0) or stock.get('recent_mentions', 0)
                st.metric("Mentions", mentions)

                # Get latest metrics
                metrics = stock_queries.get_latest_metrics(stock['id'])
                if metrics:
                    metric_cols = st.columns(2)
                    for j, (metric, value) in enumerate(list(metrics.items())[:4]):
                        with metric_cols[j % 2]:
                            st.caption(f"{metric}: {value}")

                # View details button
                if st.button(f"View Details", key=f"view_{stock['id']}"):
                    st.session_state['selected_stock'] = stock

# Stock Details Modal
if 'selected_stock' in st.session_state:
    stock = st.session_state['selected_stock']

    st.divider()
    st.header(f"📈 {stock['name']}")

    # Tabs for different views
    tab1, tab2, tab3 = st.tabs(["Financial Metrics", "Recent Mentions", "Discussion History"])

    with tab1:
        st.subheader("Extracted Financial Metrics")
        financials = stock_queries.get_stock_financials(stock['id'])

        if financials:
            # Group by metric
            metrics_by_type = {}
            for f in financials:
                metric = f['metric']
                if metric not in metrics_by_type:
                    metrics_by_type[metric] = []
                metrics_by_type[metric].append(f)

            for metric, values in metrics_by_type.items():
                st.markdown(f"**{metric}**")
                for v in values[:3]:  # Show last 3 values
                    st.caption(f"  {v['value']} - by {v['username']} in '{v['topic_title'][:30]}...'")
        else:
            st.info("No financial metrics extracted for this stock yet.")

    with tab2:
        st.subheader("Recent Mentions")
        mentions = stock_queries.get_stock_mentions_with_context(stock['id'], limit=10)

        if mentions:
            for m in mentions:
                with st.container(border=True):
                    st.markdown(f"**{m['topic_title']}**")
                    st.caption(f"By {m['username']} on {m['created_at'][:10] if m['created_at'] else 'Unknown'}")
                    st.markdown(f"> {m['context'][:300]}...")
                    st.markdown(f"[Read full post]({m['topic_url']})")
        else:
            st.info("No recent mentions found.")

    with tab3:
        st.subheader("Discussion History")
        posts = post_queries.get_posts_for_stock(stock['name'], limit=20)

        if posts:
            for post in posts:
                with st.expander(f"{post['topic_title'][:50]}... - {post['username']}"):
                    st.markdown(post['content'][:500] + "..." if len(post.get('content', '')) > 500 else post.get('content', ''))
                    st.markdown(f"[View on forum]({post['topic_url']})")
        else:
            st.info("No discussion history found.")

    # Close button
    if st.button("Close Details"):
        del st.session_state['selected_stock']
        st.rerun()
