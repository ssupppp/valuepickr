# ValuePickr Forum Intelligence System

A comprehensive system to extract insights from ValuePickr forum discussions about Indian stocks.

## Features

### 1. Chat Interface
Ask natural language questions about stock discussions:
- "What do members think about IDFC First Bank?"
- "What are the risks of gold loan companies?"
- "Summarize discussions about D-Mart valuation"

### 2. Stock Research Dashboard
- View all stocks mentioned on the forum
- See extracted financial metrics (PE, ROE, EPS, etc.)
- Search and filter stocks
- View discussion history for each stock

### 3. Activity Tracker
- Trending stocks by mentions
- Most active topics
- Top contributors
- Recent activity summary

## Setup

### Prerequisites
- Python 3.10, 3.11, or 3.12 (NOT 3.14 - dependency compatibility issues)
- Groq API key (free) for LLM features

### Installation

1. **Install Python 3.12** from https://www.python.org/downloads/release/python-3120/

2. **Clone/Download the project**

3. **Install dependencies**:
   ```bash
   cd valuepickr-chat
   pip install -r requirements.txt
   ```

4. **Set up Groq API key** (for chat features):
   - Get a free key from https://console.groq.com/
   - Create `.env` file:
     ```
     GROQ_API_KEY=your_key_here
     ```

### Running the System

1. **Scrape forum data** (first time):
   ```bash
   python -m scraper.smart_scraper
   ```
   This will:
   - Fetch recent topics from Stock Opportunities category
   - Extract stock names and financial metrics
   - Save to SQLite database

2. **Start the app**:
   ```bash
   streamlit run app.py
   ```

3. Open http://localhost:8501 in your browser

## Project Structure

```
valuepickr-chat/
├── app.py                     # Main Streamlit app (landing page)
├── pages/
│   ├── 1_Chat.py              # Chat interface
│   ├── 2_Stocks.py            # Stock research dashboard
│   └── 3_Tracker.py           # Activity tracker
├── scraper/
│   ├── discourse_api.py       # Discourse forum API client
│   ├── entity_extractor.py    # Extract stocks & metrics from text
│   └── smart_scraper.py       # Main scraping logic
├── database/
│   ├── db.py                  # SQLite database operations
│   └── queries.py             # Common database queries
├── rag/
│   ├── vectorstore.py         # ChromaDB for semantic search
│   └── chain.py               # RAG query chain
├── data/
│   └── valuepickr.db          # SQLite database
├── requirements.txt
└── .env                       # API keys (create from .env.example)
```

## Data Extracted

### Stock Information
- Stock names (with alias resolution)
- Mention counts
- Discussion context

### Financial Metrics
- PE ratio
- ROE (Return on Equity)
- ROA (Return on Assets)
- NIM (Net Interest Margin)
- EPS (Earnings Per Share)
- CAGR
- NPA/GNPA/NNPA
- CASA ratio
- Dividend yield

## Configuration

Edit `scraper/smart_scraper.py` to customize:
- `max_topics`: Number of topics to fetch (default: 30)
- `max_posts_per_topic`: Posts per topic (default: 50)
- `cutoff_date`: Only fetch recent posts (default: 2 years)

## Tech Stack

| Component | Technology |
|-----------|------------|
| Database | SQLite |
| Vector DB | ChromaDB |
| Embeddings | sentence-transformers |
| LLM | Groq API (Llama 3) |
| UI | Streamlit |
| Web Scraping | Discourse JSON API |

## Deployment

### Streamlit Cloud (Free)
1. Push to GitHub
2. Go to https://streamlit.io/cloud
3. Connect your repo
4. Add `GROQ_API_KEY` to Secrets
5. Deploy

Note: You'll need to include pre-scraped data or set up a way to run the scraper.

## License

MIT
