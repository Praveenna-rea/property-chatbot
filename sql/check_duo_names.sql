SELECT DISTINCT 
    metadata->>'name' as project_name,
    metadata->>'type' as property_type,
    metadata->>'location' as location,
    COUNT(*) as record_count
FROM project_embeddings
WHERE metadata->>'name' ILIKE '%duo%'
GROUP BY metadata->>'name', metadata->>'type', metadata->>'location'
ORDER BY COUNT(*) DESC;
