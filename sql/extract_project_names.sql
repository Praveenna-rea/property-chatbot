-- Extract all unique project names and analyze patterns
-- Run this in your PostgreSQL database

\echo '================================================================================'
\echo 'EXTRACTING PROJECT NAMES FROM VECTOR DATABASE'
\echo '================================================================================'

\echo ''
\echo '1. TOP 100 MOST COMMON PROJECTS:'
\echo '--------------------------------------------------------------------------------'

SELECT 
    ROW_NUMBER() OVER (ORDER BY COUNT(*) DESC) as rank,
    metadata->>'project_name' as project_name,
    metadata->>'property_type' as property_type,
    COUNT(*) as record_count
FROM embeddings
WHERE metadata->>'project_name' IS NOT NULL
    AND metadata->>'project_name' != ''
GROUP BY metadata->>'project_name', metadata->>'property_type'
ORDER BY COUNT(*) DESC
LIMIT 100;

\echo ''
\echo '2. PROJECTS STARTING WITH "THE":'
\echo '--------------------------------------------------------------------------------'

SELECT DISTINCT
    metadata->>'project_name' as project_name,
    metadata->>'property_type' as property_type
FROM embeddings
WHERE metadata->>'project_name' ILIKE 'the %'
ORDER BY metadata->>'project_name'
LIMIT 50;

\echo ''
\echo '3. PROJECTS STARTING WITH "ONE":'
\echo '--------------------------------------------------------------------------------'

SELECT DISTINCT
    metadata->>'project_name' as project_name,
    metadata->>'property_type' as property_type
FROM embeddings
WHERE metadata->>'project_name' ILIKE 'one %'
ORDER BY metadata->>'project_name'
LIMIT 50;

\echo ''
\echo '4. PROJECTS WITH "@" SYMBOL:'
\echo '--------------------------------------------------------------------------------'

SELECT DISTINCT
    metadata->>'project_name' as project_name,
    metadata->>'property_type' as property_type
FROM embeddings
WHERE metadata->>'project_name' LIKE '%@%'
   OR metadata->>'project_name' LIKE '% @ %'
ORDER BY metadata->>'project_name'
LIMIT 50;

\echo ''
\echo '5. PROJECTS CONTAINING "PEAK":'
\echo '--------------------------------------------------------------------------------'

SELECT DISTINCT
    metadata->>'project_name' as project_name,
    metadata->>'property_type' as property_type
FROM embeddings
WHERE metadata->>'project_name' ILIKE '%peak%'
ORDER BY metadata->>'project_name'
LIMIT 50;

\echo ''
\echo '6. PROJECTS CONTAINING "BAY":'
\echo '--------------------------------------------------------------------------------'

SELECT DISTINCT
    metadata->>'project_name' as project_name,
    metadata->>'property_type' as property_type
FROM embeddings
WHERE metadata->>'project_name' ILIKE '%bay%'
ORDER BY metadata->>'project_name'
LIMIT 50;

\echo ''
\echo '7. PROJECTS CONTAINING "RESIDENCES":'
\echo '--------------------------------------------------------------------------------'

SELECT DISTINCT
    metadata->>'project_name' as project_name,
    metadata->>'property_type' as property_type
FROM embeddings
WHERE metadata->>'project_name' ILIKE '%residence%'
ORDER BY metadata->>'project_name'
LIMIT 50;

\echo ''
\echo '8. PROPERTY TYPE DISTRIBUTION:'
\echo '--------------------------------------------------------------------------------'

SELECT 
    metadata->>'property_type' as property_type,
    COUNT(DISTINCT metadata->>'project_name') as unique_projects,
    COUNT(*) as total_records
FROM embeddings
WHERE metadata->>'property_type' IS NOT NULL
GROUP BY metadata->>'property_type'
ORDER BY COUNT(DISTINCT metadata->>'project_name') DESC;

\echo ''
\echo '9. PROJECTS WITH "QUEENS" (e.g., Queens Peak):'
\echo '--------------------------------------------------------------------------------'

SELECT DISTINCT
    metadata->>'project_name' as project_name,
    metadata->>'property_type' as property_type
FROM embeddings
WHERE metadata->>'project_name' ILIKE '%queens%'
ORDER BY metadata->>'project_name';

\echo ''
\echo '10. PROJECTS WITH "SHENTON" (e.g., Shenton Bay):'
\echo '--------------------------------------------------------------------------------'

SELECT DISTINCT
    metadata->>'project_name' as project_name,
    metadata->>'property_type' as property_type
FROM embeddings
WHERE metadata->>'project_name' ILIKE '%shenton%'
ORDER BY metadata->>'project_name';

\echo ''
\echo '11. PROJECTS WITH "ANCHORAGE":'
\echo '--------------------------------------------------------------------------------'

SELECT DISTINCT
    metadata->>'project_name' as project_name,
    metadata->>'property_type' as property_type
FROM embeddings
WHERE metadata->>'project_name' ILIKE '%anchorage%'
ORDER BY metadata->>'project_name';

\echo ''
\echo '12. PROJECTS WITH "SAIL" OR "DUO":'
\echo '--------------------------------------------------------------------------------'

SELECT DISTINCT
    metadata->>'project_name' as project_name,
    metadata->>'property_type' as property_type
FROM embeddings
WHERE metadata->>'project_name' ILIKE '%sail%'
   OR metadata->>'project_name' ILIKE '%duo%'
ORDER BY metadata->>'project_name';

\echo ''
\echo '================================================================================'
\echo 'ANALYSIS COMPLETE!'
\echo '================================================================================'
