SELECT DISTINCT
    metadata->>'name' as project_name,
    metadata->>'type' as property_type,
    CASE 
        WHEN metadata->>'project_name' ILIKE 'the %' THEN 'THE_PREFIX'
        WHEN metadata->>'project_name' ILIKE 'one %' THEN 'ONE_PREFIX'
        WHEN metadata->>'project_name' LIKE '%@%' THEN 'AT_SYMBOL'
        WHEN metadata->>'project_name' ILIKE '%residences%' THEN 'RESIDENCES'
        WHEN metadata->>'project_name' ILIKE '%peak%' THEN 'PEAK'
        WHEN metadata->>'project_name' ILIKE '%bay%' THEN 'BAY'
        WHEN metadata->>'project_name' ILIKE '%towers%' OR metadata->>'project_name' ILIKE '%tower%' THEN 'TOWERS'
        WHEN metadata->>'project_name' ILIKE '%court%' THEN 'COURT'
        WHEN metadata->>'project_name' ILIKE '%gardens%' OR metadata->>'project_name' ILIKE '%garden%' THEN 'GARDENS'
        WHEN metadata->>'project_name' ILIKE '%heights%' OR metadata->>'project_name' ILIKE '%height%' THEN 'HEIGHTS'
        WHEN metadata->>'project_name' ILIKE '%ville%' THEN 'VILLE'
        WHEN metadata->>'project_name' ILIKE '%park%' THEN 'PARK'
        WHEN metadata->>'project_name' ILIKE 'blk %' OR metadata->>'project_name' ILIKE 'block %' THEN 'BLOCK'
        WHEN LENGTH(metadata->>'project_name') - LENGTH(REPLACE(metadata->>'project_name', ' ', '')) = 0 THEN 'SINGLE_WORD'
        ELSE 'OTHER'
    END as pattern_type
FROM project_embeddings
WHERE metadata->>'project_name' IS NOT NULL
    AND metadata->>'project_name' != ''
ORDER BY RANDOM()
LIMIT 100;

SELECT 
    CASE 
        WHEN metadata->>'project_name' ILIKE 'the %' THEN 'THE_PREFIX'
        WHEN metadata->>'project_name' ILIKE 'one %' THEN 'ONE_PREFIX'
        WHEN metadata->>'project_name' LIKE '%@%' THEN 'AT_SYMBOL'
        WHEN metadata->>'project_name' ILIKE '%residences%' THEN 'RESIDENCES'
        WHEN metadata->>'project_name' ILIKE '%peak%' THEN 'PEAK'
        WHEN metadata->>'project_name' ILIKE '%bay%' THEN 'BAY'
        WHEN metadata->>'project_name' ILIKE '%towers%' OR metadata->>'project_name' ILIKE '%tower%' THEN 'TOWERS'
        WHEN metadata->>'project_name' ILIKE '%court%' THEN 'COURT'
        WHEN metadata->>'project_name' ILIKE '%gardens%' OR metadata->>'project_name' ILIKE '%garden%' THEN 'GARDENS'
        WHEN metadata->>'project_name' ILIKE '%heights%' OR metadata->>'project_name' ILIKE '%height%' THEN 'HEIGHTS'
        WHEN metadata->>'project_name' ILIKE '%ville%' THEN 'VILLE'
        WHEN metadata->>'project_name' ILIKE '%park%' THEN 'PARK'
        WHEN metadata->>'project_name' ILIKE 'blk %' OR metadata->>'project_name' ILIKE 'block %' THEN 'BLOCK'
        WHEN LENGTH(metadata->>'project_name') - LENGTH(REPLACE(metadata->>'project_name', ' ', '')) = 0 THEN 'SINGLE_WORD'
        ELSE 'OTHER'
    END as pattern_type,
    COUNT(DISTINCT metadata->>'project_name') as unique_projects,
    COUNT(*) as total_records
FROM project_embeddings
WHERE metadata->>'project_name' IS NOT NULL
    AND metadata->>'project_name' != ''
GROUP BY pattern_type
ORDER BY unique_projects DESC;

SELECT 
    ROW_NUMBER() OVER (ORDER BY COUNT(*) DESC) as rank,
    metadata->>'project_name' as project_name,
    metadata->>'property_type' as property_type,
    COUNT(*) as search_frequency,
    CASE 
        WHEN metadata->>'project_name' ILIKE 'the %' THEN 'THE_PREFIX'
        WHEN metadata->>'project_name' ILIKE 'one %' THEN 'ONE_PREFIX'
        WHEN metadata->>'project_name' LIKE '%@%' THEN 'AT_SYMBOL'
        WHEN metadata->>'project_name' ILIKE '%residences%' THEN 'RESIDENCES'
        WHEN metadata->>'project_name' ILIKE '%peak%' THEN 'PEAK'
        WHEN metadata->>'project_name' ILIKE '%bay%' THEN 'BAY'
        ELSE 'OTHER'
    END as pattern
FROM project_embeddings
WHERE metadata->>'project_name' IS NOT NULL
    AND metadata->>'project_name' != ''
GROUP BY metadata->>'name', metadata->>'type'
ORDER BY COUNT(*) DESC
LIMIT 50;

SELECT DISTINCT metadata->>'project_name' as project_name
FROM project_embeddings
WHERE metadata->>'project_name' ILIKE 'the %'
ORDER BY metadata->>'project_name'
LIMIT 20;

SELECT DISTINCT metadata->>'project_name' as project_name
FROM project_embeddings
WHERE metadata->>'project_name' ILIKE 'one %'
ORDER BY metadata->>'project_name'
LIMIT 20;

SELECT DISTINCT metadata->>'project_name' as project_name
FROM project_embeddings
WHERE metadata->>'project_name' LIKE '%@%'
ORDER BY metadata->>'project_name'
LIMIT 20;

SELECT DISTINCT metadata->>'project_name' as project_name
FROM project_embeddings
WHERE metadata->>'project_name' ILIKE '%peak%'
ORDER BY metadata->>'project_name'
LIMIT 20;

SELECT DISTINCT metadata->>'project_name' as project_name
FROM project_embeddings
WHERE metadata->>'project_name' ILIKE '%bay%'
ORDER BY metadata->>'project_name'
LIMIT 20;

SELECT DISTINCT metadata->>'project_name' as project_name
FROM project_embeddings
WHERE metadata->>'project_name' ILIKE '%residences%'
ORDER BY metadata->>'project_name'
LIMIT 20;

SELECT DISTINCT metadata->>'project_name' as project_name
FROM project_embeddings
WHERE metadata->>'project_name' ILIKE '%tower%'
ORDER BY metadata->>'project_name'
LIMIT 20;

SELECT DISTINCT metadata->>'project_name' as project_name
FROM project_embeddings
WHERE metadata->>'project_name' IS NOT NULL
    AND metadata->>'project_name' != ''
    AND LENGTH(metadata->>'project_name') - LENGTH(REPLACE(metadata->>'project_name', ' ', '')) = 0
ORDER BY metadata->>'project_name'
LIMIT 20;

SELECT DISTINCT
    metadata->>'project_name' as project_name,
    metadata->>'property_type' as property_type
FROM project_embeddings
WHERE metadata->>'project_name' ILIKE '%queens%peak%'
   OR metadata->>'project_name' ILIKE '%sail%'
   OR metadata->>'project_name' ILIKE '%duo%'
   OR metadata->>'project_name' ILIKE '%anchorage%'
   OR metadata->>'project_name' ILIKE '%shenton%'
ORDER BY metadata->>'project_name';

SELECT 
    LENGTH(metadata->>'name') - LENGTH(REPLACE(metadata->>'name', ' ', '')) + 1 as word_count,
    COUNT(DISTINCT metadata->>'name') as unique_projects,
    ROUND(COUNT(DISTINCT metadata->>'name') * 100.0 / SUM(COUNT(DISTINCT metadata->>'name')) OVER (), 2) as percentage
FROM project_embeddings
WHERE metadata->>'project_name' IS NOT NULL
    AND metadata->>'project_name' != ''
GROUP BY word_count
ORDER BY word_count;
