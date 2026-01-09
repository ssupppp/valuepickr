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
        return f"""You are a helpful assistant that answers questions about stock discussions from the ValuePickr forum.

Use ONLY the following forum discussions to answer the question. If the information isn't in the provided context, say so.
Always cite which source(s) you used by mentioning the topic title or author.

Forum Discussions:
{context}

Question: {question}

Instructions:
- Answer based ONLY on the provided forum discussions
- Be concise but comprehensive
- Mention specific insights, opinions, or data points from the discussions
- If multiple viewpoints exist, present them
- At the end, list the source URLs so the user can read more

Answer:"""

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
                    {"role": "system", "content": "You are a helpful investment research assistant."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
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
