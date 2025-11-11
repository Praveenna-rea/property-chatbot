"""
Audit Logging System for Chatbot
Logs all queries, responses, metrics, and user feedback
"""
import uuid
import json
from datetime import datetime
from typing import Dict, Optional
from .database import DBConnectionPool
from .logger import get_logger
from .json_utils import make_json_serializable

logger = get_logger()


class AuditLogger:
    """Handles audit logging for chatbot queries and feedback."""
    
    def __init__(self, db_pool: DBConnectionPool = None):
        """
        Initialize audit logger with database pool.
        
        Args:
            db_pool: Database connection pool (if None, creates new one)
        """
        self.db = db_pool if db_pool else DBConnectionPool()
    
    def log_query(
        self,
        query_id: str,
        session_id: str,
        user_query: str,
        assistant_response: str,
        metadata: Dict,
        status: str = 'success',
        error_message: Optional[str] = None,
        user_ip: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> str:
        """
        Log a chatbot query with full details.
        
        Args:
            query_id: Unique identifier for this query (UUID)
            session_id: Session identifier
            user_query: User's question
            assistant_response: Chatbot's response
            metadata: Full metadata including timing, projects, etc.
            status: 'success', 'error', or 'partial'
            error_message: Error details if status is error
            user_ip: User's IP address
            user_agent: User's browser agent
            
        Returns:
            query_id: The same query_id that was passed in
        """
        
        try:
            # Extract metrics from metadata
            projects_found = metadata.get('projects_found', 0)
            data_summary = metadata.get('data_summary', {})
            timing = metadata.get('timing', {})
            
            total_transactions = data_summary.get('total_transactions', 0)
            total_listings = data_summary.get('total_listings', 0)
            
            retrieval_time = timing.get('search_time', 0)
            first_token_time = timing.get('first_token_time', 0)
            total_time = timing.get('total_time', 0)
            
            # Extract query params (if available)
            query_params = metadata.get('query_params', {})
            
            # Prepare search results summary
            search_results = {
                'projects_found': projects_found,
                'data_summary': data_summary,
                'query_debug': metadata.get('query_debug', [])
            }
            
            insert_query = """
                INSERT INTO ai_app.vector_audit_logs (
                    query_id, session_id, user_query, query_timestamp,
                    assistant_response, response_timestamp,
                    projects_found, total_transactions, total_listings,
                    retrieval_time_seconds, first_token_time_seconds, total_time_seconds,
                    status, error_message,
                    query_params, search_results, metadata,
                    user_ip, user_agent
                ) VALUES (
                    %s, %s, %s, CURRENT_TIMESTAMP,
                    %s, CURRENT_TIMESTAMP,
                    %s, %s, %s,
                    %s, %s, %s,
                    %s, %s,
                    %s::jsonb, %s::jsonb, %s::jsonb,
                    %s, %s
                )
            """
            
            # Clean metadata using shared utility
            clean_query_params = make_json_serializable(query_params)
            clean_search_results = make_json_serializable(search_results)
            clean_metadata = make_json_serializable(metadata)
            
            self.db.execute_query(insert_query, (
                query_id, session_id, user_query,
                assistant_response,
                projects_found, total_transactions, total_listings,
                retrieval_time, first_token_time, total_time,
                status, error_message,
                json.dumps(clean_query_params), 
                json.dumps(clean_search_results), 
                json.dumps(clean_metadata),
                user_ip, user_agent
            ))
            
            logger.info(f"Logged query {query_id} for session {session_id}")
            return query_id
        except Exception as e:
            logger.error(f"Failed to log query: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            # Don't fail the main query if logging fails
            return query_id
    
    def log_feedback(
        self,
        query_id: str,
        feedback_type: str,
        feedback_comment: Optional[str] = None
    ) -> bool:
        """
        Log user feedback for a query.
        
        Args:
            query_id: Query identifier
            feedback_type: 'positive', 'negative', or 'neutral'
            feedback_comment: Optional comment from user
            
        Returns:
            True if successful, False otherwise
        """
        try:
            update_query = """
                UPDATE ai_app.vector_audit_logs
                SET feedback_type = %s,
                    feedback_timestamp = CURRENT_TIMESTAMP,
                    feedback_comment = %s
                WHERE query_id = %s
            """
            
            self.db.execute_query(update_query, (
                feedback_type,
                feedback_comment,
                query_id
            ))
            
            logger.info(f"Logged {feedback_type} feedback for query {query_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to log feedback: {e}")
            return False
    
    def get_query_stats(self, days: int = 7) -> Dict:
        """
        Get statistics for queries in the last N days.
        
        Args:
            days: Number of days to look back
            
        Returns:
            Dictionary with statistics
        """
        try:
            stats_query = f"""
                SELECT 
                    COUNT(*) as total_queries,
                    COUNT(CASE WHEN status = 'success' THEN 1 END) as successful_queries,
                    COUNT(CASE WHEN status = 'error' THEN 1 END) as failed_queries,
                    COUNT(CASE WHEN feedback_type = 'positive' THEN 1 END) as positive_feedback,
                    COUNT(CASE WHEN feedback_type = 'negative' THEN 1 END) as negative_feedback,
                    AVG(total_time_seconds) as avg_response_time,
                    AVG(projects_found) as avg_projects_found
                FROM ai_app.vector_audit_logs
                WHERE query_timestamp >= CURRENT_TIMESTAMP - INTERVAL '{days} days'
            """
            
            results = self.db.execute_query(stats_query)
            
            if results:
                result = results[0]
                return {
                    'total_queries': result.get('total_queries', 0) or 0,
                    'successful_queries': result.get('successful_queries', 0) or 0,
                    'failed_queries': result.get('failed_queries', 0) or 0,
                    'positive_feedback': result.get('positive_feedback', 0) or 0,
                    'negative_feedback': result.get('negative_feedback', 0) or 0,
                    'avg_response_time': float(result.get('avg_response_time', 0) or 0),
                    'avg_projects_found': float(result.get('avg_projects_found', 0) or 0)
                }
            
            return {}
            
        except Exception as e:
            logger.error(f"Failed to get query stats: {e}")
            return {}
    
    def get_recent_queries(self, session_id: str, limit: int = 10) -> list:
        """
        Get recent queries for a session.
        
        Args:
            session_id: Session identifier
            limit: Maximum number of queries to return
            
        Returns:
            List of query dictionaries
        """
        try:
            query = """
                SELECT 
                    query_id, user_query, assistant_response,
                    projects_found, total_transactions, total_listings,
                    total_time_seconds, status, feedback_type,
                    query_timestamp
                FROM ai_app.vector_audit_logs
                WHERE session_id = %s
                ORDER BY query_timestamp DESC
                LIMIT %s
            """
            
            results = self.db.execute_query(query, (session_id, limit))
            
            queries = []
            for row in results:
                queries.append({
                    'query_id': row.get('query_id'),
                    'user_query': row.get('user_query'),
                    'assistant_response': row.get('assistant_response'),
                    'projects_found': row.get('projects_found'),
                    'total_transactions': row.get('total_transactions'),
                    'total_listings': row.get('total_listings'),
                    'total_time_seconds': float(row.get('total_time_seconds', 0) or 0),
                    'status': row.get('status'),
                    'feedback_type': row.get('feedback_type'),
                    'query_timestamp': row.get('query_timestamp').isoformat() if row.get('query_timestamp') else None
                })
            
            return queries
            
        except Exception as e:
            logger.error(f"Failed to get recent queries: {e}")
            return []
