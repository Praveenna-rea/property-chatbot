-- Enable pgvector extension for vector operations
-- This needs to be run by a superuser or user with CREATE EXTENSION privilege

CREATE EXTENSION IF NOT EXISTS vector;

-- Verify extension is installed
SELECT * FROM pg_extension WHERE extname = 'vector';
