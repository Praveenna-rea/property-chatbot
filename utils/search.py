"""
Semantic vector search over project embeddings.
"""
from typing import List, Dict
import json
from .database import DBConnectionPool
from .embeddings import EmbeddingService
from .logger import get_logger

logger = get_logger()


class VectorSearch:
    """Semantic search over project embeddings."""
    
    def __init__(self):
        self.db = DBConnectionPool()
        self.embedding_service = EmbeddingService()
        logger.info("Vector search initialized")
    
    def search(self, query: str, top_k: int = 10, threshold: float = 0.3, 
               district: str = None, location: str = None, property_type: str = None,
               metadata_filters: dict = None) -> List[Dict]:
        """
        Search for similar projects with optional metadata filtering.
        
        Args:
            query: Search query
            top_k: Number of results
            threshold: Minimum similarity (0-1)
            district: Filter by district (e.g., 'd10', 'd01')
            location: Filter by location name (e.g., 'yishun', 'bukit merah')
            property_type: Filter by property type (e.g., 'hdb', 'condo')
            metadata_filters: Additional filters (e.g., {'is_commercial_explicit': True})
        
        Returns:
            List of matching projects with similarity scores
        """
        metadata_filters = metadata_filters or {}
        try:
            logger.info(f"Searching: '{query}' (top_k={top_k}, threshold={threshold})")
            if district:
                logger.info(f"  Filter: district={district}")
            if location:
                logger.info(f"  Filter: location={location}")
            if property_type:
                logger.info(f"  Filter: property_type={property_type}")
            
            # Generate query embedding
            query_embedding = self.embedding_service.generate_embedding(query)
            embedding_str = '[' + ','.join(map(str, query_embedding)) + ']'
            
            # Build WHERE clause for metadata filtering
            where_clauses = []
            params = [embedding_str]
            param_idx = 2
            
            # Log search parameters
            logger.info(f"🔍 Vector Search Parameters:")
            logger.info(f"   Query: '{query}'")
            logger.info(f"   Top K: {top_k}, Threshold: {threshold}")
            
            if district:
                # District is stored in the 'location' field as "D07 • Area • Subarea"
                # Extract district code (e.g., "d10" -> "D10")
                district_upper = district.upper()
                where_clauses.append(f"metadata->>'location' LIKE ${param_idx}")
                params.append(f"{district_upper} •%")  # Match "D10 • ..." pattern
                logger.info(f"   ✓ District Filter: metadata->>'location' LIKE '{district_upper} •%'")
                param_idx += 1
            
            if location:
                where_clauses.append(f"LOWER(metadata->>'location') LIKE ${param_idx}")
                params.append(f"%{location.lower()}%")
                logger.info(f"   ✓ Location Filter: LOWER(metadata->>'location') LIKE '%{location.lower()}%'")
                param_idx += 1
            
            if property_type:
                # Map common property types to metadata values
                # HDB/Condo might be stored as specific types or under 'residential'
                prop_lower = property_type.lower()
                
                # For HDB, check both 'hdb' and look in project_property_types
                # EXCLUDE commercial/industrial HDB unless explicitly mentioned
                # For Condo, check 'condo', 'condominium', or 'residential'
                if prop_lower == 'hdb':
                    # Check if commercial/industrial is explicitly mentioned in the query
                    is_commercial_explicit = metadata_filters.get('is_commercial_explicit', False)
                    
                    if is_commercial_explicit:
                        # User explicitly asked for commercial/industrial - include them
                        where_clauses.append(
                            f"(LOWER(metadata->>'type') = ${param_idx} OR "
                            f"LOWER(metadata->>'property_group') LIKE ${param_idx + 1} OR "
                            f"LOWER(metadata->>'project_property_types') LIKE ${param_idx + 2})"
                        )
                        params.append('hdb')
                        params.append('%hdb%')
                        params.append('%hdb%')
                        logger.info(f"   ✓ Property Type Filter: HDB (including commercial/industrial as explicitly requested)")
                        param_idx += 3
                    else:
                        # Default: exclude commercial/industrial (assume residential)
                        where_clauses.append(
                            f"(LOWER(metadata->>'type') = ${param_idx} OR "
                            f"LOWER(metadata->>'property_group') LIKE ${param_idx + 1} OR "
                            f"LOWER(metadata->>'project_property_types') LIKE ${param_idx + 2}) AND "
                            f"LOWER(metadata->>'type') NOT IN ('commercial', 'industrial') AND "
                            f"LOWER(metadata->>'property_group') NOT IN ('commercial', 'industrial') AND "
                            f"LOWER(metadata->>'project_property_types') NOT LIKE '%%commercial%%' AND "
                            f"LOWER(metadata->>'project_property_types') NOT LIKE '%%industrial%%'"
                        )
                        params.append('hdb')
                        params.append('%hdb%')
                        params.append('%hdb%')
                        logger.info(f"   ✓ Property Type Filter: HDB (residential only, excluding commercial/industrial)")
                        param_idx += 3
                elif prop_lower in ['condo', 'condominium']:
                    where_clauses.append(
                        f"(LOWER(metadata->>'type') IN ('condo', 'condominium', 'residential') OR "
                        f"LOWER(metadata->>'property_group') = 'residential' OR "
                        f"LOWER(metadata->>'project_property_types') LIKE ${param_idx})"
                    )
                    params.append('%condo%')
                    logger.info(f"   ✓ Property Type Filter: Condo (checks type IN ('condo','condominium','residential') OR property_group='residential')")
                    param_idx += 1
                else:
                    # Generic property type matching
                    where_clauses.append(
                        f"(LOWER(metadata->>'type') = ${param_idx} OR "
                        f"LOWER(metadata->>'property_group') = ${param_idx} OR "
                        f"LOWER(metadata->>'type_group') = ${param_idx})"
                    )
                    params.append(prop_lower)
                    logger.info(f"   ✓ Property Type Filter: {prop_lower} (checks type/property_group/type_group)")
                    param_idx += 1
            
            where_clause = " AND " + " AND ".join(where_clauses) if where_clauses else ""
            
            # Log SQL strategy
            if where_clauses:
                logger.info(f"   📊 SQL Strategy: Vector Similarity + Metadata Filtering")
                logger.info(f"   📝 WHERE Clause: {' AND '.join(where_clauses)}")
            else:
                logger.info(f"   📊 SQL Strategy: Pure Vector Similarity (no filters)")
            
            # ACCURACY PRIORITY: Fetch more results to ensure we don't miss relevant projects
            # Filter by threshold after to guarantee we get enough matches
            # NOTE: Using project_dwid (updated column name)
            # NOTE: embedding is used twice ($1 in SELECT and ORDER BY), so we add it to params twice
            search_query = f"""
                SELECT 
                    project_dwid,
                    text_content,
                    1 - (embedding <=> $1::vector(384)) AS similarity,
                    metadata,
                    created_at
                FROM ai_app.project_embeddings
                WHERE 1=1{where_clause}
                ORDER BY embedding <=> ${param_idx}::vector(384)
                LIMIT ${param_idx + 1}
            """
            
            # Fetch 3x results to ensure we have enough after threshold filtering
            fetch_limit = max(top_k * 3, 30)
            params.append(embedding_str)  # Add embedding again for ORDER BY
            params.append(fetch_limit)
            
            logger.info(f"   🎯 Fetching: {fetch_limit} candidates (will filter to top {top_k} with similarity > {threshold})")
            logger.info(f"   🐛 DEBUG - Params count: {len(params)}, param_idx: {param_idx}")
            logger.info(f"   🐛 DEBUG - Params: {[type(p).__name__ if isinstance(p, str) and len(p) > 50 else p for p in params]}")
            
            results = self.db.execute_query(search_query, params)
            
            # Filter by threshold and limit to top_k
            before_filter = len(results)
            results = [r for r in results if float(r['similarity']) > threshold][:top_k]
            logger.info(f"   ✅ Results: {len(results)} matches (from {before_filter} candidates, filtered by similarity > {threshold})")
            
            # Log top results for debugging
            if results:
                logger.info(f"   🏆 Top Match: similarity={results[0]['similarity']:.3f}, project={results[0].get('text_content', '')[:50]}...")
            
            # Format results (using project_dwid)
            return [
                {
                    'project_dwid': r['project_dwid'],  # Use correct column name
                    'text_content': r['text_content'],
                    'similarity': float(r['similarity']),
                    'metadata': r.get('metadata', {}),
                    'created_at': r['created_at']
                }
                for r in results
            ]
            
        except Exception as e:
            logger.error(f"Search error: {e}")
            return []
    
    def find_similar(self, project_id: str, top_k: int = 5) -> List[Dict]:
        """Find projects similar to a given project."""
        try:
            # Get project embedding (using project_dwid)
            query = "SELECT embedding FROM ai_app.project_embeddings WHERE project_dwid = $1"
            result = self.db.execute_query_single(query, [project_id])
            
            if not result:
                logger.warning(f"Project {project_id} not found")
                return []
            
            embedding = result['embedding']
            embedding_str = embedding if isinstance(embedding, str) else '[' + ','.join(map(str, embedding)) + ']'
            
            # Find similar (using project_dwid)
            search_query = """
                SELECT 
                    project_dwid,
                    text_content,
                    1 - (embedding <=> $1::vector(384)) AS similarity,
                    metadata
                FROM ai_app.project_embeddings
                WHERE project_dwid != $2
                ORDER BY embedding <=> $1::vector(384)
                LIMIT $3
            """
            
            results = self.db.execute_query(search_query, [embedding_str, project_id, top_k])
            
            return [
                {
                    'project_id': r['project_dwid'],  # Map to project_id for backward compatibility
                    'text_content': r['text_content'],
                    'similarity': float(r['similarity']),
                    'metadata': r.get('metadata', {})
                }
                for r in results
            ]
            
        except Exception as e:
            logger.error(f"Error finding similar projects: {e}")
            return []
