"""Embedding model utilities for generating text embeddings."""

import logging
from typing import List, Optional, Dict, Any
import numpy as np
from sentence_transformers import SentenceTransformer
import torch

from ..utils.config import MODEL_CONFIG

logger = logging.getLogger(__name__)

class EmbeddingModel:
    """Handles text embedding generation using SentenceTransformers."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the embedding model.
        
        Args:
            config: Configuration dictionary for the embedding model
        """
        self.config = config or MODEL_CONFIG["embeddings"]
        self.model = None
        self.model_name = self.config["model_name"]
        self.dimension = self.config["dimension"]
        self._load_model()
    
    def _load_model(self):
        """Load the sentence transformer model."""
        try:
            device = "cuda" if torch.cuda.is_available() else "cpu"
            self.model = SentenceTransformer(self.model_name, device=device)
            
            # Verify embedding dimension
            test_embedding = self.model.encode(["test"])
            actual_dim = len(test_embedding[0])
            
            if actual_dim != self.dimension:
                logger.warning(f"Expected dimension {self.dimension}, got {actual_dim}")
                self.dimension = actual_dim
            
            logger.info(f"Loaded embedding model {self.model_name} on {device}")
            logger.info(f"Embedding dimension: {self.dimension}")
            
        except Exception as e:
            logger.error(f"Failed to load embedding model: {str(e)}")
            raise
    
    def encode_texts(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        """
        Generate embeddings for a list of texts.
        
        Args:
            texts: List of text strings to encode
            batch_size: Batch size for processing
            
        Returns:
            List of embedding vectors
        """
        if not texts:
            return []
        
        try:
            # Generate embeddings
            embeddings = self.model.encode(
                texts,
                batch_size=batch_size,
                show_progress_bar=len(texts) > 50,
                convert_to_numpy=True
            )
            
            # Convert to list of lists
            embeddings_list = [embedding.tolist() for embedding in embeddings]
            
            logger.info(f"Generated embeddings for {len(texts)} texts")
            return embeddings_list
            
        except Exception as e:
            logger.error(f"Failed to generate embeddings: {str(e)}")
            raise
    
    def encode_single_text(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text string to encode
            
        Returns:
            Embedding vector
        """
        try:
            embedding = self.model.encode([text], convert_to_numpy=True)[0]
            return embedding.tolist()
        except Exception as e:
            logger.error(f"Failed to generate embedding for single text: {str(e)}")
            raise
    
    def encode_query(self, query: str) -> List[float]:
        """
        Generate embedding for a query (same as single text for this model).
        
        Args:
            query: Query string to encode
            
        Returns:
            Query embedding vector
        """
        return self.encode_single_text(query)
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the loaded model.
        
        Returns:
            Dictionary with model information
        """
        return {
            "model_name": self.model_name,
            "dimension": self.dimension,
            "max_seq_length": getattr(self.model, "max_seq_length", "Unknown"),
            "device": str(self.model.device) if self.model else "Not loaded"
        }
    
    def compute_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """
        Compute cosine similarity between two embeddings.
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            
        Returns:
            Cosine similarity score (0-1)
        """
        try:
            # Convert to numpy arrays
            emb1 = np.array(embedding1)
            emb2 = np.array(embedding2)
            
            # Compute cosine similarity
            dot_product = np.dot(emb1, emb2)
            norm1 = np.linalg.norm(emb1)
            norm2 = np.linalg.norm(emb2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            similarity = dot_product / (norm1 * norm2)
            return float(similarity)
            
        except Exception as e:
            logger.error(f"Failed to compute similarity: {str(e)}")
            return 0.0
    
    def encode_batch_with_metadata(
        self, 
        documents: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Encode a batch of documents and return them with embeddings.
        
        Args:
            documents: List of document dictionaries with 'text' and 'metadata'
            
        Returns:
            List of documents with added 'embedding' field
        """
        if not documents:
            return []
        
        # Extract texts
        texts = [doc["text"] for doc in documents]
        
        # Generate embeddings
        embeddings = self.encode_texts(texts)
        
        # Add embeddings to documents
        results = []
        for doc, embedding in zip(documents, embeddings):
            doc_with_embedding = doc.copy()
            doc_with_embedding["embedding"] = embedding
            results.append(doc_with_embedding)
        
        return results
    
    def expand_query_with_synonyms(self, query: str, theme_keywords: Dict[str, List[str]]) -> List[str]:
        """
        Expand a query with related keywords from theme dictionary.
        
        Args:
            query: Original query
            theme_keywords: Dictionary mapping themes to related keywords
            
        Returns:
            List of expanded queries
        """
        query_lower = query.lower()
        expanded_queries = [query]
        
        # Find matching themes and add related keywords
        for theme, keywords in theme_keywords.items():
            if any(keyword in query_lower for keyword in keywords):
                # Add variations with different keywords from the same theme
                for keyword in keywords[:3]:  # Limit to top 3 to avoid too many variations
                    if keyword not in query_lower:
                        expanded_query = f"{query} {keyword}"
                        expanded_queries.append(expanded_query)
        
        return expanded_queries[:5]  # Limit total queries
