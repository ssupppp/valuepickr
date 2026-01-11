"""
RAG Chain - connects vector search with LLM for question answering
"""
import os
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
        self.model = "llama-3.1-70b-versatile"  # Fast and capable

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

    def _build_prompt(self, question: str, context: str) -> str:
        """Build the prompt for the LLM"""
        return f"""You are a research assistant that ONLY summarizes ValuePickr forum discussions.

STRICT RULES:
- You can ONLY use information from the forum posts provided below
- NEVER use your general knowledge about stocks, companies, or markets
- If the forum posts don't contain relevant information, say "The forum discussions don't cover this topic"
- Every claim must be attributed to a specific forum post (mention author or topic)
- Do not speculate or add information not present in the sources

Forum Posts:
{context}

Question: {question}

Respond by summarizing ONLY what forum members said. If the posts don't answer the question, say so clearly."""

    def query(self, question: str, n_results: int = 5, category_filter: Optional[str] = None) -> dict:
        """
        Answer a question using RAG

        Returns:
            dict with 'answer' and 'sources'
        """
        # Step 1: Retrieve relevant chunks
        results = self.vectorstore.search(
            query=question,
            n_results=n_results,
            category_filter=category_filter
        )

        if not results:
            return {
                "answer": "I couldn't find any relevant discussions in the forum for your question.",
                "sources": []
            }

        # Step 2: Build context
        context = self._build_context(results)

        # Step 3: Generate answer
        prompt = self._build_prompt(question, context)

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You summarize forum discussions. You have no knowledge outside the provided text. Never add external information."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=1000
            )

            answer = response.choices[0].message.content

        except Exception as e:
            answer = f"Error generating response: {str(e)}"

        # Step 4: Format sources
        sources = []
        for r in results:
            meta = r["metadata"]
            sources.append({
                "title": meta.get("topic_title", "Unknown"),
                "author": meta.get("author", "Unknown"),
                "url": meta.get("url", "")
            })

        return {
            "answer": answer,
            "sources": sources
        }


if __name__ == "__main__":
    # Test the RAG chain
    chain = RAGChain()

    result = chain.query("What do forum members think about banking stocks?")
    print("Answer:", result["answer"])
    print("\nSources:")
    for s in result["sources"]:
        print(f"  - {s['title']} by {s['author']}")
