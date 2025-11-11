-- =========================================================
-- VECTOR SEARCH PERFORMANCE OPTIMIZATION
-- =========================================================
-- This script optimizes the HNSW index for faster vector similarity search
-- Run this if vector search is taking >2 seconds

-- =========================================================
-- STEP 1: Check current index status
-- =========================================================
SELECT 
    schemaname,
    tablename,
    indexname,
    indexdef
FROM pg_indexes 
WHERE tablename = 'project_embeddings' 
  AND indexname LIKE '%embedding%';

-- =========================================================
-- STEP 2: Drop and recreate HNSW index with optimized parameters
-- =========================================================
-- WARNING: This will temporarily make vector search slower during rebuild
-- Run during off-peak hours if possible

DROP INDEX IF EXISTS ai_app.project_embeddings_embedding_idx;

-- Recreate with better parameters:
-- m = 32 (more connections = better recall, slightly slower build)
-- ef_construction = 128 (higher quality index, slower build but faster search)
CREATE INDEX project_embeddings_embedding_idx 
ON ai_app.project_embeddings 
USING hnsw (embedding vector_cosine_ops)
WITH (m = 32, ef_construction = 128);

-- =========================================================
-- STEP 3: Set runtime search parameter (affects query speed)
-- =========================================================
-- This controls search quality vs speed tradeoff at query time
-- Higher ef_search = better accuracy, slower queries
-- Lower ef_search = faster queries, slightly lower accuracy

-- Option A: Fast search (good for production)
-- SET hnsw.ef_search = 40;

-- Option B: Balanced (recommended)
SET hnsw.ef_search = 100;

-- Option C: High accuracy (for critical queries)
-- SET hnsw.ef_search = 200;

-- To make this permanent for all connections:
ALTER DATABASE postgres SET hnsw.ef_search = 100;

-- =========================================================
-- STEP 4: Analyze table for query planner
-- =========================================================
ANALYZE ai_app.project_embeddings;

-- =========================================================
-- STEP 5: Vacuum table to reclaim space and update statistics
-- =========================================================
VACUUM ANALYZE ai_app.project_embeddings;

-- =========================================================
-- STEP 6: Test query performance
-- =========================================================
-- Generate a sample embedding (replace with actual values)
EXPLAIN ANALYZE
SELECT 
    project_id,
    text_content,
    1 - (embedding <=> '[0.1,0.2,...]'::vector(384)) AS similarity,
    metadata
FROM ai_app.project_embeddings
ORDER BY embedding <=> '[0.1,0.2,...]'::vector(384)
LIMIT 10;

-- Expected results:
-- - "Index Scan using project_embeddings_embedding_idx" (good - using HNSW)
-- - Execution time: <100ms for top-10 search (good)
-- - If seeing "Seq Scan" → index not being used (bad)

-- =========================================================
-- TROUBLESHOOTING
-- =========================================================
-- If queries are still slow:
-- 1. Check table size: SELECT COUNT(*) FROM ai_app.project_embeddings;
-- 2. Check index size: SELECT pg_size_pretty(pg_relation_size('ai_app.project_embeddings_embedding_idx'));
-- 3. Verify index usage: EXPLAIN (ANALYZE, BUFFERS) <your_query>;
-- 4. Consider partitioning if >1M rows
-- 5. Increase shared_buffers in PostgreSQL config if index doesn't fit in memory

-- =========================================================
-- MONITORING QUERIES
-- =========================================================
-- Check index bloat
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS total_size
FROM pg_tables 
WHERE tablename = 'project_embeddings';

-- Check if index is being used
SELECT 
    schemaname,
    tablename,
    indexname,
    idx_scan,
    idx_tup_read,
    idx_tup_fetch
FROM pg_stat_user_indexes 
WHERE indexname = 'project_embeddings_embedding_idx';
