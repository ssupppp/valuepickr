"""
Chat Page - RAG-based Q&A interface
"""
import streamlit as st
import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from database.db import Database
from database.queries import StockQueries, PostQueries

st.set_page_config(page_title="Chat - ValuePickr", page_icon="💬", layout="wide")

st.title("💬 Chat with ValuePickr Forum")
st.markdown("Ask questions about stock discussions from the forum.")

# Initialize database
@st.cache_resource
def get_db():
    return Database()

db = get_db()
stock_queries = StockQueries(db)
post_queries = PostQueries(db)

# Sidebar - Stock filter
with st.sidebar:
    st.header("Filters")

    # Get available stocks
    stocks = stock_queries.get_all_stocks(limit=50)
    stock_names = ["All Stocks"] + [s['name'] for s in stocks]

    selected_stock = st.selectbox("Filter by Stock", stock_names)

    st.divider()

    # Stats
    st.header("Database Stats")
    stats = db.get_stats()
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Topics", stats.get('topics', 0))
        st.metric("Stocks", stats.get('stocks', 0))
    with col2:
        st.metric("Posts", stats.get('posts', 0))
        st.metric("Mentions", stats.get('stock_mentions', 0))

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("Ask about ValuePickr discussions..."):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.markdown(prompt)

    # Generate response
    with st.chat_message("assistant"):
        with st.spinner("Searching forum discussions..."):
            # Simple keyword search (will be replaced with RAG when embeddings work)
            if selected_stock != "All Stocks":
                posts = post_queries.get_posts_for_stock(selected_stock, limit=10)
            else:
                posts = post_queries.search_posts(prompt, limit=10)

            if posts:
                # Build response from found posts
                response = f"Found {len(posts)} relevant discussions:\n\n"

                for i, post in enumerate(posts[:5], 1):
                    response += f"**{i}. {post.get('topic_title', 'Unknown Topic')}**\n"
                    response += f"*By {post.get('username', 'unknown')}*\n\n"
                    content = post.get('content', '')[:300]
                    response += f"> {content}...\n\n"
                    response += f"[Read more]({post.get('topic_url', '')})\n\n"
                    response += "---\n\n"

                st.markdown(response)
            else:
                response = "I couldn't find any relevant discussions for your query. Try different keywords or remove filters."
                st.warning(response)

        st.session_state.messages.append({"role": "assistant", "content": response})

# Clear chat button
if st.button("Clear Chat"):
    st.session_state.messages = []
    st.rerun()
