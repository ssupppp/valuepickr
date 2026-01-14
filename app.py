"""
ValuePickr Chat - Modern AI-powered stock research assistant
"""
import streamlit as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from rag.chain import RAGChain

# Page config
st.set_page_config(
    page_title="ValuePickr Chat",
    page_icon="💹",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Custom CSS for modern chat interface
st.markdown("""
<style>
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}

    /* Main container */
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 800px;
    }

    /* Chat messages */
    .stChatMessage {
        background: transparent !important;
    }

    /* User message styling */
    [data-testid="stChatMessageContent"] {
        font-size: 1rem;
        line-height: 1.6;
    }

    /* Analysis card styling */
    .analysis-card {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border-radius: 16px;
        padding: 1.5rem;
        margin: 1rem 0;
        border: 1px solid #2a2a4a;
        box-shadow: 0 4px 20px rgba(0,0,0,0.3);
    }

    .stock-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 1rem;
        padding-bottom: 1rem;
        border-bottom: 1px solid #2a2a4a;
    }

    .stock-name {
        font-size: 1.5rem;
        font-weight: 700;
        color: #ffffff;
        margin: 0;
    }

    .sentiment-badge {
        padding: 0.4rem 1rem;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }

    .sentiment-bullish {
        background: linear-gradient(135deg, #00b894 0%, #00a085 100%);
        color: white;
    }

    .sentiment-bearish {
        background: linear-gradient(135deg, #e74c3c 0%, #c0392b 100%);
        color: white;
    }

    .sentiment-mixed {
        background: linear-gradient(135deg, #f39c12 0%, #d68910 100%);
        color: white;
    }

    .sentiment-neutral {
        background: linear-gradient(135deg, #636e72 0%, #535c5f 100%);
        color: white;
    }

    .quick-take {
        font-size: 1.1rem;
        color: #b8c5d6;
        margin: 1rem 0;
        padding: 1rem;
        background: rgba(255,255,255,0.05);
        border-radius: 8px;
        border-left: 4px solid #667eea;
    }

    .case-section {
        margin: 1.5rem 0;
    }

    .case-title {
        font-size: 0.9rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-bottom: 0.75rem;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }

    .bull-title {
        color: #00b894;
    }

    .bear-title {
        color: #e74c3c;
    }

    .case-list {
        list-style: none;
        padding: 0;
        margin: 0;
    }

    .case-list li {
        padding: 0.5rem 0;
        padding-left: 1.5rem;
        position: relative;
        color: #d1d8e0;
        font-size: 0.95rem;
        line-height: 1.5;
    }

    .case-list li::before {
        content: "";
        position: absolute;
        left: 0;
        top: 0.9rem;
        width: 8px;
        height: 8px;
        border-radius: 50%;
    }

    .bull-list li::before {
        background: #00b894;
    }

    .bear-list li::before {
        background: #e74c3c;
    }

    .metrics-section {
        display: flex;
        flex-wrap: wrap;
        gap: 0.75rem;
        margin: 1.5rem 0;
        padding: 1rem;
        background: rgba(255,255,255,0.03);
        border-radius: 8px;
    }

    .metric-chip {
        background: rgba(102, 126, 234, 0.2);
        color: #a8b8ea;
        padding: 0.4rem 0.8rem;
        border-radius: 6px;
        font-size: 0.85rem;
        font-weight: 500;
    }

    .detailed-analysis {
        color: #b8c5d6;
        line-height: 1.7;
        font-size: 0.95rem;
        margin-top: 1.5rem;
        padding-top: 1.5rem;
        border-top: 1px solid #2a2a4a;
    }

    .sources-section {
        margin-top: 1.5rem;
        padding-top: 1rem;
        border-top: 1px solid #2a2a4a;
    }

    .sources-title {
        font-size: 0.8rem;
        color: #636e72;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-bottom: 0.75rem;
    }

    .source-link {
        display: block;
        color: #667eea;
        text-decoration: none;
        font-size: 0.85rem;
        padding: 0.3rem 0;
        transition: color 0.2s;
    }

    .source-link:hover {
        color: #a8b8ea;
    }

    /* Welcome screen */
    .welcome-container {
        text-align: center;
        padding: 3rem 1rem;
    }

    .welcome-title {
        font-size: 2.5rem;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin-bottom: 0.5rem;
    }

    .welcome-subtitle {
        color: #636e72;
        font-size: 1.1rem;
        margin-bottom: 2rem;
    }

    .example-queries {
        display: flex;
        flex-wrap: wrap;
        justify-content: center;
        gap: 0.75rem;
        margin-top: 2rem;
    }

    .example-chip {
        background: rgba(102, 126, 234, 0.1);
        color: #667eea;
        padding: 0.6rem 1rem;
        border-radius: 20px;
        font-size: 0.9rem;
        cursor: pointer;
        transition: all 0.2s;
        border: 1px solid rgba(102, 126, 234, 0.3);
    }

    .example-chip:hover {
        background: rgba(102, 126, 234, 0.2);
        transform: translateY(-2px);
    }

    /* Chat input styling */
    .stChatInput {
        border-radius: 12px !important;
    }

    .stChatInput > div {
        border-radius: 12px !important;
    }
</style>
""", unsafe_allow_html=True)

# Initialize RAG chain
@st.cache_resource
def get_chain():
    try:
        return RAGChain()
    except Exception as e:
        st.error(f"Failed to initialize: {e}")
        return None

chain = get_chain()

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

def get_sentiment_badge(sentiment: str) -> str:
    """Generate HTML for sentiment badge"""
    sentiment_lower = sentiment.lower()
    emoji_map = {
        "bullish": "🟢",
        "bearish": "🔴",
        "mixed": "🟡",
        "neutral": "⚪"
    }
    emoji = emoji_map.get(sentiment_lower, "⚪")
    return f'<span class="sentiment-badge sentiment-{sentiment_lower}">{emoji} {sentiment}</span>'

def render_analysis_card(result: dict) -> str:
    """Render structured analysis as HTML card"""
    stock_name = result.get("stock_name", "Analysis")
    sentiment = result.get("sentiment", "neutral")
    quick_take = result.get("quick_take", "")
    bull_case = result.get("bull_case", [])
    bear_case = result.get("bear_case", [])
    key_metrics = result.get("key_metrics", {})
    detailed_analysis = result.get("detailed_analysis", "")
    sources = result.get("sources", [])

    # Build bull case HTML
    bull_html = ""
    if bull_case:
        bull_items = "".join([f"<li>{point}</li>" for point in bull_case])
        bull_html = f"""
        <div class="case-section">
            <div class="case-title bull-title">✓ Bull Case</div>
            <ul class="case-list bull-list">{bull_items}</ul>
        </div>
        """

    # Build bear case HTML
    bear_html = ""
    if bear_case:
        bear_items = "".join([f"<li>{point}</li>" for point in bear_case])
        bear_html = f"""
        <div class="case-section">
            <div class="case-title bear-title">✗ Bear Case / Risks</div>
            <ul class="case-list bear-list">{bear_items}</ul>
        </div>
        """

    # Build metrics HTML
    metrics_html = ""
    if key_metrics:
        chips = "".join([f'<span class="metric-chip">{k}: {v}</span>' for k, v in key_metrics.items()])
        metrics_html = f'<div class="metrics-section">{chips}</div>'

    # Build sources HTML
    sources_html = ""
    if sources:
        source_links = "".join([
            f'<a href="{s["url"]}" target="_blank" class="source-link">📄 {s["title"]} — {s["author"]}</a>'
            for s in sources[:4]
        ])
        sources_html = f"""
        <div class="sources-section">
            <div class="sources-title">📚 Sources ({len(sources)} discussions)</div>
            {source_links}
        </div>
        """

    return f"""
    <div class="analysis-card">
        <div class="stock-header">
            <h2 class="stock-name">📊 {stock_name}</h2>
            {get_sentiment_badge(sentiment)}
        </div>

        <div class="quick-take">
            {quick_take}
        </div>

        {bull_html}
        {bear_html}
        {metrics_html}

        <div class="detailed-analysis">
            {detailed_analysis}
        </div>

        {sources_html}
    </div>
    """

# Welcome screen when no messages
if not st.session_state.messages:
    st.markdown("""
    <div class="welcome-container">
        <h1 class="welcome-title">ValuePickr Chat</h1>
        <p class="welcome-subtitle">AI-powered insights from India's premier value investing community</p>
        <p style="color: #888; font-size: 0.9rem;">Ask about any stock discussed on the ValuePickr forum</p>
        <div class="example-queries">
            <span class="example-chip">Tell me about IDFC First Bank</span>
            <span class="example-chip">What are the risks of PVR?</span>
            <span class="example-chip">Banking stocks outlook</span>
            <span class="example-chip">Best small cap opportunities</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        if message["role"] == "assistant" and "card_html" in message:
            st.markdown(message["card_html"], unsafe_allow_html=True)
        else:
            st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("Ask about any stock..."):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.markdown(prompt)

    # Generate response
    with st.chat_message("assistant"):
        if chain:
            with st.spinner("Analyzing forum discussions..."):
                result = chain.query(prompt)
                card_html = render_analysis_card(result)
                st.markdown(card_html, unsafe_allow_html=True)

            st.session_state.messages.append({
                "role": "assistant",
                "content": result.get("quick_take", ""),
                "card_html": card_html
            })
        else:
            error_msg = "Chat is not available. Please check your API key."
            st.error(error_msg)
            st.session_state.messages.append({"role": "assistant", "content": error_msg})

# Minimal sidebar
with st.sidebar:
    st.markdown("### Settings")
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.markdown("---")
    st.markdown("""
    <p style="font-size: 0.75rem; color: #666;">
    Data from <a href="https://forum.valuepickr.com" target="_blank">ValuePickr Forum</a><br>
    Powered by Groq + Llama 3.3
    </p>
    """, unsafe_allow_html=True)
