SELECT 
    ROW_NUMBER() OVER (ORDER BY COUNT(*) DESC) as rank,
    metadata->>'name' as project_name,
    metadata->>'type' as property_type,
    COUNT(*) as frequency
FROM project_embeddings
WHERE metadata->>'name' IS NOT NULL
    AND metadata->>'name' != ''
GROUP BY metadata->>'name', metadata->>'type'
ORDER BY COUNT(*) DESC
LIMIT 100;

SELECT DISTINCT metadata->>'name' as project_name
FROM project_embeddings
WHERE metadata->>'name' ILIKE 'the %'
ORDER BY metadata->>'name'
LIMIT 30;

SELECT DISTINCT metadata->>'name' as project_name
FROM project_embeddings
WHERE metadata->>'name' ILIKE '%peak%'
ORDER BY metadata->>'name'
LIMIT 30;

SELECT DISTINCT metadata->>'name' as project_name
FROM project_embeddings
WHERE metadata->>'name' ILIKE '%bay%'
ORDER BY metadata->>'name'
LIMIT 30;

SELECT DISTINCT metadata->>'name' as project_name
FROM project_embeddings
WHERE metadata->>'name' ILIKE '%residences%'
   OR metadata->>'name' ILIKE '%residence%'
ORDER BY metadata->>'name'
LIMIT 30;

SELECT DISTINCT metadata->>'name' as project_name
FROM project_embeddings
WHERE metadata->>'name' ILIKE 'one %'
ORDER BY metadata->>'name'
LIMIT 30;

SELECT DISTINCT metadata->>'name' as project_name
FROM project_embeddings
WHERE metadata->>'name' ILIKE '%queens%'
   OR metadata->>'name' ILIKE '%shenton%'
   OR metadata->>'name' ILIKE '%sail%'
   OR metadata->>'name' ILIKE '%duo%'
   OR metadata->>'name' ILIKE '%anchorage%'
ORDER BY metadata->>'name'
LIMIT 50;
