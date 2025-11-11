-- Create audit logging table for chatbot queries and feedback
-- Location: ai_app schema (same as other tables)

CREATE TABLE IF NOT EXISTS ai_app.vector_audit_logs (
    -- Primary Key
    log_id SERIAL PRIMARY KEY,
    session_id TEXT NOT NULL,
    query_id TEXT NOT NULL UNIQUE,  -- Unique identifier for each query
    
    -- Query Information
    user_query TEXT NOT NULL,
    query_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Response Information
    assistant_response TEXT,
    response_timestamp TIMESTAMP,
    
    -- Metrics
    projects_found INTEGER DEFAULT 0,
    total_transactions INTEGER DEFAULT 0,
    total_listings INTEGER DEFAULT 0,
    
    -- Timing Metrics
    retrieval_time_seconds NUMERIC(10, 3),
    first_token_time_seconds NUMERIC(10, 3),
    total_time_seconds NUMERIC(10, 3),
    
    -- Status
    status TEXT CHECK (status IN ('success', 'error', 'partial')),
    error_message TEXT,
    
    -- Technical Details (JSON)
    query_params JSONB,  -- Query parameters from analyzer
    search_results JSONB,  -- Search results metadata
    metadata JSONB,  -- Full metadata from response
    
    -- Feedback
    feedback_type TEXT CHECK (feedback_type IN ('positive', 'negative', 'neutral', NULL)),
    feedback_timestamp TIMESTAMP,
    feedback_comment TEXT,
    
    -- User Context
    user_ip TEXT,
    user_agent TEXT,
    
    -- Indexes for fast querying
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_audit_session_id ON ai_app.vector_audit_logs(session_id);
CREATE INDEX IF NOT EXISTS idx_audit_query_timestamp ON ai_app.vector_audit_logs(query_timestamp);
CREATE INDEX IF NOT EXISTS idx_audit_status ON ai_app.vector_audit_logs(status);
CREATE INDEX IF NOT EXISTS idx_audit_feedback_type ON ai_app.vector_audit_logs(feedback_type);
CREATE INDEX IF NOT EXISTS idx_audit_created_at ON ai_app.vector_audit_logs(created_at);

-- Create trigger to update updated_at timestamp
CREATE OR REPLACE FUNCTION ai_app.update_audit_logs_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_audit_logs_timestamp
    BEFORE UPDATE ON ai_app.vector_audit_logs
    FOR EACH ROW
    EXECUTE FUNCTION ai_app.update_audit_logs_timestamp();

-- Add comments for documentation
COMMENT ON TABLE ai_app.vector_audit_logs IS 'Audit log for all chatbot queries, responses, metrics, and user feedback';
COMMENT ON COLUMN ai_app.vector_audit_logs.query_id IS 'Unique identifier for each query (UUID)';
COMMENT ON COLUMN ai_app.vector_audit_logs.session_id IS 'Session identifier for grouping related queries';
COMMENT ON COLUMN ai_app.vector_audit_logs.status IS 'Query execution status: success, error, or partial';
COMMENT ON COLUMN ai_app.vector_audit_logs.feedback_type IS 'User feedback: positive (thumbs up), negative (thumbs down), or neutral (comment only)';
COMMENT ON COLUMN ai_app.vector_audit_logs.metadata IS 'Full metadata JSON including query_debug, data_summary, timing details';
