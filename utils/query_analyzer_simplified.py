"""
Query Analyzer - SIMPLIFIED VERSION (No Regex)
AI handles all complex parsing, this only does minimal keyword detection
"""
from typing import Dict
from .logger import get_logger

logger = get_logger()


class QueryAnalyzer:
    """
    Simplified query analyzer - AI does the heavy lifting.
    This only handles basic keyword detection.
    """
    
    def __init__(self):
        # Activity type keywords (simple string matching, no regex)
        self.rent_keywords = {'rent', 'rental', 'lease', 'tenancy', 'rented', 'leasing'}
        self.yield_keywords = {'yield', 'yields', 'roi', 'return on investment', 'rental yield'}
        
    def analyze(self, query: str) -> Dict:
        """
        Minimal analysis - AI parser handles the rest.
        
        Returns:
            Dict with: activity_type, is_yield_query, query_type
        """
        query_lower = query.lower()
        
        # Simple keyword detection (no regex needed)
        is_rental = any(keyword in query_lower for keyword in self.rent_keywords)
        is_yield = any(keyword in query_lower for keyword in self.yield_keywords)
        
        # Determine activity type
        activity_type = 'rent' if is_rental else 'sale'
        
        # Detect analytical queries (simple keywords)
        analytical_keywords = [
            'most', 'least', 'top', 'bottom', 'highest', 'lowest',
            'best', 'worst', 'expensive', 'cheap', 'affordable',
            'compare', 'comparison', 'versus', 'vs', 'between',
            'average', 'mean', 'median', 'total', 'all', 'across',
            'areas', 'districts', 'regions', 'towns'
        ]
        is_analytical = any(keyword in query_lower for keyword in analytical_keywords)
        
        # Detect commercial queries (simple keywords)
        commercial_keywords = ['commercial', 'industrial', 'office', 'retail', 'shophouse']
        is_commercial = any(keyword in query_lower for keyword in commercial_keywords)
        
        result = {
            'raw_query': query,
            'activity_type': activity_type,
            'is_yield_query': is_yield,
            'is_analytical': is_analytical,
            'is_commercial_explicit': is_commercial,
            'query_type': 'analytical' if is_analytical else 'simple'
        }
        
        logger.info(f"Query analysis: {result['query_type']} | Activity: {activity_type} | Yield: {is_yield}")
        
        return result
