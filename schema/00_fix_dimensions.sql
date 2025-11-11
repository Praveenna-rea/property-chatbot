-- Fix embedding dimensions from 1024 to 1536 for Titan V1
-- Run this if you already created the table with wrong dimensions

SET search_path TO ai_app;

-- Drop the table and recreate with correct dimensions
DROP TABLE IF EXISTS project_embeddings CASCADE;

-- Now run 02_create_embeddings_table.sql to recreate with correct dimensions
