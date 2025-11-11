"""
Hybrid Search: Combines vector search with SQL queries
Optimized for large transaction/listing datasets with AI-powered comparison
"""
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
import time
import re
import json
from .search import VectorSearch
from .database import DBConnectionPool
from .query_analyzer import QueryAnalyzer
from .data_fetcher import DataFetcher
from .search_helpers import SearchHelpers
from .logger import get_logger

logger = get_logger()


class HybridSearch:
    """
    Combines semantic vector search with structured SQL queries.
    Perfect for handling millions of transactions/listings efficiently.
    Uses AI to intelligently parse complex comparison queries.
    """
    
    def __init__(self):
        self.vector_search = VectorSearch()
        self.db = DBConnectionPool()
        self.query_analyzer = QueryAnalyzer()
        self.query_debug = []  # Store debug info for each query step
        self.data_fetcher = DataFetcher(self.db, self.query_analyzer, self.query_debug)
        self.helpers = SearchHelpers()
        # Initialize AI parser once (reuse across queries)
        from .query_parser import AIQueryParser
        self.ai_parser = AIQueryParser(aws_region='ap-southeast-1')
        logger.info("Hybrid search initialized with AI-powered query parsing")
    
    # REMOVED: _classify_entity() method (170 lines of dead code)
    # This old classification logic was causing false positives and is no longer used.
    # AI parser now handles all entity classification.
    
    def _classify_entity_REMOVED(self, entity: str, entity_lower: str) -> tuple:
        """
        Classify entity as: district, street, area, location, or project name.
        
        Returns:
            (entity_type, filter_type) where:
            - entity_type: 'district', 'street', 'area', 'location', 'project'
            - filter_type: 'district', 'location', 'none' (for filtering strategy)
        """
        # 1. DISTRICT: D01-D28 or District 01-28 or D1-D9
        # Handle D1, D01, d1, d01, District 1, District 01, etc.
        if entity_lower.startswith('d') and len(entity_lower) in [2, 3, 4] and entity_lower[1:].isdigit():
            # D1, D01, D001 all valid
            district_num = int(entity_lower[1:])
            if 1 <= district_num <= 28:
                return ('district', 'district')
        if 'district' in entity_lower and any(char.isdigit() for char in entity):
            # "District 1", "District 01", etc.
            match = re.search(r'(\d{1,2})', entity_lower)
            if match:
                district_num = int(match.group(1))
                if 1 <= district_num <= 28:
                    return ('district', 'district')
        
        # 2. STREET: Contains street indicators
        street_keywords = ['street', 'st ', ' st', 'road', 'rd ', ' rd', 'avenue', 'ave ', ' ave', 
                          'drive', 'dr ', ' dr', 'lane', 'crescent', 'walk', 'close', 'terrace',
                          'blk ', 'block ', '#']
        is_street = any(keyword in entity_lower for keyword in street_keywords)
        if is_street:
            return ('street', 'none')  # Streets are project-specific, use full text search
        
        # 3. PROJECT NAME: Strong indicators
        # Project prefixes
        project_prefixes = ['the ', 'le ', 'la ', 'les ', 'one ']  # One Pearl Bank, One Raffles Place
        has_project_prefix = any(entity_lower.startswith(prefix) for prefix in project_prefixes)
        
        # Project suffixes
        project_suffixes = [
            'residences', 'residence', 'suites', 'suite', 'towers', 'tower', 
            'park', 'gardens', 'garden', 'view', 'heights', 'place', 
            'court', 'cove', 'bay', 'shore', 'coast', 'edge', 'point',
            'one', 'two', 'three', 'duo', 'trio',  # Marina One, Duo Residences, One Pearl Bank
            'mansion', 'estate', 'villas', 'villa', 'lodge',
            'loft', 'lofts', 'studio', 'studios',
            'green', 'hill', 'valley', 'ridge', 'peak', 'summit',
            'square', 'plaza', 'centre', 'center', 'hub',
            'quay', 'wharf', 'pier', 'berth', 'marina',
            'bank'  # One Pearl Bank, Pearl Bank Apartments
        ]
        has_project_suffix = any(entity_lower.endswith(suffix) for suffix in project_suffixes)
        
        # Project patterns
        has_at_symbol = '@' in entity
        has_numbers = any(char.isdigit() for char in entity) and not entity_lower.startswith('d')
        has_multiple_words = len(entity.split()) >= 3
        
        # Capitalization pattern (e.g., "Marina Bay Residences" - multiple capitals)
        capital_count = sum(1 for c in entity if c.isupper())
        has_project_caps = capital_count >= 2
        
        # Strong project indicators
        if has_project_prefix or has_at_symbol or (has_numbers and not is_street):
            return ('project', 'none')
        
        # Medium project indicators (need at least 2)
        project_score = sum([
            has_project_suffix,
            has_multiple_words,
            has_project_caps,
            capital_count >= 3
        ])
        
        if project_score >= 2:
            return ('project', 'none')
        
        # Single strong indicator is enough
        if has_project_suffix and (has_multiple_words or has_project_caps):
            return ('project', 'none')
        
        # 4. AREA: Known Singapore areas (from database - 346 locations)
        # Extracted from ai_app.project_embeddings metadata->>'location'
        singapore_areas = [
            'admiralty', 'alexandra hill', 'alexandra north', 'aljunied', 'anak bukit',
            'anchorvale', 'ang mo kio', 'ang mo kio town centre', 'anson', 'balestier',
            'bangkit', 'bayfront subzone', 'bayshore', 'bedok', 'bedok north',
            'bedok reservoir', 'bedok south', 'bencoolen', 'bendemeer', 'benoi sector',
            'bidadari', 'bishan', 'bishan east', 'boat quay', 'boon keng',
            'boon lay', 'boon lay place', 'boon teck', 'boulevard', 'braddell',
            'bras basah', 'brickland', 'brickworks', 'bugis', 'bukit batok',
            'bukit batok central', 'bukit batok east', 'bukit batok south', 'bukit batok west', 'bukit ho swee',
            'bukit merah', 'bukit panjang', 'bukit timah', 'cairnhill', 'cecil',
            'central subzone', 'changi', 'changi airport', 'changi point', 'changi west',
            'chatsworth', 'cheng san', 'chin bee', 'china square', 'chinatown',
            'choa chu kang', 'choa chu kang central', 'choa chu kang north', 'chong boon', 'city hall',
            'city terminals', 'clarke quay', 'clementi', 'clementi central', 'clementi north',
            'clementi west', 'clementi woods', 'clifford pier', 'commonwealth', 'compassvale',
            'coronation road', 'crawford', 'dairy farm', 'defu industrial park', 'depot road',
            'dhoby ghaut', 'dover', 'downtown core', 'dunearn', 'everton park',
            'faber', 'fajar', 'farrer court', 'farrer park', 'fernvale',
            'flora drive', 'fort canning', 'frankel', 'gali batu', 'garden',
            'geylang', 'geylang bahru', 'geylang east', 'ghim moh', 'gombak',
            'goodwood park', 'greenwood park', 'guilin', 'gul basin', 'gul circle',
            'henderson hill', 'hillcrest', 'hillview', 'holland drive', 'holland road',
            'hong kah', 'hong kah north', 'hougang', 'hougang central', 'hougang east',
            'hougang west', 'institution hill', 'international business park', 'istana negara', 'jelebu',
            'joo koon', 'joo seng', 'jurong east', 'jurong gateway', 'jurong island and bukom',
            'jurong port', 'jurong river', 'jurong west', 'jurong west central', 'kaki bukit',
            'kallang', 'kallang bahru', 'kallang way', 'kampong bugis', 'kampong glam',
            'kampong java', 'kampong tiong bahru', 'kampong ubi', 'kangkar', 'katong',
            'keat hong', 'kebun bahru', 'kembangan', 'kent ridge', 'khatib',
            'kian teck', 'kim keat', 'kovan', 'kranji', 'lakeside (leisure)',
            'lavender', 'leedon park', 'leonie hill', 'lim chu kang', 'little india',
            'liu fang', 'lorong 8 toa payoh', 'lorong ah soo', 'lorong chuan', 'lower seletar',
            'loyang east', 'loyang west', 'mackenzie', 'macpherson', 'malcolm',
            'mandai', 'mandai estate', 'margaret drive', 'marina centre', 'marina south',
            'marine parade', 'maritime square', 'marymount', 'matilda', 'maxwell',
            'mei chin', 'midview', "monk's hill", 'moulmein', 'mount emily',
            'mount pleasant', 'mountbatten', 'murai', 'museum', 'nassim',
            'nature reserve', 'nee soon', 'newton', 'newton circus', 'nicoll',
            'north coast', 'northland', 'northshore', 'novena', 'one north',
            'one tree hill', 'orange grove', 'orchard', 'outram', 'oxley',
            'pandan', 'pang sua', 'park', 'pasir panjang 1', 'pasir panjang 2',
            'pasir ris', 'pasir ris central', 'pasir ris drive', 'pasir ris park', 'pasir ris west',
            'paterson', 'paya lebar', 'paya lebar east', 'paya lebar north', 'paya lebar west',
            "pearl's hill", 'pei chun', 'peng siang', 'penjuru crescent', "people's park",
            'phillip', 'pioneer', 'pioneer sector', 'plantation', 'port',
            'potong pasir', 'pulau punggol timor', 'punggol', 'punggol field', 'punggol town centre',
            'queenstown', 'queensway', 'raffles place', 'redhill', 'reservoir view',
            'ridout', 'river valley', 'rivervale', 'robertson quay', 'rochor',
            'samulun', 'saujana', 'selegie', 'seletar', 'seletar aerospace park',
            'seletar hills', 'sembawang', 'sembawang central', 'sembawang east', 'sembawang hills',
            'sembawang north', 'sembawang springs', 'sembawang straits', 'sengkang', 'sengkang town centre',
            'sengkang west', 'senja', 'sennett', 'senoko north', 'senoko south',
            'senoko west', 'sentosa', 'serangoon', 'serangoon central', 'serangoon garden',
            'serangoon north', 'serangoon north industrial estate', 'shangrila', 'shipyard', 'siglap',
            'simei', 'singapore polytechnic', 'singapore river', 'somerset', 'southern islands',
            'springleaf', 'sungei kadut', 'sungei road', 'sunset way', 'swiss club',
            'tagore', 'tai seng', 'taman jurong', 'tampines', 'tampines east',
            'tampines north', 'tampines west', 'tanglin', 'tanglin halt', 'tanjong pagar',
            'tanjong rhu', 'teban gardens', 'teck whye', 'telok blangah drive', 'telok blangah rise',
            'telok blangah way', 'tengah', 'the wharves', 'tiong bahru', 'tiong bahru station',
            'toa payoh', 'toa payoh central', 'toa payoh west', 'toh guan', 'toh tuck',
            'townsville', 'trafalgar', 'tuas', 'tuas bay', 'tuas north',
            'tuas promenade', 'tuas view', 'tuas view extension', 'tukang', 'turf club',
            'tyersall', 'ulu pandan', 'upper paya lebar', 'upper thomson', 'victoria',
            'waterway east', 'wenya', 'west coast', 'western islands', 'western water catchment',
            'woodgrove', 'woodlands', 'woodlands east', 'woodlands regional centre', 'woodlands south',
            'woodlands west', 'woodleigh', 'xilin', 'yew tee', 'yio chu kang',
            'yio chu kang east', 'yio chu kang west', 'yishun', 'yishun central', 'yishun east',
            'yishun south', 'yishun west', 'yuhua east', 'yuhua west', 'yunnan'
        ]
        
        # Check if entity matches known area
        for area in singapore_areas:
            if area in entity_lower or entity_lower in area:
                return ('area', 'location')
        
        # 5. DEFAULT: Location (generic)
        # If it's a single word or two words without project indicators
        if len(entity.split()) <= 2 and not has_project_suffix:
            return ('location', 'location')
        
        # If we're still unsure but it has project-like characteristics, treat as project
        if has_project_suffix or has_multiple_words:
            return ('project', 'none')
        
        # Final fallback: location
        return ('location', 'location')
    
    def _search_multiple_entities(
        self, 
        entities: List[str], 
        property_type: str, 
        top_k_per_entity: int, 
        threshold: float,
        is_commercial_explicit: bool = False,
        entity_type_map: dict = None
    ) -> tuple:
        """
        Perform separate searches for multiple entities (locations/districts).
        
        Returns:
            (projects, entity_counts, vector_time)
        """
        start_time = time.time()
        all_projects = []
        entity_counts = []
        
        # Ignore generic "property" - it's too broad
        if property_type == 'property':
            property_type = None
        
        property_type_str = f"{property_type} " if property_type else ""
        
        for i, entity in enumerate(entities, 1):
            # Use AI's classification if available, otherwise use simple heuristics
            if entity_type_map and entity in entity_type_map:
                # TRUST THE AI! It already classified this entity
                entity_type = entity_type_map[entity]
                logger.info(f"   Entity '{entity}' classified by AI as: {entity_type}")
            else:
                # Fallback: simple classification
                entity_lower = entity.lower()
                
                # Check if it's a district (D01-D28 format)
                is_district = (
                    entity_lower.startswith('d') and 
                    len(entity_lower) in [2, 3] and 
                    entity_lower[1:].isdigit()
                )
                
                # Check if it's a project name (has "the", "@", numbers, or multi-word)
                is_project = (
                    'the ' in entity_lower or 
                    '@' in entity or 
                    (any(char.isdigit() for char in entity) and not is_district) or
                    len(entity.split()) >= 3
                )
                
                # Determine entity type
                if is_district:
                    entity_type = 'district'
                elif is_project:
                    entity_type = 'project'
                else:
                    entity_type = 'location'
                
                logger.info(f"   Entity '{entity}' classified by heuristic as: {entity_type}")
            
            # Determine filter type based on entity type
            if entity_type == 'district':
                filter_type = 'district'
            elif entity_type == 'project':
                filter_type = 'none'  # No location filter for projects
            else:  # location
                filter_type = 'location'
            
            # Build search query and apply appropriate filter
            search_query = f"{property_type_str}{entity}"
            
            if filter_type == 'district':
                # District search (D01-D28)
                # Normalize district format: D1 -> D01, d15 -> D15 (NO REGEX)
                num_str = ''.join(c for c in entity_lower if c.isdigit())
                if num_str:
                    district_num = int(num_str)
                    normalized_district = f'D{district_num:02d}'  # D01, D02, ..., D28
                else:
                    normalized_district = entity.upper()
                
                logger.info(f"   Search {i}/{len(entities)}: '{search_query}' (DISTRICT filter: {normalized_district})")
                entity_projects = self.vector_search.search(
                    search_query, 
                    top_k_per_entity, 
                    threshold,
                    district=normalized_district,
                    property_type=property_type if property_type else None,
                    metadata_filters={'is_commercial_explicit': is_commercial_explicit}
                )
            elif filter_type == 'location':
                # Location/Area search (Yishun, Tampines, etc.)
                logger.info(f"   Search {i}/{len(entities)}: '{search_query}' (LOCATION filter)")
                entity_projects = self.vector_search.search(
                    search_query, 
                    top_k_per_entity, 
                    threshold,
                    location=entity,
                    property_type=property_type if property_type else None,
                    metadata_filters={'is_commercial_explicit': is_commercial_explicit}
                )
            else:  # filter_type == 'none'
                # Project name or street (no location filter, pure vector search)
                logger.info(f"   Search {i}/{len(entities)}: '{search_query}' ({entity_type.upper()}, no filter - full text search)")
                entity_projects = self.vector_search.search(
                    search_query, 
                    top_k_per_entity, 
                    threshold,
                    property_type=property_type if property_type else None,
                    metadata_filters={'is_commercial_explicit': is_commercial_explicit}
                )
            
            all_projects.extend(entity_projects)
            entity_counts.append(len(entity_projects))
            logger.info(f"   Found {len(entity_projects)} projects for {entity}")
        
        # Combine unique projects (remove duplicates) - FIXED: use project_dwid
        seen_ids = set()
        projects = []
        for p in all_projects:
            pid = p.get('project_dwid') or p.get('project_id')  # Support both for compatibility
            if pid and pid not in seen_ids:
                seen_ids.add(pid)
                projects.append(p)
        
        vector_time = time.time() - start_time
        return projects, entity_counts, vector_time
    
    def search(
        self,
        query: str, 
        top_k: int = 5, 
        threshold: float = 0.3,
        include_transactions: bool = True,
        include_listings: bool = True,
        transaction_limit: int = 50,
        months_back: int = 24
    ) -> Dict:
        """
        Hybrid search combining vector and SQL queries.
        
        Args:
            query: Search query
            top_k: Number of projects to find
            threshold: Vector search similarity threshold
            include_transactions: Fetch transaction data
            include_listings: Fetch listing data
            transaction_limit: Max transactions per project
            months_back: How far back to fetch transactions
            
        Returns:
            Dictionary with projects and their associated data
        """
        try:
            # Clear previous debug info
            self.query_debug.clear()
            
            # Analyze query for business rules
            query_params = self.query_analyzer.analyze(query)
            
            # Adjust parameters for analytical queries
            original_top_k = top_k
            if query_params.get('is_analytical'):
                logger.info(f"Analytical query detected: '{query}' - increasing data scope")
                top_k = min(top_k * 4, 20)  # 5 -> 20 projects
                threshold = max(threshold - 0.1, 0.2)
                logger.info(f"   Adjusted: top_k={original_top_k}->{top_k}, threshold={threshold}")
            
            logger.info(f"Hybrid search: '{query}' | Type: {query_params.get('query_type')} | Activity: {query_params.get('activity_type', 'None')}")
            
            # Step 1: Search for projects
            projects = []
            vector_time = 0
            vector_search_query = query
            
            # ========================================
            # PRIORITY 1: AI-Powered Query Parsing (ALL QUERIES)
            # ========================================
            # Use AI for better accuracy on all queries (except very simple ones)
            use_ai = self.ai_parser.should_use_ai_parsing(query)
            
            if use_ai and not projects:
                logger.info(f"🤖 Using AI parsing for better accuracy")
                try:
                    parsed = self.ai_parser.parse_query(query)
                    logger.info(f"   AI parsed type: {parsed.get('query_type')}")
                    
                    # Extract and normalize entities
                    # AI parser returns: entities (project names), locations (areas), districts (D01-D28)
                    project_entities = parsed.get('entities', [])  # PROJECT NAMES (e.g., "Queens Peak")
                    locations = parsed.get('locations', [])         # LOCATIONS (e.g., "Yishun", "Orchard")
                    districts = parsed.get('districts', [])         # DISTRICTS (e.g., "D10", "D03")
                    
                    if locations:
                        locations = self.ai_parser.normalize_locations(locations)
                        locations = [loc for loc in locations if loc and len(loc) > 1]
                    if districts:
                        districts = self.ai_parser.normalize_districts(districts)
                        # Support both D1-D9 (2 chars after normalization) and D01-D28 (3 chars)
                        districts = [d for d in districts if d and len(d) in [2, 3]]
                    
                    # Merge with query_params if AI missed anything
                    if not districts and query_params.get('district'):
                        districts = [query_params['district']]
                    
                    # USE AI PARSER'S ACTIVITY TYPE (rent/sale/listing)
                    if parsed.get('activity_type'):
                        query_params['activity_type'] = parsed['activity_type']
                        logger.info(f"   ✓ AI extracted activity_type: {parsed['activity_type']}")
                    
                    # Combine all entities: project names + locations + districts (max 5)
                    entities = list(set(project_entities + locations + districts))[:5]
                    
                    # Create entity type map (so we know what each entity is)
                    entity_type_map = {}
                    for entity in project_entities:
                        entity_type_map[entity] = 'project'
                    for entity in locations:
                        entity_type_map[entity] = 'location'
                    for entity in districts:
                        entity_type_map[entity] = 'district'
                    
                    # Log what we extracted
                    if project_entities:
                        logger.info(f"   ✓ AI extracted project entities: {project_entities}")
                    if locations:
                        logger.info(f"   ✓ AI extracted locations: {locations}")
                    if districts:
                        logger.info(f"   ✓ AI extracted districts: {districts}")
                    
                    # Execute multi-entity search if multiple entities
                    # ALWAYS use separate searches for comparisons to ensure each entity gets proper data
                    if len(entities) >= 2:
                        logger.info(f"✓ Multi-entity comparison detected: {len(entities)} entities")
                        logger.info(f"   Strategy: SEPARATE SEARCHES (ensures data for each entity)")
                        logger.info(f"   Entities: {', '.join(entities)}")
                        
                        # Get property type from AI or query params (handle None safely)
                        property_type = parsed.get('property_type') or query_params.get('property_type', '')
                        if property_type:
                            property_type = property_type.lower()
                        # Ignore generic "property" - it's too broad and filters out everything
                        if property_type == 'property':
                            property_type = None
                        
                        # Calculate top_k per entity to ensure fair comparison
                        # Each entity gets its own search with dedicated results
                        top_k_per_entity = max(top_k // len(entities), 3)
                        
                        logger.info(f"   Allocating {top_k_per_entity} results per entity (total budget: {top_k})")
                        logger.info(f"   🔍 Performing {len(entities)} separate searches...")
                        
                        # Get commercial/industrial flag
                        is_commercial_explicit = query_params.get('is_commercial_explicit', False)
                        
                        # Perform SEPARATE searches for each entity
                        # This ensures EVERY entity gets relevant data, not just the most similar one
                        projects, entity_counts, vector_time = self._search_multiple_entities(
                            entities, property_type, top_k_per_entity, threshold, is_commercial_explicit, entity_type_map
                        )
                        
                        # Log detailed results per entity
                        logger.info(f"   📊 Results per entity:")
                        for entity, count in zip(entities, entity_counts):
                            logger.info(f"      • {entity}: {count} projects")
                        
                        counts_str = ' + '.join([f"{count} in {entity}" for count, entity in zip(entity_counts, entities)])
                        logger.info(f"   ✅ Combined: {len(projects)} unique projects ({counts_str})")
                        
                        # Add debug entry with filter details (use AI classification)
                        filter_info = []
                        for entity in entities:
                            entity_type = entity_type_map.get(entity, 'project')
                            if entity_type == 'district':
                                filter_info.append(f"{entity}: District Filter (metadata->>'location' LIKE '{entity.upper()} •%')")
                            elif entity_type == 'project':
                                filter_info.append(f"{entity}: Project Name (semantic search, no filter)")
                            else:  # location
                                filter_info.append(f"{entity}: Location Filter (metadata->>'location' LIKE '%{entity}%')")
                        
                        self.query_debug.append({
                            'step': 1,
                            'name': f'AI Multi-Entity Search ({len(entities)} entities)',
                            'description': f'Separate searches for: {", ".join(entities)}',
                            'time': vector_time,
                            'results': len(projects),
                            'query_type': f'AI-Powered {len(entities)}-Way Search',
                            'note': counts_str,
                            'filters': filter_info,
                            'property_type': property_type if property_type and property_type != 'property' else None
                        })
                    
                    # Single entity - use AI classification to determine search strategy
                    elif len(entities) == 1:
                        entity = entities[0]
                        logger.info(f"✓ Single entity search: {entity}")
                        
                        # Get entity type from AI's classification
                        entity_type = entity_type_map.get(entity, 'project')  # Default to project
                        logger.info(f"   AI classified '{entity}' as: {entity_type}")
                        
                        # Build enhanced search query with entity
                        property_type = parsed.get('property_type') or query_params.get('property_type', '')
                        if property_type:
                            property_type = property_type.lower()
                        if property_type and property_type != 'property':
                            vector_search_query = f"{property_type} {entity}"
                        else:
                            vector_search_query = entity
                        
                        logger.info(f"   Enhanced search query: '{vector_search_query}'")
                        
                        # Perform vector search with enhanced query AND metadata filters
                        start_time = time.time()
                        
                        # Get commercial/industrial flag
                        is_commercial_explicit = query_params.get('is_commercial_explicit', False)
                        
                        # Apply appropriate filter based on AI's entity type
                        if entity_type == 'district':
                            logger.info(f"   Applying district filter: {entity}")
                            results = self.vector_search.search(
                                vector_search_query, 
                                top_k, 
                                threshold,
                                district=entity,
                                property_type=property_type if property_type != 'property' else None,
                                metadata_filters={'is_commercial_explicit': is_commercial_explicit}
                            )
                            filter_type = f"District Filter: metadata->>'location' LIKE '{entity.upper()} •%'"
                        elif entity_type == 'project':
                            logger.info(f"   Project name search (no location filter): {entity}")
                            results = self.vector_search.search(
                                vector_search_query, 
                                top_k, 
                                threshold,
                                property_type=property_type if property_type != 'property' else None,
                                metadata_filters={'is_commercial_explicit': is_commercial_explicit}
                            )
                            filter_type = "Semantic Search (no filter)"
                        else:  # location
                            logger.info(f"   Applying location filter: {entity}")
                            results = self.vector_search.search(
                                vector_search_query, 
                                top_k, 
                                threshold,
                                location=entity,
                                property_type=property_type if property_type != 'property' else None,
                                metadata_filters={'is_commercial_explicit': is_commercial_explicit}
                            )
                            filter_type = f"Location Filter: metadata->>'location' LIKE '%{entity}%'"
                        
                        vector_time = time.time() - start_time
                        
                        for r in results:
                            meta = r.get('metadata', {})
                            if isinstance(meta, str):
                                meta = json.loads(meta)
                            projects.append({
                                'project_dwid': r['project_dwid'],
                                'text_content': r.get('text_content'),
                                'similarity': r.get('similarity', 0),
                                'metadata': meta,
                                'created_at': r.get('created_at')
                            })
                        
                        logger.info(f"   Found {len(projects)} projects for {entity}")
                        
                        self.query_debug.append({
                            'step': 1,
                            'name': f'AI Single-Entity Search',
                            'description': f'Vector search for: {entity}',
                            'time': vector_time,
                            'results': len(projects),
                            'query_type': 'AI-Powered Single Search',
                            'filter_type': filter_type,
                            'property_type': property_type if property_type and property_type != 'property' else None,
                            'enhanced_query': vector_search_query
                        })
                    else:
                        logger.info(f"   No entities extracted, falling through to standard search")
                
                except Exception as e:
                    logger.error(f"AI parsing failed: {e}")
                    # Fall through to simple search
            
            # ========================================
            # PRIORITY 2: HDB Block Search
            # ========================================
            if not projects:
                hdb_block_pattern = r'\b(?:blk|block)\s+(\d+[a-zA-Z]?)\b'
                hdb_match = re.search(hdb_block_pattern, query.lower())
                
                if hdb_match:
                    block_number = hdb_match.group(1)
                    logger.info(f"HDB block detected: BLK {block_number}")
                    
                    start_time = time.time()
                    sql = """
                        SELECT project_dwid, text_content, 1.0 as similarity, metadata, created_at
                        FROM ai_app.project_embeddings
                        WHERE LOWER(text_content) LIKE $1
                        LIMIT $2
                    """
                    results = self.db.execute_query(sql, [f'%blk {block_number}%', top_k])
                    
                    for r in results:
                        meta = r.get('metadata', {})
                        if isinstance(meta, str):
                            meta = json.loads(meta)
                        projects.append({
                            'project_dwid': r['project_dwid'],
                            'text_content': r.get('text_content'),
                            'similarity': 1.0,
                            'metadata': meta,
                            'created_at': r.get('created_at')
                        })
                    
                    vector_time = time.time() - start_time
                    logger.info(f"Found {len(projects)} HDB blocks")
                    
                    self.query_debug.append({
                        'step': 1,
                        'name': 'HDB Block Search',
                        'description': f'Text search for HDB block {block_number}',
                        'time': vector_time,
                        'results': len(projects),
                        'query_type': 'SQL (text match)',
                        'note': f'Pattern: "blk {block_number}"'
                    })
            
            # ========================================
            # PRIORITY 3: Location-Based Search
            # ========================================
            if not projects and query_params.get('is_location_search'):
                location_name = query_params.get('location_name')
                property_type = query_params.get('property_type')
                
                logger.info(f"Location search: {property_type or 'all'} in '{location_name}'")
                
                location_query = f"Location {location_name}"
                if property_type:
                    location_query = f"{property_type} in {location_name}"
                
                start_time = time.time()
                search_limit = top_k * 5 if property_type else top_k
                all_projects = self.vector_search.search(location_query, search_limit, threshold=0.15)
                
                if property_type and all_projects:
                    original_count = len(all_projects)
                    projects = [p for p in all_projects if self.helpers.matches_property_type(p, property_type)]
                    projects = projects[:top_k]
                else:
                    projects = all_projects
                
                vector_time = time.time() - start_time
                logger.info(f"Found {len(projects)} projects")
                
                self.query_debug.append({
                    'step': 1,
                    'name': 'Location Search',
                    'description': f'Vector search for {property_type or "properties"} in {location_name}',
                    'time': vector_time,
                    'results': len(projects),
                    'query_type': 'Vector Similarity (pgvector)',
                    'note': f'Searched: "{location_query}"'
                })
            
            # ========================================
            # PRIORITY 4: DEFAULT TO PROJECT SEARCH (No Complex Classification)
            # ========================================
            if not projects:
                logger.info(f"🎯 DEFAULT: Treating as PROJECT NAME (pure vector search)")
                logger.info(f"   Query: '{query}'")
                
                start_time = time.time()
                
                # ALWAYS do pure vector search (no filters)
                # Let the vector embeddings find the right match
                projects = self.vector_search.search(
                    query, 
                    top_k, 
                    threshold,
                    property_type=query_params.get('property_type')
                )
                search_note = 'Project name - pure vector search (no filters)'
                
                vector_time = time.time() - start_time
                
                # FILTER: For simple queries, if top match has good similarity (>0.5), return only that one
                # This prevents mixing data from similar projects (e.g., "One Pearl Bank" vs "Pearl Bank Apartments")
                # Lowered from 0.7 to 0.5 because project name embeddings have lower similarity scores
                if projects and not query_params.get('is_analytical'):
                    top_similarity = projects[0].get('similarity', 0)
                    if top_similarity > 0.5 and len(projects) > 1:
                        logger.info(f"   🎯 Good similarity match ({top_similarity:.3f}) - returning only top result")
                        logger.info(f"   Top match: {projects[0].get('text_content', '')[:100]}")
                        projects = [projects[0]]  # Keep only the best match
                
                logger.info(f"   Found {len(projects)} projects (project search)")
                
                self.query_debug.append({
                    'step': 1,
                    'name': 'Project Name Search',
                    'description': 'Pure vector search for project name (no filters)',
                    'time': vector_time,
                    'results': len(projects),
                    'query_type': 'Vector Similarity (pgvector)',
                    'note': search_note
                })
            
            # ========================================
            # Step 2: Fetch Transaction & Listing Data
            # ========================================
            if not projects:
                logger.warning(f"No projects found for query: '{query}'")
                return {
                    'projects': [],
                    'query_debug': self.query_debug
                }
            
            # Extract project IDs - FIXED: use project_dwid
            project_ids = [p.get('project_dwid') or p.get('project_id') for p in projects]
            logger.info(f"Found project IDs: {project_ids}")
            
            # Fetch transactions and listings in parallel
            parallel_start = time.time()
            
            with ThreadPoolExecutor(max_workers=3) as executor:
                future_txn = None
                future_txn_sale = None
                future_listings = None
                
                # For yield queries, fetch BOTH rental and sale transactions
                if include_transactions and query_params.get('is_yield_query'):
                    logger.info(f"Yield query detected - fetching both rental and sale transactions")
                    # Fetch rental transactions
                    future_txn = executor.submit(
                        self.data_fetcher.get_transactions,
                        project_ids,
                        transaction_limit,
                        months_back,
                        True,  # include_commercial
                        query_params
                    )
                    # Fetch sale transactions
                    sale_params = query_params.copy()
                    sale_params['activity_type'] = 'sale'
                    future_txn_sale = executor.submit(
                        self.data_fetcher.get_transactions,
                        project_ids,
                        transaction_limit,
                        months_back,
                        True,  # include_commercial
                        sale_params
                    )
                elif include_transactions:
                    future_txn = executor.submit(
                        self.data_fetcher.get_transactions,
                        project_ids,
                        transaction_limit,
                        months_back,
                        True,  # include_commercial
                        query_params
                    )
                
                if include_listings:
                    future_listings = executor.submit(
                        self.data_fetcher.get_listings,
                        project_ids,
                        100,  # limit
                        query_params
                    )
                
                # Collect results
                try:
                    if future_txn:
                        transactions = future_txn.result()
                        self.helpers.attach_transactions(projects, transactions)
                    
                    # For yield queries, also attach sale transactions
                    if future_txn_sale:
                        sale_transactions = future_txn_sale.result()
                        # Attach sale transactions separately or merge with rental
                        # We'll store them as 'sale_transactions' for yield calculation
                        for project in projects:
                            project_id = project.get('project_dwid')
                            if project_id in sale_transactions:
                                project['sale_transactions'] = sale_transactions[project_id]
                    
                    if future_listings:
                        listings = future_listings.result()
                        self.helpers.attach_listings(projects, listings)
                
                except Exception as e:
                    logger.error(f"Parallel execution error: {e}")
            
            # Calculate statistics
            for project in projects:
                project['stats'] = self.helpers.calculate_stats(project)
            
            return {
                'projects': projects,
                'total_found': len(projects),
                'query': query,
                'enriched': {
                    'transactions': include_transactions,
                    'listings': include_listings
                },
                'query_debug': self.query_debug
            }
            
        except Exception as e:
            logger.error(f"Search error: {e}", exc_info=True)
            return {
                'projects': [],
                'error': str(e),
                'query_debug': self.query_debug
            }
    
    def search_by_project_ids(
        self,
        project_ids: List[str],
        include_transactions: bool = True,
        include_listings: bool = True,
        transaction_limit: int = 50,
        months_back: int = 24
    ) -> Dict:
        """
        Search using existing project IDs (for follow-up queries).
        Skips vector search and directly fetches data for given projects.
        
        Args:
            project_ids: List of project IDs to fetch data for
            include_transactions: Whether to fetch transaction data
            include_listings: Whether to fetch listing data
            transaction_limit: Max transactions per project
            months_back: Months of transaction history
            
        Returns:
            Dict with projects and metadata
        """
        try:
            logger.info(f"Fetching data for {len(project_ids)} projects (follow-up mode)")
            
            # Get project details
            projects = self.data_fetcher.get_projects_by_ids(project_ids)
            
            if not projects:
                logger.warning(f"No projects found for IDs: {project_ids}")
                return {'projects': [], 'total_found': 0}
            
            # Enrich with transactions and listings (parallel execution)
            with ThreadPoolExecutor(max_workers=2) as executor:
                futures = {}
                
                if include_transactions:
                    futures['transactions'] = executor.submit(
                        self.data_fetcher.get_transactions,
                        project_ids,
                        transaction_limit,
                        months_back,
                        True,
                        {}  # No query_params for follow-ups
                    )
                
                if include_listings:
                    futures['listings'] = executor.submit(
                        self.data_fetcher.get_listings,
                        project_ids,
                        100,
                        {}
                    )
                
                # Wait for results
                if 'transactions' in futures:
                    self.helpers.attach_transactions(projects, futures['transactions'].result())
                if 'listings' in futures:
                    self.helpers.attach_listings(projects, futures['listings'].result())
            
            # Calculate statistics
            for project in projects:
                project['stats'] = self.helpers.calculate_stats(project)
            
            return {
                'projects': projects,
                'total_found': len(projects),
                'enriched': {
                    'transactions': include_transactions,
                    'listings': include_listings
                },
                'query_debug': []
            }
            
        except Exception as e:
            logger.error(f"Search by project IDs error: {e}")
            return {'projects': [], 'total_found': 0, 'error': str(e)}
