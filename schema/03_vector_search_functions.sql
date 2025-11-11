-- Helper functions for vector similarity search

SET search_path TO ai_app;

-- Function to search for similar projects using cosine similarity
CREATE OR REPLACE FUNCTION search_similar_projects(
    query_embedding vector(384),
    match_threshold float DEFAULT 0.7,
    match_count int DEFAULT 10
)
RETURNS TABLE (
    project_id VARCHAR,
    text_content TEXT,
    similarity float,
    metadata JSONB
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        pe.project_id,
        pe.text_content,
        1 - (pe.embedding <=> query_embedding) AS similarity,
        pe.metadata
    FROM project_embeddings pe
    WHERE 1 - (pe.embedding <=> query_embedding) > match_threshold
    ORDER BY pe.embedding <=> query_embedding
    LIMIT match_count;
END;
$$ LANGUAGE plpgsql;

-- Function to get embedding stats
CREATE OR REPLACE FUNCTION get_embedding_stats()
RETURNS TABLE (
    total_embeddings bigint,
    unique_projects bigint,
    oldest_embedding timestamp,
    newest_embedding timestamp,
    avg_text_length float
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        COUNT(*)::bigint,
        COUNT(DISTINCT project_id)::bigint,
        MIN(created_at),
        MAX(created_at),
        AVG(LENGTH(text_content))::float
    FROM project_embeddings;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION search_similar_projects IS 'Search for similar projects using vector cosine similarity';
COMMENT ON FUNCTION get_embedding_stats IS 'Get statistics about stored embeddings';
