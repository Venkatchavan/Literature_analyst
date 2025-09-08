"""Vector store implementation using ChromaDB for literary text embeddings."""

import logging
import uuid
from typing import List, Dict, Any, Optional, Tuple
import chromadb
from chromadb.config import Settings
import numpy as np

from ..utils.config import VECTOR_DB_CONFIG

logger = logging.getLogger(__name__)

class VectorStore:
    """Manages vector embeddings and retrieval using ChromaDB."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the vector store.
        
        Args:
            config: Configuration dictionary for the vector database
        """
        self.config = config or VECTOR_DB_CONFIG
        self.client = None
        self.collection = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the ChromaDB client and collection."""
        try:
            # Initialize ChromaDB client
            self.client = chromadb.PersistentClient(
                path=self.config["persist_directory"],
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            # Get or create collection
            self.collection = self.client.get_or_create_collection(
                name=self.config["collection_name"],
                metadata={"hnsw:space": self.config["distance_function"]}
            )
            
            logger.info(f"Initialized vector store with collection: {self.config['collection_name']}")
            
        except Exception as e:
            logger.error(f"Failed to initialize vector store: {str(e)}")
            raise
    
    def add_documents(self, documents: List[Dict[str, Any]], embeddings: List[List[float]]) -> List[str]:
        """
        Add documents with their embeddings to the vector store.
        
        Args:
            documents: List of document dictionaries with 'text' and 'metadata'
            embeddings: List of embedding vectors
            
        Returns:
            List of document IDs
        """
        if len(documents) != len(embeddings):
            raise ValueError("Number of documents must match number of embeddings")
        
        # Generate unique IDs for documents
        doc_ids = [str(uuid.uuid4()) for _ in documents]
        
        # Extract texts and metadata
        texts = [doc["text"] for doc in documents]
        metadatas = [doc["metadata"] for doc in documents]
        
        try:
            # Add to ChromaDB
            self.collection.add(
                ids=doc_ids,
                documents=texts,
                metadatas=metadatas,
                embeddings=embeddings
            )
            
            logger.info(f"Added {len(documents)} documents to vector store")
            return doc_ids
            
        except Exception as e:
            logger.error(f"Failed to add documents to vector store: {str(e)}")
            raise
    
    def similarity_search(
        self, 
        query_embedding: List[float], 
        k: int = 10,
        metadata_filter: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Perform similarity search using query embedding.
        
        Args:
            query_embedding: Query vector
            k: Number of results to return
            metadata_filter: Optional metadata filter
            
        Returns:
            List of similar documents with scores
        """
        try:
            # Perform query
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=k,
                where=metadata_filter
            )
            
            # Format results
            documents = []
            for i in range(len(results["ids"][0])):
                doc = {
                    "id": results["ids"][0][i],
                    "text": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "distance": results["distances"][0][i] if "distances" in results else None
                }
                documents.append(doc)
            
            logger.info(f"Retrieved {len(documents)} similar documents")
            return documents
            
        except Exception as e:
            logger.error(f"Failed to perform similarity search: {str(e)}")
            raise
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the collection.
        
        Returns:
            Dictionary with collection statistics
        """
        try:
            count = self.collection.count()
            return {
                "total_documents": count,
                "collection_name": self.config["collection_name"],
                "distance_function": self.config["distance_function"]
            }
        except Exception as e:
            logger.error(f"Failed to get collection stats: {str(e)}")
            return {"error": str(e)}
    
    def delete_collection(self):
        """Delete the entire collection."""
        try:
            self.client.delete_collection(self.config["collection_name"])
            logger.info(f"Deleted collection: {self.config['collection_name']}")
        except Exception as e:
            logger.error(f"Failed to delete collection: {str(e)}")
            raise
    
    def reset_collection(self):
        """Reset the collection by deleting and recreating it."""
        try:
            self.delete_collection()
            self._initialize_client()
            logger.info("Reset collection successfully")
        except Exception as e:
            logger.error(f"Failed to reset collection: {str(e)}")
            raise
    
    def get_documents_by_metadata(self, metadata_filter: Dict[str, Any], limit: int = 100) -> List[Dict[str, Any]]:
        """
        Retrieve documents by metadata filter.
        
        Args:
            metadata_filter: Metadata filter criteria
            limit: Maximum number of documents to return
            
        Returns:
            List of matching documents
        """
        try:
            results = self.collection.get(
                where=metadata_filter,
                limit=limit
            )
            
            documents = []
            for i in range(len(results["ids"])):
                doc = {
                    "id": results["ids"][i],
                    "text": results["documents"][i] if results["documents"] else None,
                    "metadata": results["metadatas"][i] if results["metadatas"] else None
                }
                documents.append(doc)
            
            return documents
            
        except Exception as e:
            logger.error(f"Failed to get documents by metadata: {str(e)}")
            raise
    
    def update_document_metadata(self, doc_id: str, new_metadata: Dict[str, Any]):
        """
        Update metadata for a specific document.
        
        Args:
            doc_id: Document ID
            new_metadata: New metadata dictionary
        """
        try:
            self.collection.update(
                ids=[doc_id],
                metadatas=[new_metadata]
            )
            logger.info(f"Updated metadata for document {doc_id}")
        except Exception as e:
            logger.error(f"Failed to update document metadata: {str(e)}")
            raise
    
    def semantic_search_with_threshold(
        self,
        query_embedding: List[float],
        threshold: float = 0.7,
        max_results: int = 20
    ) -> List[Dict[str, Any]]:
        """
        Perform semantic search with a similarity threshold.
        
        Args:
            query_embedding: Query vector
            threshold: Minimum similarity threshold (1 - distance)
            max_results: Maximum number of results
            
        Returns:
            List of documents above the threshold
        """
        results = self.similarity_search(query_embedding, k=max_results)
        
        # Filter by threshold (ChromaDB returns distances, so similarity = 1 - distance)
        filtered_results = []
        for doc in results:
            if doc["distance"] is not None:
                similarity = 1 - doc["distance"]
                if similarity >= threshold:
                    doc["similarity"] = similarity
                    filtered_results.append(doc)
        
        return filtered_results
