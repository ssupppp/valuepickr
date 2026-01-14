"""
Vector store for forum content using ChromaDB
"""
import json
from pathlib import Path
from typing import Optional
import chromadb
from chromadb.utils import embedding_functions


class VectorStore:
    def __init__(self, persist_dir: str = None, collection_name: str = "valuepickr"):
        # Use absolute path relative to this file
        if persist_dir is None:
            persist_dir = Path(__file__).parent.parent / "data" / "chromadb"
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)

        # Initialize ChromaDB with persistence
        self.client = chromadb.PersistentClient(path=str(self.persist_dir))

        # Use sentence-transformers for embeddings (free, local)
        self.embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )

        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            embedding_function=self.embedding_fn,
            metadata={"description": "ValuePickr forum content"}
        )

    def add_chunks(self, chunks: list, batch_size: int = 100):
        """Add chunks to the vector store"""
        print(f"Adding {len(chunks)} chunks to vector store...")

        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]

            ids = []
            documents = []
            metadatas = []

            for j, chunk in enumerate(batch):
                # Create unique ID
                chunk_id = f"{chunk['metadata']['topic_id']}_{chunk['metadata']['post_id']}_{chunk['metadata'].get('chunk_index', 0)}"
                ids.append(chunk_id)
                documents.append(chunk["text"])
                metadatas.append(chunk["metadata"])

            self.collection.add(
                ids=ids,
                documents=documents,
                metadatas=metadatas
            )

            print(f"  Added batch {i // batch_size + 1}/{(len(chunks) - 1) // batch_size + 1}")

        print(f"Vector store now contains {self.collection.count()} documents")

    def search(self, query: str, n_results: int = 5, category_filter: Optional[str] = None) -> list:
        """Search for relevant chunks"""
        where_filter = None
        if category_filter:
            where_filter = {"category": category_filter}

        results = self.collection.query(
            query_texts=[query],
            n_results=n_results,
            where=where_filter,
            include=["documents", "metadatas", "distances"]
        )

        # Format results
        formatted = []
        if results and results["documents"]:
            for i, doc in enumerate(results["documents"][0]):
                formatted.append({
                    "text": doc,
                    "metadata": results["metadatas"][0][i],
                    "distance": results["distances"][0][i] if results["distances"] else None
                })

        return formatted

    def load_from_json(self, json_path: str):
        """Load chunks from a JSON file"""
        with open(json_path, "r", encoding="utf-8") as f:
            chunks = json.load(f)

        self.add_chunks(chunks)

    def get_stats(self) -> dict:
        """Get vector store statistics"""
        return {
            "total_documents": self.collection.count(),
            "persist_dir": str(self.persist_dir)
        }

    def clear(self):
        """Clear all documents from the collection"""
        # Delete and recreate collection
        self.client.delete_collection(self.collection.name)
        self.collection = self.client.get_or_create_collection(
            name="valuepickr",
            embedding_function=self.embedding_fn
        )


if __name__ == "__main__":
    # Test the vector store
    vs = VectorStore()

    # Add some test data
    test_chunks = [
        {
            "text": "IDFC First Bank is showing strong growth in retail deposits.",
            "metadata": {"topic_id": 1, "post_id": 1, "topic_title": "IDFC First Bank", "author": "test"}
        },
        {
            "text": "The management has guided for 20% loan growth this year.",
            "metadata": {"topic_id": 1, "post_id": 2, "topic_title": "IDFC First Bank", "author": "test"}
        }
    ]

    vs.add_chunks(test_chunks)

    # Test search
    results = vs.search("IDFC bank growth")
    for r in results:
        print(f"- {r['text'][:100]}...")
