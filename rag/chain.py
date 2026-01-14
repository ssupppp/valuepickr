"""
RAG Chain - connects vector search with LLM for question answering
"""
import os
import json
from typing import Optional
from groq import Groq
from dotenv import load_dotenv
from .vectorstore import VectorStore

load_dotenv()


class RAGChain:
    def __init__(self, vectorstore: Optional[VectorStore] = None):
        self.vectorstore = vectorstore or VectorStore()

        # Initialize Groq client
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not found in environment variables")

        self.client = Groq(api_key=api_key)
        self.model = "llama-3.3-70b-versatile"

    def _build_context(self, results: list) -> str:
        """Build context string from search results"""
        context_parts = []

        for i, r in enumerate(results, 1):
            meta = r["metadata"]
            context_parts.append(
                f"[Source {i}]\n"
                f"Topic: {meta.get('topic_title', 'Unknown')}\n"
                f"Author: {meta.get('author', 'Unknown')}\n"
                f"URL: {meta.get('url', '')}\n"
                f"Content: {r['text']}\n"
            )

        return "\n---\n".join(context_parts)

    def _build_structured_prompt(self, question: str, context: str) -> str:
        """Build prompt for structured stock analysis output"""
        return f"""You are an expert investment research assistant analyzing discussions from the ValuePickr forum (India's premier value investing community).

Analyze the following forum discussions and provide a structured response.

Forum Discussions:
{context}

User Question: {question}

IMPORTANT: Respond in valid JSON format with this exact structure:
{{
    "stock_name": "Name of the primary stock being discussed (or 'Multiple Stocks' or 'General Discussion')",
    "sentiment": "bullish" | "bearish" | "mixed" | "neutral",
    "quick_take": "One compelling sentence summarizing the community's view",
    "bull_case": ["Point 1 supporting the stock", "Point 2", "Point 3"],
    "bear_case": ["Risk or concern 1", "Risk 2", "Risk 3"],
    "key_metrics": {{"metric_name": "value"}},
    "detailed_analysis": "2-3 paragraph detailed analysis based on the discussions",
    "not_enough_data": false
}}

Rules:
1. Base your analysis ONLY on the provided forum discussions
2. If the question is not about a specific stock, adapt the format appropriately
3. If there's not enough relevant data, set "not_enough_data" to true and explain in detailed_analysis
4. Extract any financial metrics mentioned (PE, ROE, growth rates, etc.)
5. Be specific - cite authors and their opinions
6. Keep bull_case and bear_case to 2-4 points each
7. Ensure valid JSON - escape quotes properly

JSON Response:"""

    def query(self, question: str, n_results: int = 6, category_filter: Optional[str] = None) -> dict:
        """
        Answer a question using RAG with structured output

        Returns:
            dict with structured analysis
        """
        # Step 1: Retrieve relevant chunks
        results = self.vectorstore.search(
            query=question,
            n_results=n_results,
            category_filter=category_filter
        )

        if not results:
            return {
                "stock_name": "Unknown",
                "sentiment": "neutral",
                "quick_take": "No relevant discussions found in the forum.",
                "bull_case": [],
                "bear_case": [],
                "key_metrics": {},
                "detailed_analysis": "I couldn't find any relevant discussions in the forum for your question. Try asking about specific stocks discussed on ValuePickr.",
                "not_enough_data": True,
                "sources": []
            }

        # Step 2: Build context
        context = self._build_context(results)

        # Step 3: Generate structured answer
        prompt = self._build_structured_prompt(question, context)

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a financial research assistant. Always respond with valid JSON only, no markdown or extra text."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                max_tokens=1500
            )

            raw_response = response.choices[0].message.content.strip()

            # Clean up response - remove markdown code blocks if present
            if raw_response.startswith("```"):
                raw_response = raw_response.split("```")[1]
                if raw_response.startswith("json"):
                    raw_response = raw_response[4:]
            raw_response = raw_response.strip()

            # Parse JSON
            parsed = json.loads(raw_response)

        except json.JSONDecodeError as e:
            # Fallback to unstructured response
            parsed = {
                "stock_name": "Analysis",
                "sentiment": "neutral",
                "quick_take": "Analysis completed",
                "bull_case": [],
                "bear_case": [],
                "key_metrics": {},
                "detailed_analysis": raw_response if 'raw_response' in dir() else str(e),
                "not_enough_data": False
            }
        except Exception as e:
            parsed = {
                "stock_name": "Error",
                "sentiment": "neutral",
                "quick_take": "An error occurred",
                "bull_case": [],
                "bear_case": [],
                "key_metrics": {},
                "detailed_analysis": f"Error generating response: {str(e)}",
                "not_enough_data": True
            }

        # Add sources
        sources = []
        for r in results:
            meta = r["metadata"]
            sources.append({
                "title": meta.get("topic_title", "Unknown"),
                "author": meta.get("author", "Unknown"),
                "url": meta.get("url", "")
            })

        parsed["sources"] = sources
        return parsed


if __name__ == "__main__":
    # Test the RAG chain
    chain = RAGChain()

    result = chain.query("What do forum members think about IDFC First Bank?")
    print(json.dumps(result, indent=2))
