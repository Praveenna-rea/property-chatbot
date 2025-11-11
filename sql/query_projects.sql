SELECT DISTINCT
    metadata->>'name' as project_name,
    metadata->>'type' as property_type,
    CASE 
        WHEN metadata->>'name' ILIKE 'the %' THEN 'THE_PREFIX'
        WHEN metadata->>'name' ILIKE 'one %' THEN 'ONE_PREFIX'
        WHEN metadata->>'name' LIKE '%@%' THEN 'AT_SYMBOL'
        WHEN metadata->>'name' ILIKE '%residences%' THEN 'RESIDENCES'
        WHEN metadata->>'name' ILIKE '%peak%' THEN 'PEAK'
        WHEN metadata->>'name' ILIKE '%bay%' THEN 'BAY'
        WHEN metadata->>'name' ILIKE '%towers%' OR metadata->>'name' ILIKE '%tower%' THEN 'TOWERS'
        WHEN metadata->>'name' ILIKE '%court%' THEN 'COURT'
        WHEN metadata->>'name' ILIKE '%gardens%' OR metadata->>'name' ILIKE '%garden%' THEN 'GARDENS'
        WHEN metadata->>'name' ILIKE '%heights%' OR metadata->>'name' ILIKE '%height%' THEN 'HEIGHTS'
        WHEN metadata->>'name' ILIKE '%ville%' THEN 'VILLE'
        WHEN metadata->>'name' ILIKE '%park%' THEN 'PARK'
        WHEN metadata->>'name' ILIKE 'blk %' OR metadata->>'name' ILIKE 'block %' THEN 'BLOCK'
        WHEN LENGTH(metadata->>'name') - LENGTH(REPLACE(metadata->>'name', ' ', '')) = 0 THEN 'SINGLE_WORD'
        ELSE 'OTHER'
    END as pattern_type
FROM project_embeddings
WHERE metadata->>'name' IS NOT NULL
    AND metadata->>'name' != ''
ORDER BY RANDOM()
LIMIT 100;

SELECT 
    CASE 
        WHEN metadata->>'name' ILIKE 'the %' THEN 'THE_PREFIX'
        WHEN metadata->>'name' ILIKE 'one %' THEN 'ONE_PREFIX'
        WHEN metadata->>'name' LIKE '%@%' THEN 'AT_SYMBOL'
        WHEN metadata->>'name' ILIKE '%residences%' THEN 'RESIDENCES'
        WHEN metadata->>'name' ILIKE '%peak%' THEN 'PEAK'
        WHEN metadata->>'name' ILIKE '%bay%' THEN 'BAY'
        WHEN metadata->>'name' ILIKE '%towers%' OR metadata->>'name' ILIKE '%tower%' THEN 'TOWERS'
        WHEN metadata->>'name' ILIKE '%court%' THEN 'COURT'
        WHEN metadata->>'name' ILIKE '%gardens%' OR metadata->>'name' ILIKE '%garden%' THEN 'GARDENS'
        WHEN metadata->>'name' ILIKE '%heights%' OR metadata->>'name' ILIKE '%height%' THEN 'HEIGHTS'
        WHEN metadata->>'name' ILIKE '%ville%' THEN 'VILLE'
        WHEN metadata->>'name' ILIKE '%park%' THEN 'PARK'
        WHEN metadata->>'name' ILIKE 'blk %' OR metadata->>'name' ILIKE 'block %' THEN 'BLOCK'
        WHEN LENGTH(metadata->>'name') - LENGTH(REPLACE(metadata->>'name', ' ', '')) = 0 THEN 'SINGLE_WORD'
        ELSE 'OTHER'
    END as pattern_type,
    COUNT(DISTINCT metadata->>'name') as unique_projects,
    COUNT(*) as total_records
FROM project_embeddings
WHERE metadata->>'name' IS NOT NULL
    AND metadata->>'name' != ''
GROUP BY pattern_type
ORDER BY unique_projects DESC;

SELECT 
    ROW_NUMBER() OVER (ORDER BY COUNT(*) DESC) as rank,
    metadata->>'name' as project_name,
    metadata->>'type' as property_type,
    COUNT(*) as search_frequency,
    CASE 
        WHEN metadata->>'name' ILIKE 'the %' THEN 'THE_PREFIX'
        WHEN metadata->>'name' ILIKE 'one %' THEN 'ONE_PREFIX'
        WHEN metadata->>'name' LIKE '%@%' THEN 'AT_SYMBOL'
        WHEN metadata->>'name' ILIKE '%residences%' THEN 'RESIDENCES'
        WHEN metadata->>'name' ILIKE '%peak%' THEN 'PEAK'
        WHEN metadata->>'name' ILIKE '%bay%' THEN 'BAY'
        ELSE 'OTHER'
    END as pattern
FROM project_embeddings
WHERE metadata->>'name' IS NOT NULL
    AND metadata->>'name' != ''
GROUP BY metadata->>'name', metadata->>'type'
ORDER BY COUNT(*) DESC
LIMIT 50;

SELECT DISTINCT metadata->>'name' as project_name
FROM project_embeddings
WHERE metadata->>'name' ILIKE 'the %'
ORDER BY metadata->>'name'
LIMIT 20;

SELECT DISTINCT metadata->>'name' as project_name
FROM project_embeddings
WHERE metadata->>'name' ILIKE 'one %'
ORDER BY metadata->>'name'
LIMIT 20;

SELECT DISTINCT metadata->>'name' as project_name
FROM project_embeddings
WHERE metadata->>'name' LIKE '%@%'
ORDER BY metadata->>'name'
LIMIT 20;

SELECT DISTINCT metadata->>'name' as project_name
FROM project_embeddings
WHERE metadata->>'name' ILIKE '%peak%'
ORDER BY metadata->>'name'
LIMIT 20;

SELECT DISTINCT metadata->>'name' as project_name
FROM project_embeddings
WHERE metadata->>'name' ILIKE '%bay%'
ORDER BY metadata->>'name'
LIMIT 20;

SELECT DISTINCT metadata->>'name' as project_name
FROM project_embeddings
WHERE metadata->>'name' ILIKE '%residences%'
ORDER BY metadata->>'name'
LIMIT 20;

SELECT DISTINCT metadata->>'name' as project_name
FROM project_embeddings
WHERE metadata->>'name' ILIKE '%tower%'
ORDER BY metadata->>'name'
LIMIT 20;

SELECT DISTINCT metadata->>'name' as project_name
FROM project_embeddings
WHERE metadata->>'name' IS NOT NULL
    AND metadata->>'name' != ''
    AND LENGTH(metadata->>'name') - LENGTH(REPLACE(metadata->>'name', ' ', '')) = 0
ORDER BY metadata->>'name'
LIMIT 20;

SELECT DISTINCT
    metadata->>'name' as project_name,
    metadata->>'type' as property_type
FROM project_embeddings
WHERE metadata->>'name' ILIKE '%queens%peak%'
   OR metadata->>'name' ILIKE '%sail%'
   OR metadata->>'name' ILIKE '%duo%'
   OR metadata->>'name' ILIKE '%anchorage%'
   OR metadata->>'name' ILIKE '%shenton%'
ORDER BY metadata->>'name';

SELECT 
    LENGTH(metadata->>'name') - LENGTH(REPLACE(metadata->>'name', ' ', '')) + 1 as word_count,
    COUNT(DISTINCT metadata->>'name') as unique_projects,
    ROUND(COUNT(DISTINCT metadata->>'name') * 100.0 / SUM(COUNT(DISTINCT metadata->>'name')) OVER (), 2) as percentage
FROM project_embeddings
WHERE metadata->>'name' IS NOT NULL
    AND metadata->>'name' != ''
GROUP BY word_count
ORDER BY word_count;
