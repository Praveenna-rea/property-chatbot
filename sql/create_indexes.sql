-- Performance Optimization: Create indexes for fast region/district lookup
-- These indexes will dramatically speed up queries filtering by region, district, and date

-- Index for region-based searches (CCR, RCR, OCR)
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_transacted_region_activity_date 
ON ai_app.transacted_summary_formatted_prod_sg(region_admin_subdistrict_code, activity_type, activity_date DESC);

-- Index for district-based searches (D01-D28)
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_transacted_district_activity_date 
ON ai_app.transacted_summary_formatted_prod_sg(city_district, activity_type, activity_date DESC);

-- Composite index for common query patterns
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_transacted_project_activity 
ON ai_app.transacted_summary_formatted_prod_sg(project_dwid, activity_date DESC) 
WHERE activity_price_int > 0 AND country_code = 'SG';

-- Index for POI proximity searches
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_poi_embeddings_distance 
ON ai_app.poi_embeddings(project_dwid, (metadata->>'distance_to_poi_km')::float);

-- Index for listing queries
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_listed_project_activity 
ON ai_app.listed_summary_prod_sg(project_dwid, activity_date DESC) 
WHERE is_published = true AND activity_price > 0;

-- Statistics update for query planner
ANALYZE ai_app.transacted_summary_formatted_prod_sg;
ANALYZE ai_app.transacted_commercial_summary_formatted_prod_sg;
ANALYZE ai_app.listed_summary_prod_sg;
ANALYZE ai_app.poi_embeddings;

-- Expected improvement:
-- Region/District searches: 40s → <1s (40x faster)
-- Transaction queries: 3s → <0.5s (6x faster)
-- Overall query time: 48s → <3s (16x faster)
