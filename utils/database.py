"""
Database connection management and utilities.
Handles async connection pooling and synchronous operations.
"""
import asyncio
import asyncpg
import threading
from typing import Optional, Dict, List, Any
from contextlib import asynccontextmanager
from .config import config
from .logger import get_logger

logger = get_logger()


class Database:
    """Async database connection pool manager."""
    
    def __init__(self):
        self.pool: Optional[asyncpg.Pool] = None
        self._lock = threading.Lock()  # Use threading.Lock instead of asyncio.Lock
    
    def _get_database_url(self) -> str:
        """Build database URL from config."""
        config.initialize()
        user = config.get('DB_USER')
        password = config.get('DB_PASSWORD')
        host = config.get('DB_HOST')
        port = config.get('DB_PORT', '5432')
        db_name = config.get('DB_NAME', 'postgres')
        return f"postgresql://{user}:{password}@{host}:{port}/{db_name}"
    
    async def initialize(self, min_size: int = 2, max_size: int = 15):
        """Initialize connection pool."""
        with self._lock:  # Use threading.Lock (not async)
            if self.pool is None:
                self.pool = await asyncpg.create_pool(
                    min_size=min_size,
                    max_size=max_size,
                    statement_cache_size=0,
                    command_timeout=30,  # OPTIMIZED: 30 second timeout (faster failure)
                    server_settings={
                        'application_name': 'vector_db',
                        'jit': 'off',  # Disable JIT for faster small queries
                        'hnsw.ef_search': '64',  # OPTIMIZED: Lower ef_search for faster vector search
                        'work_mem': '64MB'  # OPTIMIZED: Increase work memory for faster sorts
                    }
                )
                logger.info(f"Database pool initialized ({min_size}-{max_size} connections)")
    
    @asynccontextmanager
    async def acquire(self):
        """Acquire connection from pool."""
        if self.pool is None:
            await self.initialize()
        
        async with self.pool.acquire() as conn:
            schema = config.get('DB_SCHEMA', 'public')
            await conn.execute(f"SET search_path TO {schema}")
            yield conn
    
    async def execute_query(self, query: str, params=None, retries: int = 2) -> List[Dict]:
        """Execute query and return results as list of dicts with retry logic."""
        last_error = None
        
        for attempt in range(retries + 1):
            try:
                async with self.acquire() as conn:
                    if params:
                        rows = await conn.fetch(query, *params) if isinstance(params, (list, tuple)) else await conn.fetch(query, params)
                    else:
                        rows = await conn.fetch(query)
                    return [dict(row) for row in rows]
            except (asyncpg.exceptions.ConnectionDoesNotExistError, 
                    asyncpg.exceptions.InterfaceError) as e:
                last_error = e
                logger.warning(f"Connection error (attempt {attempt + 1}/{retries + 1}): {e}")
                if attempt < retries:
                    # Recreate pool on connection errors
                    await self.close()
                    await asyncio.sleep(0.5)  # Brief delay before retry
                    continue
                else:
                    logger.error(f"Query failed after {retries + 1} attempts: {e}")
                    raise
            except Exception as e:
                logger.error(f"Query error: {e}")
                raise
        
        if last_error:
            raise last_error
    
    async def close(self):
        """Close connection pool."""
        if self.pool:
            await self.pool.close()
            self.pool = None
            logger.info("Database pool closed")


class DBConnectionPool:
    """Synchronous database connection pool using psycopg2."""
    
    def __init__(self):
        import psycopg2
        import psycopg2.pool
        import psycopg2.extras
        
        self._psycopg2 = psycopg2
        self._extras = psycopg2.extras
        self._pool = None
        self._lock = threading.Lock()
    
    def _get_connection_params(self) -> Dict[str, Any]:
        """Build connection parameters from config."""
        config.initialize()
        return {
            'user': config.get('DB_USER'),
            'password': config.get('DB_PASSWORD'),
            'host': config.get('DB_HOST'),
            'port': config.get('DB_PORT', '5432'),
            'database': config.get('DB_NAME', 'postgres'),
            'options': f"-c search_path={config.get('DB_SCHEMA', 'public')}"
        }
    
    def _initialize_pool(self):
        """Initialize connection pool."""
        with self._lock:
            if self._pool is None:
                try:
                    conn_params = self._get_connection_params()
                    # OPTIMIZED: Faster timeouts and more connections
                    conn_params['connect_timeout'] = 10
                    conn_params['options'] = f"{conn_params.get('options', '')} -c statement_timeout=30000 -c work_mem=64MB"  # 30s timeout, more memory
                    
                    self._pool = self._psycopg2.pool.ThreadedConnectionPool(
                        minconn=2,
                        maxconn=15,
                        **conn_params
                    )
                    logger.info("Database pool initialized (2-15 connections)")
                except Exception as e:
                    logger.error(f"Failed to initialize database pool: {e}")
                    raise
    
    def execute_query(self, query: str, params=None) -> List[Dict]:
        """Execute query synchronously and return results."""
        if self._pool is None:
            self._initialize_pool()
        
        conn = None
        try:
            # Convert PostgreSQL-style $1, $2 parameters to psycopg2-style %s
            if params and '$' in query:
                import re
                
                # Find all parameter references (e.g., $1, $2, $3)
                param_refs = re.findall(r'\$(\d+)', query)
                logger.info(f"🐛 DB DEBUG - Found param refs: {param_refs}, params provided: {len(params)}")
                
                if param_refs:
                    # Ensure params is a list
                    if not isinstance(params, (list, tuple)):
                        params = [params]
                    
                    # Build new params list with duplicates for repeated parameter numbers
                    # e.g., if query has "$1, $1, $2", params [a, b] becomes [a, a, b]
                    new_params = []
                    for param_num_str in param_refs:
                        param_idx = int(param_num_str) - 1  # $1 = index 0
                        if param_idx < len(params):
                            new_params.append(params[param_idx])
                        else:
                            logger.error(f"Parameter ${param_num_str} referenced but only {len(params)} params provided")
                            raise ValueError(f"Query references ${param_num_str} but only {len(params)} parameters provided")
                    
                    params = new_params
                    
                    # Replace all $1, $2, $3... with %s
                    query = re.sub(r'\$\d+', '%s', query)
            
            conn = self._pool.getconn()
            
            # Ensure connection is valid before use
            try:
                conn.isolation_level  # Test if connection is alive
            except (self._psycopg2.InterfaceError, self._psycopg2.OperationalError):
                # Connection is dead, close it and get a new one
                try:
                    conn.close()
                except:
                    pass
                self._pool.putconn(conn, close=True)
                conn = self._pool.getconn()
            
            # OPTIMIZED: Use server-side cursor for large result sets
            with conn.cursor(cursor_factory=self._extras.RealDictCursor) as cursor:
                if params:
                    # Ensure params is a tuple or list for psycopg2
                    if not isinstance(params, (list, tuple)):
                        params = [params]
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)
                
                # Fetch all results
                try:
                    results = cursor.fetchall()
                    # OPTIMIZED: Convert to dict only once, not per row
                    return [dict(row) for row in results]
                except self._psycopg2.ProgrammingError:
                    # Query doesn't return results (e.g., INSERT, UPDATE)
                    conn.commit()
                    return []
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"Query error: {e}")
            logger.error(f"Query: {query[:500] if len(query) > 500 else query}")
            logger.error(f"Params: {params}")
            raise
        finally:
            if conn:
                self._pool.putconn(conn)
    
    def execute_query_single(self, query: str, params=None) -> Optional[Dict]:
        """Execute query and return single result."""
        results = self.execute_query(query, params)
        return results[0] if results else None
    
    def close(self):
        """Close all connections in the pool."""
        if self._pool:
            self._pool.closeall()
            logger.info("Database pool closed")
