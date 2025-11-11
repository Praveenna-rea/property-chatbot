"""
Data Fetcher - SQL Operations for Hybrid Search
Handles all database queries for transactions, listings, and projects
"""
import json
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from .logger import get_logger

logger = get_logger()


class DataFetcher:
    """Handles all SQL data fetching operations for search."""
    
    def __init__(self, db_pool, query_analyzer, query_debug_list):
        """
        Initialize data fetcher.
        
        Args:
            db_pool: Database connection pool
            query_analyzer: QueryAnalyzer instance for building filters
            query_debug_list: Reference to list for tracking query debug info
        """
        self.db = db_pool
        self.query_analyzer = query_analyzer
        self.query_debug = query_debug_list
    
    def get_transactions(
        self, 
        project_ids: List[str], 
        limit: int = 50,
        months_back: int = 12,
        include_commercial: bool = True,
        query_params: Dict = None
    ) -> Dict[str, List[Dict]]:
        """
        Fetch recent transactions for projects (both private and commercial).
        Optimized with UNION ALL and per-project limits.
        Applies business rules: address search, activity type, date filters, construction status.
        """
        try:
            query_params = query_params or {}
            cutoff_date = datetime.now() - timedelta(days=30 * months_back)
            per_project_limit = min(15, limit)  # ACCURACY PRIORITY: 15 transactions per project for complete data
            
            # Build additional WHERE clauses based on query params
            additional_filters = []
            
            # RULE 1: Unit number (if applicable) - Column exists in transaction tables
            if query_params.get('unit_number'):
                unit_filter = self.query_analyzer.build_unit_filter(query_params['unit_number'])
                if unit_filter:
                    additional_filters.append(f"({unit_filter})")
            
            # RULE 3: Activity type (default 'sale', only 'rent' if explicitly mentioned)
            activity_type = query_params.get('activity_type', 'sale')
            additional_filters.append(f"activity_type = '{activity_type}'")
            
            # RULE 2: Date filter
            date_filter_sql = query_params.get('date_filter', {}).get('sql')
            if date_filter_sql:
                date_condition = date_filter_sql
                logger.info(f"Applying user-specified date filter: {date_filter_sql}")
            else:
                date_condition = "1=1"
                logger.info(f"No date filter - showing {per_project_limit} most recent transactions per project")
            
            # Combine filters
            where_clause = " AND ".join(additional_filters) if additional_filters else "1=1"
            
            if include_commercial:
                # OPTIMIZED: Use subquery with LIMIT before window function to reduce rows scanned
                query = f"""
                    WITH filtered_private AS (
                        SELECT 
                            project_dwid,
                            activity_date,
                            activity_price_int as transaction_price,
                            activity_psf_int as price_psf,
                            unit_mix,
                            property_type,
                            gross_floor_area_sqft,
                            floor_label,
                            tenure_type,
                            bedroom_count,
                            activity_type,
                            unit_number,
                            'private' as transaction_category
                        FROM ai_app.transacted_summary_formatted_prod_sg
                        WHERE project_dwid = ANY($1)
                          AND {date_condition}
                          AND activity_price_int > 0
                          AND country_code = 'SG'
                          AND {where_clause}
                        ORDER BY project_dwid, activity_date DESC
                        LIMIT 1000
                    ),
                    filtered_commercial AS (
                        SELECT 
                            project_dwid,
                            activity_date,
                            activity_price_int as transaction_price,
                            activity_psf_int as price_psf,
                            unit_mix,
                            property_type,
                            gross_floor_area_sqft,
                            floor_label,
                            tenure_type,
                            bedroom_count,
                            activity_type,
                            unit_number,
                            'commercial' as transaction_category
                        FROM ai_app.transacted_commercial_summary_formatted_prod_sg
                        WHERE project_dwid = ANY($1)
                          AND {date_condition}
                          AND activity_price_int > 0
                          AND country_code = 'SG'
                          AND {where_clause}
                        ORDER BY project_dwid, activity_date DESC
                        LIMIT 1000
                    ),
                    combined_transactions AS (
                        SELECT *, ROW_NUMBER() OVER (PARTITION BY project_dwid ORDER BY activity_date DESC) as rn
                        FROM (
                            SELECT * FROM filtered_private
                            UNION ALL
                            SELECT * FROM filtered_commercial
                        ) combined
                    )
                    SELECT 
                        project_dwid,
                        activity_date,
                        transaction_price,
                        price_psf,
                        unit_mix,
                        property_type,
                        gross_floor_area_sqft,
                        floor_label,
                        tenure_type,
                        bedroom_count,
                        activity_type,
                        unit_number,
                        transaction_category
                    FROM combined_transactions
                    WHERE rn <= $2
                    ORDER BY activity_date DESC
                """
                date_filter_desc = "ALL (no filter)" if date_condition == "1=1" else date_condition
                logger.info(f"Transaction query: {len(project_ids)} projects, unit={query_params.get('unit_number')}, date={date_filter_desc}, type={activity_type}")
                
                results = self.db.execute_query(query, [project_ids, per_project_limit])
                
                # Track for debug
                filter_summary = f"activity_type={activity_type}"
                if query_params.get('unit_number'):
                    filter_summary += f", unit_filter=YES (unit={query_params['unit_number']})"
                if date_condition != "1=1":
                    filter_summary += f", date_filter=YES"
                else:
                    filter_summary += f", date_filter=NO (all records)"
                
                self.query_debug.append({
                    'step': 2,
                    'name': 'Transaction Query',
                    'description': f'Fetch up to {per_project_limit} recent transactions per project | Filters: {filter_summary}',
                    'sql': query.strip(),
                    'params': f'project_ids={len(project_ids)}, limit_per_project={per_project_limit}',
                    'results': len(results),
                    'query_type': 'SQL with UNION ALL + Window Functions'
                })
            else:
                # OPTIMIZED: Private transactions only with LIMIT before window function
                query = f"""
                    WITH filtered_transactions AS (
                        SELECT 
                            project_dwid,
                            activity_date,
                            activity_price_int as transaction_price,
                            activity_psf_int as price_psf,
                            unit_mix,
                            property_type,
                            gross_floor_area_sqft,
                            floor_label,
                            tenure_type,
                            bedroom_count,
                            activity_type,
                            unit_number,
                            'private' as transaction_category
                        FROM ai_app.transacted_summary_formatted_prod_sg
                        WHERE project_dwid = ANY($1)
                          AND {date_condition}
                          AND activity_price_int > 0
                          AND country_code = 'SG'
                          AND {where_clause}
                        ORDER BY project_dwid, activity_date DESC
                        LIMIT 1000
                    ),
                    ranked_transactions AS (
                        SELECT *,
                            ROW_NUMBER() OVER (PARTITION BY project_dwid ORDER BY activity_date DESC) as rn
                        FROM filtered_transactions
                    )
                    SELECT 
                        project_dwid,
                        activity_date,
                        transaction_price,
                        price_psf,
                        unit_mix,
                        property_type,
                        gross_floor_area_sqft,
                        floor_label,
                        tenure_type,
                        bedroom_count,
                        activity_type,
                        unit_number,
                        transaction_category
                    FROM ranked_transactions
                    WHERE rn <= $2
                    ORDER BY activity_date DESC
                """
                logger.info(f"Transaction query (private) filters: project_ids={project_ids[:3]}..., unit_number={query_params.get('unit_number')}, activity_type={activity_type}")
                
                results = self.db.execute_query(query, [project_ids, per_project_limit])
                
                filter_summary = f"activity_type={activity_type}"
                if query_params.get('unit_number'):
                    filter_summary += f", unit_filter=YES (unit={query_params['unit_number']})"
                
                self.query_debug.append({
                    'step': 2,
                    'name': 'Transaction Query',
                    'description': f'Fetch up to {per_project_limit} recent private transactions per project | Filters: {filter_summary}',
                    'sql': query.strip(),
                    'params': f'project_ids={len(project_ids)}, limit_per_project={per_project_limit}',
                    'results': len(results),
                    'query_type': 'SQL with Window Functions'
                })
            
            # Group by project
            transactions_by_project = {}
            for row in results:
                pid = row['project_dwid']
                if pid not in transactions_by_project:
                    transactions_by_project[pid] = []
                transactions_by_project[pid].append(row)
            
            logger.info(f"Fetched {len(results)} transactions for {len(project_ids)} projects")
            return transactions_by_project
            
        except Exception as e:
            logger.error(f"Error fetching transactions: {e}")
            return {}
    
    def get_listings(self, project_ids: List[str], limit: int = 100, query_params: Dict = None) -> Dict[str, List[Dict]]:
        """
        Fetch active listings for projects.
        Optimized with per-project limits.
        Applies business rules: address search, activity type (rent/sale).
        """
        try:
            query_params = query_params or {}
            if not isinstance(limit, int):
                limit = 100
            per_project_limit = min(20, limit)  # ACCURACY PRIORITY: 20 listings per project for complete data
            
            # Build additional WHERE clauses based on query params
            additional_filters = []
            
            # Filter by activity type if specified (rent/sale)
            activity_type = query_params.get('activity_type')
            if activity_type and activity_type in ['rent', 'sale']:
                additional_filters.append(f"activity_type = '{activity_type}'")
                logger.info(f"Filtering listings by activity_type: {activity_type}")
            
            where_clause = " AND ".join(additional_filters) if additional_filters else "1=1"
            
            logger.info(f"Fetching listings - current date: {datetime.now().strftime('%Y-%m-%d')}")
            
            # OPTIMIZED: Use smaller fixed LIMIT before window function (100 rows max)
            query = f"""
                WITH filtered_listings AS (
                    SELECT 
                        project_dwid,
                        activity_date,
                        first_listing_date,
                        last_listing_date,
                        days_on_market,
                        activity_price,
                        activity_psf,
                        unit_mix,
                        property_type,
                        gross_floor_area_sqft,
                        bedroom_count,
                        bathroom_count,
                        activity_type,
                        status_code,
                        tenure_type,
                        listing_title,
                        agent_name,
                        agent_agency
                    FROM ai_app.listed_summary_prod_sg
                    WHERE project_dwid = ANY($1)
                      AND is_published = true
                      AND activity_price > 0
                      AND country_code = 'SG'
                      AND {where_clause}
                    ORDER BY project_dwid, activity_date DESC
                    LIMIT 1000
                ),
                ranked_listings AS (
                    SELECT *,
                        ROW_NUMBER() OVER (PARTITION BY project_dwid ORDER BY activity_date DESC) as rn
                    FROM filtered_listings
                )
                SELECT 
                    project_dwid,
                    activity_date,
                    first_listing_date,
                    last_listing_date,
                    days_on_market,
                    activity_price,
                    activity_psf,
                    unit_mix,
                    property_type,
                    gross_floor_area_sqft,
                    bedroom_count,
                    bathroom_count,
                    activity_type,
                    status_code,
                    tenure_type,
                    listing_title,
                    agent_name,
                    agent_agency
                FROM ranked_listings
                WHERE rn <= $2
                ORDER BY activity_date DESC
            """
            
            results = self.db.execute_query(query, [project_ids, per_project_limit])
            
            # Track for debug
            activity_type = query_params.get('activity_type')
            if activity_type:
                filter_summary = f"Activity type: {activity_type}"
            else:
                filter_summary = "All activity types (sale, rent, resale, etc.)"
            self.query_debug.append({
                'step': 3,
                'name': 'Listing Query',
                'description': f'Fetch up to {per_project_limit} active listings per project | Filters: {filter_summary}',
                'sql': query.strip(),
                'params': f'project_ids={len(project_ids)}, limit_per_project={per_project_limit}',
                'results': len(results),
                'query_type': 'SQL with Window Functions'
            })
            
            # Group by project
            listings_by_project = {}
            for row in results:
                pid = row['project_dwid']
                if pid not in listings_by_project:
                    listings_by_project[pid] = []
                listings_by_project[pid].append(row)
            
            if len(results) == 0:
                logger.warning(f"0 listings found for {len(project_ids)} projects")
            else:
                logger.info(f"Fetched {len(results)} listings for {len(project_ids)} projects")
            
            return listings_by_project
            
        except Exception as e:
            logger.error(f"Error fetching listings: {e}")
            return {}
    
    def get_projects_by_ids(self, project_ids: List[str]) -> List[Dict]:
        """
        Get project details for a list of project IDs.
        Used for follow-up queries and comparisons.
        """
        if not project_ids:
            return []
        
        # Query the embeddings table for project metadata (using project_dwid)
        placeholders = ', '.join([f'${i+1}' for i in range(len(project_ids))])
        sql = f"""
            SELECT 
                project_dwid,
                text_content as content,
                metadata,
                1.0 as similarity
            FROM ai_app.project_embeddings
            WHERE project_dwid IN ({placeholders})
        """
        
        projects = self.db.execute_query(sql, project_ids)
        
        # Parse metadata and map project_dwid to project_id
        for proj in projects:
            if isinstance(proj.get('metadata'), str):
                proj['metadata'] = json.loads(proj['metadata'])
            # Map project_dwid to project_id for backward compatibility
            if 'project_dwid' in proj:
                proj['project_id'] = proj['project_dwid']
        
        logger.info(f"Retrieved {len(projects)} projects by IDs")
        return projects
    
    def search_projects_by_region(self, region_code: Optional[str], district: Optional[str], limit: int, activity_type: str) -> List[Dict]:
        """
        Search for projects by region code or district.
        Used when user specifies CCR, RCR, OCR, or D01-D28.
        """
        # CRITICAL SPEED OPTIMIZATION:
        # Query the PROJECT table (small), not TRANSACTION table (huge!)
        # The embeddings table has district/region in metadata
        
        # Use ILIKE for flexible matching since metadata structure varies
        filter_conditions = []
        
        if region_code:
            # Search for region in metadata JSON text
            filter_conditions.append(f"metadata::text ILIKE '%{region_code}%'")
        
        if district:
            # Search for district in metadata JSON text
            filter_conditions.append(f"metadata::text ILIKE '%{district}%'")
        
        # Always filter by Singapore
        filter_conditions.append("metadata::text ILIKE '%SG%'")
        
        where_clause = " AND ".join(filter_conditions) if filter_conditions else "1=1"
        
        # Query project embeddings (much faster than transactions!) - using project_dwid
        sql = f"""
            SELECT project_dwid, metadata
            FROM ai_app.project_embeddings
            WHERE {where_clause}
            LIMIT {limit * 3}
        """
        
        results = self.db.execute_query(sql, [])  # No params needed for ILIKE
        
        if not results:
            return []
        
        # Return projects directly (they already have metadata)
        projects = []
        for r in results:
            meta = r.get('metadata', {})
            if isinstance(meta, str):
                meta = json.loads(meta)
            
            projects.append({
                'project_id': r['project_dwid'],  # Using project_dwid
                'metadata': meta,
                'similarity': 1.0  # Max similarity since it's an exact match
            })
        
        logger.info(f"Retrieved {len(projects)} projects from embeddings table")
        return projects
