# ValuePickr Chat

Chat interface to explore Indian stock discussions from the ValuePickr forum.

## Features

- Natural language Q&A about stock discussions
- RAG-powered answers using Groq LLM (Llama 3.1)
- Semantic search across forum posts
- Fallback keyword search when RAG unavailable

**Example questions:**
- "What do members think about IDFC First Bank?"
- "What are the risks of gold loan companies?"
- "Summarize discussions about D-Mart valuation"

## Setup

### Prerequisites
- Python 3.10-3.12
- Groq API key (free at https://console.groq.com/)

### Installation

```bash
pip install -r requirements.txt
```

Create `.env` file:
```
GROQ_API_KEY=your_key_here
```

### Run

1. **Fetch forum data:**
   ```bash
   python -m scraper.smart_scraper
   ```

2. **Start the app:**
   ```bash
   streamlit run app.py
   ```

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                   Streamlit Chat UI                 │
│                      (app.py)                       │
└─────────────────────┬───────────────────────────────┘
                      │
         ┌────────────┴────────────┐
         ▼                         ▼
┌─────────────────┐      ┌─────────────────┐
│   RAG Chain     │      │  Keyword Search │
│  (rag/chain.py) │      │   (fallback)    │
└────────┬────────┘      └────────┬────────┘
         │                        │
         ▼                        ▼
┌─────────────────┐      ┌─────────────────┐
│    ChromaDB     │      │     SQLite      │
│  Vector Store   │      │    Database     │
└─────────────────┘      └─────────────────┘
         │                        │
         └────────────┬───────────┘
                      ▼
┌─────────────────────────────────────────────────────┐
│                     Scraper                         │
│              (scraper/smart_scraper.py)             │
│                                                     │
│  • Discourse API client                             │
│  • Entity extraction (stocks, metrics)             │
│  • Post chunking for embeddings                    │
└─────────────────────────────────────────────────────┘
                      │
                      ▼
           ValuePickr Forum API
```

## Project Structure

```
valuepickr/
├── app.py                  # Chat interface
├── scraper/
│   ├── discourse_api.py    # Forum API client
│   ├── entity_extractor.py # Stock/metric extraction
│   └── smart_scraper.py    # Scraping orchestrator
├── database/
│   ├── db.py               # SQLite operations
│   └── queries.py          # Query helpers
├── rag/
│   ├── vectorstore.py      # ChromaDB search
│   └── chain.py            # RAG with Groq LLM
└── data/
    ├── valuepickr.db       # SQLite database
    └── chromadb/           # Vector embeddings
```

## Tech Stack

| Component | Technology |
|-----------|------------|
| UI | Streamlit |
| Database | SQLite |
| Vector DB | ChromaDB |
| Embeddings | sentence-transformers |
| LLM | Groq API (Llama 3.1 70B) |

## License

MIT
