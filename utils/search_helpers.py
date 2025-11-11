"""
Search Helper Utilities
Provides utility functions for search operations and statistics
"""
import re
import json
from typing import List, Dict


class SearchHelpers:
    """Static utility methods for search operations."""
    
    @staticmethod
    def attach_transactions(projects: List[Dict], transactions: Dict):
        """Attach transaction data to projects."""
        for project in projects:
            pid = project.get('project_id') or project.get('project_dwid')
            project['transactions'] = transactions.get(pid, [])
    
    @staticmethod
    def attach_listings(projects: List[Dict], listings: Dict):
        """Attach listing data to projects."""
        for project in projects:
            pid = project.get('project_id') or project.get('project_dwid')
            project['listings'] = listings.get(pid, [])
    
    @staticmethod
    def calculate_stats(project: Dict) -> Dict:
        """Calculate statistics from transactions and listings."""
        stats = {}
        
        # Transaction stats
        transactions = project.get('transactions', [])
        if transactions:
            prices = [t['transaction_price'] for t in transactions if t.get('transaction_price')]
            psf_prices = [t['price_psf'] for t in transactions if t.get('price_psf')]
            
            if prices:
                stats['transaction_count'] = len(transactions)
                stats['avg_transaction_price'] = sum(prices) / len(prices)
                stats['min_transaction_price'] = min(prices)
                stats['max_transaction_price'] = max(prices)
                
                # PSF statistics
                if psf_prices:
                    stats['avg_price_psf'] = sum(psf_prices) / len(psf_prices)
                    stats['min_price_psf'] = min(psf_prices)
                    stats['max_price_psf'] = max(psf_prices)
                
                # Price trend (compare first half vs second half - sorted by date desc)
                if len(prices) >= 4:
                    mid = len(prices) // 2
                    recent_avg = sum(prices[:mid]) / mid
                    older_avg = sum(prices[mid:]) / (len(prices) - mid)
                    stats['price_trend'] = ((recent_avg - older_avg) / older_avg * 100) if older_avg > 0 else 0
                
                # Category breakdown
                private_txns = [t for t in transactions if t.get('transaction_category') == 'private']
                commercial_txns = [t for t in transactions if t.get('transaction_category') == 'commercial']
                stats['private_transaction_count'] = len(private_txns)
                stats['commercial_transaction_count'] = len(commercial_txns)
        
        # Listing stats
        listings = project.get('listings', [])
        if listings:
            prices = [l['activity_price'] for l in listings if l.get('activity_price')]
            psf_prices = [l['activity_psf'] for l in listings if l.get('activity_psf')]
            
            if prices:
                stats['listing_count'] = len(listings)
                stats['avg_listing_price'] = sum(prices) / len(prices)
                stats['min_listing_price'] = min(prices)
                stats['max_listing_price'] = max(prices)
                
                # PSF statistics
                if psf_prices:
                    stats['avg_listing_psf'] = sum(psf_prices) / len(psf_prices)
                
                # Listing type breakdown
                sale_listings = [l for l in listings if l.get('activity_type') == 'sale']
                rent_listings = [l for l in listings if l.get('activity_type') == 'rent']
                stats['sale_listing_count'] = len(sale_listings)
                stats['rent_listing_count'] = len(rent_listings)
                
                # Days on market
                days_on_market = [l['days_on_market'] for l in listings if l.get('days_on_market')]
                if days_on_market:
                    stats['avg_days_on_market'] = sum(days_on_market) / len(days_on_market)
        
        # POI stats
        pois = project.get('pois', [])
        if pois:
            stats['poi_count'] = len(pois)
            
            # Group by POI type
            poi_types = {}
            for poi in pois:
                meta = poi.get('metadata', {})
                poi_type = meta.get('poi_type', 'Unknown')
                if poi_type not in poi_types:
                    poi_types[poi_type] = []
                poi_types[poi_type].append(meta)
            
            stats['poi_types'] = poi_types
            stats['poi_type_count'] = len(poi_types)
            
            # Nearest MRT (if available)
            mrt_pois = [p for p in pois if p.get('metadata', {}).get('poi_type') in ['MRT', 'LRT']]
            if mrt_pois:
                nearest_mrt = min(mrt_pois, key=lambda x: x.get('metadata', {}).get('distance_to_poi_m', float('inf')))
                stats['nearest_mrt'] = nearest_mrt.get('metadata', {}).get('location_poi_display_text')
                stats['nearest_mrt_distance_m'] = nearest_mrt.get('metadata', {}).get('distance_to_poi_m')
                stats['nearest_mrt_time_min'] = nearest_mrt.get('metadata', {}).get('time_to_poi_min')
        
        return stats
    
    @staticmethod
    def is_broad_search(query: str) -> bool:
        """
        Detect if query is a broad search (e.g., "all HDBs", "show me condos").
        
        Returns True if query wants comprehensive results, not specific projects.
        """
        query_lower = query.lower()
        
        # Broad search patterns
        broad_patterns = [
            r'\b(all|any|show|list|find)\s+(me\s+)?(hdb|condo|landed|apartment|commercial|properties)',
            r'\b(hdb|condo|landed|apartment|commercial)s?\s+(in\s+singapore|available)',
            r'\bwhat\s+(hdb|condo|landed|apartment|commercial)',
        ]
        
        for pattern in broad_patterns:
            if re.search(pattern, query_lower):
                return True
        
        # Check if query is very short and generic
        if len(query.split()) <= 3 and any(word in query_lower for word in ['hdb', 'condo', 'landed', 'apartment']):
            # Don't treat specific project names as broad
            if not re.search(r'\b(blk|block|avenue|road|street|drive)\b', query_lower):
                return True
        
        return False
    
    @staticmethod
    def matches_property_type(project: Dict, property_type: str) -> bool:
        """
        Check if project matches the specified property type.
        
        Args:
            project: Project dict with metadata
            property_type: Type filter (hdb, condo, landed, commercial, apartment, shophouse)
        
        Returns:
            True if project matches the type
        """
        # Get metadata
        metadata = project.get('metadata', {})
        if isinstance(metadata, str):
            try:
                metadata = json.loads(metadata)
            except:
                metadata = {}
        
        # Get text_content for fallback matching
        text_content = project.get('text_content', '').lower()
        
        # Check metadata type field
        project_type = metadata.get('type', '').lower()
        
        # Match property types
        if property_type == 'hdb':
            # Match HDB but EXCLUDE commercial properties
            has_hdb = 'hdb' in project_type or 'hdb' in text_content
            is_commercial = 'commercial' in project_type or 'commercial' in text_content
            return has_hdb and not is_commercial
        elif property_type == 'shophouse':
            # Match shophouse specifically
            return 'shophouse' in project_type or 'shop house' in text_content or 'shop-house' in text_content
        elif property_type == 'condo':
            # Match condo/condominium but exclude commercial
            has_condo = 'condo' in project_type or 'condominium' in text_content
            is_commercial = 'commercial' in project_type or 'commercial' in text_content
            return has_condo and not is_commercial
        elif property_type == 'landed':
            # Match landed properties (including GCB)
            return ('landed' in project_type or 
                    any(word in text_content for word in ['terrace', 'bungalow', 'detached', 'gcb', 'good class']))
        elif property_type == 'commercial':
            # Match commercial properties (office, retail, industrial)
            return ('commercial' in project_type or 'commercial' in text_content or 
                    'office' in text_content or 'retail' in text_content or 'industrial' in text_content)
        elif property_type == 'apartment':
            # Match apartment but exclude commercial
            has_apt = 'apartment' in project_type or 'apartment' in text_content or 'apt' in project_type
            is_commercial = 'commercial' in project_type or 'commercial' in text_content
            return has_apt and not is_commercial
        
        return True  # No filter if type not recognized
    
    @staticmethod
    def parse_metadata(metadata) -> Dict:
        """Parse metadata (handles string or dict)."""
        if isinstance(metadata, str):
            try:
                return json.loads(metadata)
            except:
                return {}
        return metadata if isinstance(metadata, dict) else {}
