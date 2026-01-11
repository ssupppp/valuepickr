"""
ValuePickr Forum Intelligence - Chat Interface
"""
import streamlit as st
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from database.db import Database
from database.queries import PostQueries

# Page config
st.set_page_config(
    page_title="ValuePickr Chat",
    page_icon="💬",
    layout="centered"
)

# Initialize database
@st.cache_resource
def get_db():
    return Database()

# Initialize RAG chain (lazy load to handle missing API key gracefully)
@st.cache_resource
def get_rag_chain():
    try:
        from rag.chain import RAGChain
        return RAGChain()
    except Exception as e:
        return None

# Header
st.title("💬 ValuePickr Chat")
st.caption("Ask questions about Indian stock discussions from ValuePickr forum")

# Check if data exists
try:
    db = get_db()
    stats = db.get_stats()
    has_data = stats.get('posts', 0) > 0
except Exception:
    has_data = False
    stats = {}

# No data state
if not has_data:
    st.warning("No forum data found. Run the scraper first:")
    st.code("python -m scraper.smart_scraper", language="bash")
    st.stop()

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Sidebar with stats and settings
with st.sidebar:
    st.header("Stats")
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Posts", stats.get('posts', 0))
        st.metric("Stocks", stats.get('stocks', 0))
    with col2:
        st.metric("Topics", stats.get('topics', 0))
        st.metric("Mentions", stats.get('stock_mentions', 0))

    st.divider()

    # RAG status
    rag_chain = get_rag_chain()
    if rag_chain:
        st.success("RAG: Connected")
    else:
        st.warning("RAG: Unavailable (check GROQ_API_KEY)")
        st.caption("Using keyword search as fallback")

    st.divider()

    if st.button("Clear Chat"):
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.caption("Data from [ValuePickr Forum](https://forum.valuepickr.com/)")

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("Ask about stocks discussed on ValuePickr..."):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.markdown(prompt)

    # Generate response
    with st.chat_message("assistant"):
        with st.spinner("Searching forum discussions..."):
            rag_chain = get_rag_chain()

            if rag_chain:
                # Use RAG for intelligent answers
                result = rag_chain.query(prompt, n_results=5)
                response = result["answer"]

                # Add sources if available
                if result.get("sources"):
                    response += "\n\n**Sources:**\n"
                    for src in result["sources"][:3]:
                        if src.get("url"):
                            response += f"- [{src['title']}]({src['url']})\n"
                        else:
                            response += f"- {src['title']} by {src['author']}\n"
            else:
                # Fallback to keyword search
                post_queries = PostQueries(db)
                posts = post_queries.search_posts(prompt, limit=5)

                if posts:
                    response = f"Found {len(posts)} relevant discussions:\n\n"
                    for i, post in enumerate(posts[:5], 1):
                        response += f"**{i}. {post.get('topic_title', 'Unknown')}**\n"
                        response += f"*By {post.get('username', 'unknown')}*\n\n"
                        content = post.get('content', '')[:300]
                        response += f"> {content}...\n\n"
                        if post.get('topic_url'):
                            response += f"[Read more]({post['topic_url']})\n\n"
                else:
                    response = "I couldn't find relevant discussions. Try different keywords."

            st.markdown(response)

    st.session_state.messages.append({"role": "assistant", "content": response})
