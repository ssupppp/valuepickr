"""
ValuePickr Forum Intelligence System - Main App
"""
import streamlit as st
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from database.db import Database

# Page config
st.set_page_config(
    page_title="ValuePickr Intelligence",
    page_icon="📈",
    layout="wide"
)

# Initialize database
@st.cache_resource
def get_db():
    return Database()

# Header
st.title("📈 ValuePickr Forum Intelligence")
st.markdown("Extract insights from ValuePickr forum discussions about Indian stocks.")

# Check if data exists
try:
    db = get_db()
    stats = db.get_stats()
    has_data = stats.get('posts', 0) > 0
except Exception:
    has_data = False
    stats = {}

# Main content
if not has_data:
    st.warning("No data found! Please run the scraper first to fetch forum data.")

    st.markdown("""
    ### Getting Started

    1. **Install Dependencies** (requires Python 3.10-3.12):
       ```bash
       pip install -r requirements.txt
       ```

    2. **Run the Smart Scraper**:
       ```bash
       python -m scraper.smart_scraper
       ```

    3. **Start the App**:
       ```bash
       streamlit run app.py
       ```
    """)

else:
    # Dashboard with stats
    st.header("Dashboard")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Topics", stats.get('topics', 0))

    with col2:
        st.metric("Posts", stats.get('posts', 0))

    with col3:
        st.metric("Stocks Tracked", stats.get('stocks', 0))

    with col4:
        st.metric("Stock Mentions", stats.get('stock_mentions', 0))

    st.divider()

    # Feature cards
    st.header("Features")

    col1, col2, col3 = st.columns(3)

    with col1:
        with st.container(border=True):
            st.subheader("💬 Chat")
            st.markdown("""
            Ask questions about stock discussions in natural language.

            **Examples:**
            - What do members think about IDFC First Bank?
            - What are the risks of gold loan companies?
            - Summarize discussions about D-Mart valuation
            """)
            st.page_link("pages/1_Chat.py", label="Go to Chat", icon="💬")

    with col2:
        with st.container(border=True):
            st.subheader("📊 Stock Research")
            st.markdown("""
            View all stocks mentioned on the forum with extracted metrics.

            **Features:**
            - Search stocks by name
            - View PE, ROE, EPS and other metrics
            - See recent mentions with context
            """)
            st.page_link("pages/2_Stocks.py", label="Go to Stocks", icon="📊")

    with col3:
        with st.container(border=True):
            st.subheader("📈 Activity Tracker")
            st.markdown("""
            Monitor forum activity and trending discussions.

            **Features:**
            - Trending stocks by mentions
            - Most active topics
            - Top contributors
            """)
            st.page_link("pages/3_Tracker.py", label="Go to Tracker", icon="📈")

# Sidebar
with st.sidebar:
    st.header("About")
    st.markdown("""
    This tool helps you research stocks discussed on the
    [ValuePickr Forum](https://forum.valuepickr.com/).

    **Data Sources:**
    - Stock Opportunities category
    - Recent discussions (last 2 years)

    **Extracted Data:**
    - Stock names and mentions
    - Financial metrics (PE, ROE, etc.)
    - Discussion context
    """)

    st.divider()

    st.header("Quick Stats")
    if has_data:
        st.caption(f"📝 {stats.get('posts', 0)} posts indexed")
        st.caption(f"📊 {stats.get('stocks', 0)} stocks tracked")
        st.caption(f"💬 {stats.get('stock_mentions', 0)} mentions extracted")
        st.caption(f"📈 {stats.get('financials', 0)} metrics extracted")
    else:
        st.caption("No data loaded yet")

    st.divider()

    if st.button("Refresh Data", type="secondary"):
        st.cache_resource.clear()
        st.rerun()
