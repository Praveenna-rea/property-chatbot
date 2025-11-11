"""
Local embedding generation using sentence-transformers.
Free, fast, and works offline!
"""
from typing import List, Dict
from sentence_transformers import SentenceTransformer
from .logger import get_logger

logger = get_logger()


class EmbeddingService:
    """Generate text embeddings using local sentence transformers."""
    
    def __init__(self, model_name='all-MiniLM-L6-v2'):
        """Initialize with local model (384 dimensions, fast, free)."""
        self.model_name = model_name
        self.dimensions = 384
        
        logger.info(f"Loading embedding model: {model_name}...")
        self.model = SentenceTransformer(model_name)
        logger.info(f"Model loaded ({self.dimensions} dimensions)")
    
    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for single text."""
        try:
            embedding = self.model.encode(text, convert_to_numpy=True)
            return embedding.tolist()
        except Exception as e:
            logger.error(f"Embedding error: {e}")
            raise
    
    def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts (faster)."""
        try:
            logger.info(f"Generating {len(texts)} embeddings...")
            embeddings = self.model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
            return [emb.tolist() for emb in embeddings]
        except Exception as e:
            logger.error(f"Batch embedding error: {e}")
            # Fallback to individual
            return [self.generate_embedding(text) for text in texts]
    
    def get_model_info(self) -> Dict:
        """Get model information."""
        return {
            "model_name": self.model_name,
            "dimensions": self.dimensions,
            "type": "local (sentence-transformers)"
        }
