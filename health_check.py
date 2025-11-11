"""
Health check endpoint for monitoring system status.
Can be run as a standalone script or imported for monitoring.
"""
import sys
import json
from datetime import datetime
from utils.database import DBConnectionPool
from utils.embeddings import EmbeddingService
from utils.logger import get_logger

logger = get_logger()


def check_database() -> dict:
    """Check database connectivity and basic query."""
    try:
        db = DBConnectionPool()
        result = db.execute_query("SELECT 1 as health_check")
        if result and result[0].get('health_check') == 1:
            return {"status": "healthy", "message": "Database connection OK"}
        return {"status": "unhealthy", "message": "Database query failed"}
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return {"status": "unhealthy", "message": str(e)}


def check_embeddings() -> dict:
    """Check embeddings service availability."""
    try:
        embedder = EmbeddingService()
        # Test embedding generation
        test_text = "health check test"
        embedding = embedder.get_embedding(test_text)
        if embedding and len(embedding) > 0:
            return {"status": "healthy", "message": f"Embeddings OK (dim={len(embedding)})"}
        return {"status": "unhealthy", "message": "Embedding generation failed"}
    except Exception as e:
        logger.error(f"Embeddings health check failed: {e}")
        return {"status": "unhealthy", "message": str(e)}


def check_vector_search() -> dict:
    """Check vector search functionality."""
    try:
        from utils.search import VectorSearch
        searcher = VectorSearch()
        # Test basic search
        results = searcher.search("test property", limit=1)
        if results is not None:
            return {"status": "healthy", "message": f"Vector search OK"}
        return {"status": "unhealthy", "message": "Vector search returned None"}
    except Exception as e:
        logger.error(f"Vector search health check failed: {e}")
        return {"status": "unhealthy", "message": str(e)}


def run_health_checks() -> dict:
    """Run all health checks and return status."""
    checks = {
        "timestamp": datetime.now().isoformat(),
        "checks": {
            "database": check_database(),
            "embeddings": check_embeddings(),
            "vector_search": check_vector_search()
        }
    }
    
    # Overall status
    all_healthy = all(
        check["status"] == "healthy" 
        for check in checks["checks"].values()
    )
    checks["overall_status"] = "healthy" if all_healthy else "unhealthy"
    
    return checks


if __name__ == "__main__":
    """Run health checks and print results."""
    print("Running health checks...")
    results = run_health_checks()
    
    print(json.dumps(results, indent=2))
    
    # Exit with error code if unhealthy
    if results["overall_status"] != "healthy":
        sys.exit(1)
    
    sys.exit(0)
