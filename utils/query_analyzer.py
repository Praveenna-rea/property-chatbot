"""
Query Analyzer - Extract search parameters from natural language queries
Implements business rules for address, date, activity type, and construction status
"""
import re
import calendar
from typing import Dict, List, Optional
from .logger import get_logger

logger = get_logger()


class QueryAnalyzer:
    """
    Analyze user queries to extract structured search parameters.
    Implements business rules for real estate searches.
    """
    
    def __init__(self):
        # Activity type keywords
        self.rent_keywords = {'rent', 'rental', 'lease', 'tenancy', 'rented', 'leasing'}
        self.yield_keywords = {'yield', 'yields', 'roi', 'return on investment', 'rental yield'}
        
        # Month names (for date parsing)
        self.month_names = {
            'january': '01', 'jan': '01',
            'february': '02', 'feb': '02',
            'march': '03', 'mar': '03',
            'april': '04', 'apr': '04',
            'may': '05',
            'june': '06', 'jun': '06',
            'july': '07', 'jul': '07',
            'august': '08', 'aug': '08',
            'september': '09', 'sep': '09',
            'october': '10', 'oct': '10',
            'november': '11', 'nov': '11',
            'december': '12', 'dec': '12'
        }
        
        # Build month regex pattern dynamically
        month_pattern_str = '|'.join(self.month_names.keys())
        self.month_regex = f'({month_pattern_str})'
        
        # Quarter date ranges
        self.quarter_months = {
            1: ('01-01', '03-31'),
            2: ('04-01', '06-30'),
            3: ('07-01', '09-30'),
            4: ('10-01', '12-31')
        }
        
        # Excluded location words
        self.excluded_location_words = {
            'the', 'a', 'an', 'this', 'that', 'singapore',
            'hdb', 'condo', 'landed', 'apartment', 'commercial',
            'properties', 'property', 'detail', 'details'  # Exclude "in detail"
        }
        
        # Analytical query patterns
        self.analytical_patterns = {
            'ranking': r'\b(most|least|top|bottom|highest|lowest|best|worst|expensive|cheap|affordable)\b',
            'comparison': r'\b(compare|comparison|versus|vs|between)\b',
            'aggregate': r'\b(average|mean|median|total|all|every|across)\b',
            'plural_areas': r'\b(areas|districts|regions|towns|estates|neighborhoods)\b'
        }
        
        # Combined location pattern (optimized)
        self.location_pattern = (
            r'\b(?:in|at|near)\s+(?:the\s+)?'
            r'([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*|'
            r'[a-z][a-z]+(?:\s+(?:area|estate|town))?|'
            r'[a-z][a-z]+)'
        )
        
    def analyze(self, query: str) -> Dict:
        """
        Analyze query and extract search parameters.
        
        Returns:
            Dict with: address_filters, date_filter, activity_type, construction_status, region, district, etc.
        """
        query_lower = query.lower()
        
        # DISABLED: AI parser now handles these extractions
        # Keeping code for reference, but not using the results
        region_code = None  # self._extract_region_code(query_lower)  # DUPLICATE - AI does this
        district = None     # self._extract_district(query_lower)      # DUPLICATE - AI does this
        
        # DISABLED: AI parser now handles location detection
        # Old location extraction was causing false positives
        location_name = None
        
        # Detect rental yield queries
        is_yield_query = any(keyword in query_lower for keyword in self.yield_keywords)
        
        # Detect explicit commercial/industrial mention
        is_commercial_explicit = bool(re.search(r'\b(commercial|industrial|office|retail|shophouse)\b', query_lower, re.IGNORECASE))
        
        result = {
            'raw_query': query,
            'address_components': self._extract_address_components(query),
            'unit_number': self._extract_unit_number(query),
            'date_filter': self._extract_date_filter(query_lower),  # Date filter now enabled
            'activity_type': None,  # self._determine_activity_type(query_lower),  # DUPLICATE - AI does this
            'construction_status': self._extract_construction_status(query_lower),  # Keep - complex logic
            'region_code': region_code,  # None - AI handles this
            'district': district,        # None - AI handles this
            'property_type': None,       # self._extract_property_type(query_lower),  # DUPLICATE - AI does this
            'location_name': location_name,
            'has_address_search': False,
            'is_analytical': False,  # self._detect_analytical_query(query_lower),  # DUPLICATE - AI does this
            'is_location_search': False,
            'is_yield_query': is_yield_query,
            'is_commercial_explicit': is_commercial_explicit,
            'query_type': None
        }
        
        # Check if this is an address-based search
        if result['address_components'] or result['unit_number']:
            result['has_address_search'] = True
        
        # Check if this is a location-based search (e.g., "properties in Marina Bay")
        # Location search requires a location name (property type is optional)
        # Only if NO district/region (those take priority)
        if result['location_name'] and not result['district'] and not result['region_code']:
            result['is_location_search'] = True
            if result['property_type']:
                logger.info(f"Location search detected: {result['property_type']} in {result['location_name']}")
            else:
                logger.info(f"Location search detected: all properties in {result['location_name']}")
        
        # Set query type
        if result['is_analytical']:
            result['query_type'] = 'analytical'
        elif result['is_location_search']:
            result['query_type'] = 'location_search'
        elif result['has_address_search']:
            result['query_type'] = 'address_search'
        else:
            result['query_type'] = 'project_search'
            
        return result
    
    def _detect_analytical_query(self, query_lower: str) -> bool:
        """
        Detect if this is an analytical/ranking query that needs broader data.
        
        Examples:
        - "most expensive HDB areas"
        - "cheapest districts"
        - "top 10 profitable projects"
        - "average prices across all areas"
        """
        for pattern_type, pattern in self.analytical_patterns.items():
            if re.search(pattern, query_lower):
                logger.info(f"Analytical query detected ({pattern_type}): {query_lower}")
                return True
        return False
    
    def _extract_address_components(self, query: str) -> List[str]:
        """
        RULE 1: Extract address components (never use full address).
        
        Example: 'Blk 855 Woodlands Street 83' -> ['855', 'woodlands', 'street', '83']
        """
        components = []
        
        # Remove common prefixes that shouldn't be searched
        query_cleaned = re.sub(r'\b(blk|block)\b', '', query, flags=re.IGNORECASE)
        
        # Check for street address patterns
        street_pattern = r'(\d+)\s+([a-zA-Z\s]+?)\s+(street|st|road|rd|avenue|ave|drive|dr|lane|ln)\s+(\d+)'
        match = re.search(street_pattern, query_cleaned, re.IGNORECASE)
        
        if match:
            # Block number
            if match.group(1):
                components.append(match.group(1))
            
            # Street name
            if match.group(2):
                street_name = match.group(2).strip()
                components.extend([w for w in street_name.split() if len(w) > 2])
            
            # Street type
            if match.group(3):
                components.append(match.group(3))
            
            # Street number
            if match.group(4):
                components.append(match.group(4))
        
        # Also check for project names or area names (without "Blk")
        # Example: "Woodlands" in "properties in Woodlands"
        location_pattern = r'\b(in|at|near)\s+([A-Z][a-zA-Z\s]+?)(?:\s|$|,)'
        for match in re.finditer(location_pattern, query):
            location = match.group(2).strip()
            if location and len(location) > 3 and 'blk' not in location.lower():
                components.extend([w for w in location.split() if len(w) > 2])
        
        return components
    
    def _extract_unit_number(self, query: str) -> Optional[str]:
        """
        Extract unit numbers (remove '#' prefix).
        
        Example: '#01-03' -> '01-03', '#08-08' -> '08-08', 'unit 08-08' -> '08-08'
        """
        # Pattern: #12-34 or 12-34 or unit 12-34
        unit_pattern = r'(?:#|unit\s+)?(\d{2}-\d{2,4})\b'
        match = re.search(unit_pattern, query, re.IGNORECASE)
        
        if match:
            unit_num = match.group(1)  # Without '#' or 'unit'
            logger.info(f"Extracted unit number: '{unit_num}' from query: '{query}'")
            return unit_num
        
        logger.debug(f"No unit number found in query: '{query}'")
        return None
    
    def _extract_date_filter(self, query: str) -> Dict:
        """
        RULE 2: Extract date filters using PostgreSQL syntax.
        
        Returns:
            Dict with 'type' and 'value' for SQL generation
        """
        query_lower = query.lower()
        
        # Pattern: "after Month Year" (using cached regex)
        after_pattern = f'after\\s+{self.month_regex}\\s+(\\d{{4}})'
        match = re.search(after_pattern, query_lower)
        if match:
            month_name = match.group(1)
            year = match.group(2)
            month_num = self.month_names[month_name]
            last_day = calendar.monthrange(int(year), int(month_num))[1]
            return {
                'type': 'after_month',
                'sql': f"activity_date > '{year}-{month_num}-{last_day}'"
            }
        
        # Pattern: "before Month Year"
        before_pattern = f'before\\s+{self.month_regex}\\s+(\\d{{4}})'
        match = re.search(before_pattern, query_lower)
        if match:
            month_name = match.group(1)
            year = match.group(2)
            month_num = self.month_names[month_name]
            return {
                'type': 'before_month',
                'sql': f"activity_date < '{year}-{month_num}-01'"
            }
        
        # Pattern: "in Month Year"
        in_month_pattern = f'in\\s+{self.month_regex}\\s+(\\d{{4}})'
        match = re.search(in_month_pattern, query_lower)
        if match:
            month_name = match.group(1)
            year = match.group(2)
            month_num = self.month_names[month_name]
            last_day = calendar.monthrange(int(year), int(month_num))[1]
            return {
                'type': 'in_month',
                'sql': f"activity_date BETWEEN '{year}-{month_num}-01' AND '{year}-{month_num}-{last_day}'"
            }
        
        # Recent time periods - don't filter, just rely on ORDER BY DESC
        # "Recent" means "show me the latest transactions" not "filter to last 3 months"
        if 'recent' in query_lower or 'latest' in query_lower:
            return {
                'type': 'recent',
                'sql': None  # No filter - queries already ORDER BY activity_date DESC
            }
        
        # Last N months
        month_pattern = r'last\s+(\d+)\s+months?'
        match = re.search(month_pattern, query_lower)
        if match:
            months = match.group(1)
            return {
                'type': 'last_n_months',
                'months': int(months),
                'sql': f"activity_date >= CURRENT_DATE - INTERVAL '{months} months'"
            }
        
        # Quarters (Q1=Jan-Mar, Q2=Apr-Jun, Q3=Jul-Sep, Q4=Oct-Dec)
        quarter_pattern = r'q([1-4])\s+(\d{4})'
        match = re.search(quarter_pattern, query_lower)
        if match:
            quarter = int(match.group(1))
            year = match.group(2)
            start_date, end_date = self.quarter_months[quarter]
            return {
                'type': 'quarter',
                'quarter': quarter,
                'year': year,
                'sql': f"activity_date BETWEEN '{year}-{start_date}' AND '{year}-{end_date}'"
            }
        
        # Year
        year_pattern = r'\b(20\d{2})\b'
        match = re.search(year_pattern, query_lower)
        if match:
            year = match.group(1)
            return {
                'type': 'year',
                'year': year,
                'sql': f"activity_date BETWEEN '{year}-01-01' AND '{year}-12-31'"
            }
        
        # Default: no date filter (return all transactions)
        return {
            'type': 'none',
            'sql': None
        }
    
    def _determine_activity_type(self, query: str) -> str:
        """
        RULE 3: Determine activity type with clear defaults.
        
        Priority:
        1. If 'listing' mentioned → return 'listing'
        2. If 'rental' or 'rent' mentioned → return 'rent'
        3. If 'sale' or 'sold' mentioned → return 'sale'
        4. DEFAULT (no clear mention) → return 'sale' (transactions)
        
        Returns: 'sale', 'rent', or 'listing'
        """
        # Check for listing keywords (highest priority)
        listing_keywords = ['listing', 'listed', 'for sale', 'for rent', 'available']
        for keyword in listing_keywords:
            if keyword in query:
                logger.info(f"Detected listing query (keyword: {keyword})")
                return 'listing'
        
        # Check for rent keywords
        for keyword in self.rent_keywords:
            if keyword in query:
                logger.info(f"Detected rental query (keyword: {keyword})")
                return 'rent'
        
        # Check for explicit sale keywords
        sale_keywords = ['sale', 'sold', 'purchase', 'bought', 'selling', 'buying']
        for keyword in sale_keywords:
            if keyword in query:
                logger.info(f"Detected sales query (keyword: {keyword})")
                return 'sale'
        
        # DEFAULT: If 'transaction' mentioned or no clear type → assume sale transactions
        if 'transaction' in query:
            logger.info("Transaction mentioned without type - defaulting to 'sale'")
        else:
            logger.info("No activity type specified - defaulting to 'sale' transactions")
        
        return 'sale'
    
    def _extract_construction_status(self, query: str) -> Optional[str]:
        """
        RULE 4: Extract construction status.
        
        Values: 'building-under-construction', 'completed', 'other'
        """
        if 'under construction' in query or 'building' in query or 'bto' in query:
            return 'building-under-construction'
        
        if 'completed' in query or 'ready' in query:
            return 'completed'
        
        # Return None if not specified (will not filter by status)
        return None
    
    def _extract_region_code(self, query: str) -> Optional[str]:
        """
        RULE 5: Extract region code (CCR, RCR, OCR).
        
        CCR = Core Central Region
        RCR = Rest of Central Region  
        OCR = Outside Central Region
        """
        # Check for explicit region codes
        if 'ccr' in query or 'core central' in query:
            logger.info("Detected CCR (Core Central Region) filter")
            return 'CCR'
        
        if 'rcr' in query or 'rest of central' in query:
            logger.info("Detected RCR (Rest of Central Region) filter")
            return 'RCR'
        
        if 'ocr' in query or 'outside central' in query:
            logger.info("Detected OCR (Outside Central Region) filter")
            return 'OCR'
        
        return None
    
    def _extract_district(self, query: str) -> Optional[str]:
        """
        RULE 6: Extract district code (D01-D28).
        
        Examples: D01, D02, district 1, district one, ..., D28
        """
        # Word to number mapping for districts
        word_to_num = {
            'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5',
            'six': '6', 'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10',
            'eleven': '11', 'twelve': '12', 'thirteen': '13', 'fourteen': '14',
            'fifteen': '15', 'sixteen': '16', 'seventeen': '17', 'eighteen': '18',
            'nineteen': '19', 'twenty': '20', 'twenty-one': '21', 'twenty one': '21',
            'twenty-two': '22', 'twenty two': '22', 'twenty-three': '23', 'twenty three': '23',
            'twenty-four': '24', 'twenty four': '24', 'twenty-five': '25', 'twenty five': '25',
            'twenty-six': '26', 'twenty six': '26', 'twenty-seven': '27', 'twenty seven': '27',
            'twenty-eight': '28', 'twenty eight': '28'
        }
        
        # Pattern 1: Spelled out (e.g., "district one", "district twenty-three")
        for word, num in word_to_num.items():
            pattern = rf'\bdistrict\s+{re.escape(word)}\b'
            if re.search(pattern, query, re.IGNORECASE):
                district_num = num.zfill(2)
                district_code = f'D{district_num}'
                logger.info(f"Detected district filter: {district_code} (from '{word}')")
                return district_code
        
        # Pattern 2: D01, D02, district 1, district 01
        district_pattern = r'\b(?:d|district\s*)(\d{1,2})\b'
        match = re.search(district_pattern, query, re.IGNORECASE)
        
        if match:
            district_num = match.group(1).zfill(2)  # Pad with zero: 1 -> 01
            district_code = f'D{district_num}'
            logger.info(f"Detected district filter: {district_code}")
            return district_code
        
        return None
    
    def _extract_property_type(self, query: str) -> Optional[str]:
        """
        RULE 7: Extract property type from database-driven list.
        
        22 property types extracted from actual database:
        - HDB: hdb, executive condominium, hdb rental, hdb-shophouse
        - Residential: condominium, apartment, serviced residence
        - Landed: detached house, semi-detached house, terrace house, landed-housing-group, strata-landed-housing
        - Commercial: shophouse, office, retail, factory, warehouse, industrial, hotel
        - Other: house, land, other
        """
        query_lower = query.lower()
        
        # HDB keywords (highest priority - most specific)
        if re.search(r'\bhdb[s]?\b', query_lower):
            logger.info("Detected property type: HDB")
            return 'hdb'
        
        if re.search(r'\bexecutive\s+condo', query_lower):
            logger.info("Detected property type: Executive Condominium (HDB)")
            return 'executive condominium'
        
        # Shophouse (check before commercial to be specific)
        if re.search(r'\b(shophouse[s]?|shop\s*house[s]?|shop-house[s]?)\b', query_lower):
            logger.info("Detected property type: Shophouse")
            return 'shophouse'
        
        # Landed keywords (specific types first)
        if re.search(r'\b(detached\s+house[s]?|detached\s+home[s]?|bungalow[s]?|gcb)\b', query_lower):
            logger.info("Detected property type: Detached House")
            return 'detached house'
        
        if re.search(r'\b(semi-detached|semi\s+detached|semi\s*detached\s+house[s]?)\b', query_lower):
            logger.info("Detected property type: Semi-Detached House")
            return 'semi-detached house'
        
        if re.search(r'\b(terrace\s+house[s]?|terraced\s+house[s]?|townhouse[s]?)\b', query_lower):
            logger.info("Detected property type: Terrace House")
            return 'terrace house'
        
        if re.search(r'\b(strata\s+landed|cluster\s+house[s]?)\b', query_lower):
            logger.info("Detected property type: Strata Landed Housing")
            return 'strata-landed-housing'
        
        if re.search(r'\blanded\b', query_lower):
            logger.info("Detected property type: Landed (general)")
            return 'landed-housing-group'
        
        # Commercial keywords (specific types)
        if re.search(r'\b(office[s]?|office\s+building[s]?|office\s+space[s]?)\b', query_lower):
            logger.info("Detected property type: Office")
            return 'office'
        
        if re.search(r'\b(retail|shop[s]?|store[s]?)\b', query_lower):
            logger.info("Detected property type: Retail")
            return 'retail'
        
        if re.search(r'\b(factory|factories|industrial\s+building[s]?)\b', query_lower):
            logger.info("Detected property type: Factory")
            return 'factory'
        
        if re.search(r'\b(warehouse[s]?|storage)\b', query_lower):
            logger.info("Detected property type: Warehouse")
            return 'warehouse'
        
        if re.search(r'\bindustrial\b', query_lower):
            logger.info("Detected property type: Industrial")
            return 'industrial'
        
        if re.search(r'\bhotel[s]?\b', query_lower):
            logger.info("Detected property type: Hotel")
            return 'hotel'
        
        if re.search(r'\bcommercial\b', query_lower):
            logger.info("Detected property type: Commercial (general)")
            return 'commercial'
        
        # Residential keywords
        if re.search(r'\b(condo[s]?|condominium[s]?)\b', query_lower):
            logger.info("Detected property type: Condominium")
            return 'condominium'
        
        if re.search(r'\b(apartment[s]?|apt[s]?|flat[s]?)\b', query_lower):
            logger.info("Detected property type: Apartment")
            return 'apartment'
        
        if re.search(r'\b(serviced\s+residence[s]?|serviced\s+apartment[s]?)\b', query_lower):
            logger.info("Detected property type: Serviced Residence")
            return 'serviced residence'
        
        return None
    
    def _extract_location(self, query: str) -> str:
        """
        RULE 8: Extract location name from queries.
        
        DISABLED: AI parser now handles location detection.
        This old regex-based detection was causing false positives
        (e.g., "queens peak" detected as location "queens").
        """
        # DISABLED - AI parser handles this now
        return None
    
    # REMOVED: _normalize_location() method (100+ lines of dead code)
    # This method was never called since _extract_location() was disabled.
    # AI parser now handles location normalization through semantic similarity.
    
    def _normalize_location_REMOVED(self, location: str) -> str:
        """
        DEAD CODE - Never called since _extract_location returns None.
        Kept for reference only.
        """
        return None  # Dead code - do not use
        
        # Common typo mappings
        typo_map = {
            # Toa Payoh variations
            'tao payoh': 'toa payoh',
            'tao paoh': 'toa payoh',
            'toa paoh': 'toa payoh',
            'toah payoh': 'toa payoh',
            'tao': 'toa payoh',  # Short form
            
            # Boon Lay variations
            'boonlay': 'boon lay',
            'boonlat': 'boon lay',
            'boon lay': 'boon lay',
            'boonlai': 'boon lay',
            
            # Other common areas
            'orchard': 'orchard',
            'tampines': 'tampines',
            'jurong': 'jurong',
            'jurong west': 'jurong west',
            'jurong east': 'jurong east',
            'yishun': 'yishun',
            'woodlands': 'woodlands',
            'ang mo kio': 'ang mo kio',
            'angmokio': 'ang mo kio',
            'amk': 'ang mo kio',
            'bukit panjang': 'bukit panjang',
            'bukit timah': 'bukit timah',
            'bukit batok': 'bukit batok',
            'bukit merah': 'bukit merah',
            'clementi': 'clementi',
            'dover': 'dover',
            'marina bay': 'marina bay',
            'marina': 'marina bay',
            'sentosa': 'sentosa',
            'punggol': 'punggol',
            'sengkang': 'sengkang',
            'hougang': 'hougang',
            'bedok': 'bedok',
            'pasir ris': 'pasir ris',
            'serangoon': 'serangoon',
            'bishan': 'bishan',
            'queenstown': 'queenstown',
            'choa chu kang': 'choa chu kang',
            'cck': 'choa chu kang',
        }
        
        # Check if location matches any typo
        if location_lower in typo_map:
            normalized = typo_map[location_lower]
            if normalized != location_lower:
                logger.info(f"Normalized location: '{location}' → '{normalized}'")
            return normalized
        
        # Return original if no mapping found
        return location
    
    def build_address_filters(self, components: List[str]) -> str:
        """
        Build SQL WHERE clause for address search.
        
        RULE 1: Split into components, use multiple ILIKE clauses.
        """
        if not components:
            return ""
        
        filters = []
        for component in components:
            filters.append(f"address_display_text ILIKE '%{component}%'")
        
        return " AND ".join(filters)
    
    def build_unit_filter(self, unit_number: str) -> str:
        """
        Build SQL WHERE clause for unit number search.
        
        RULE 1: No '#' prefix.
        Format in DB: "04-10" (no pipe, just the unit number)
        """
        if not unit_number:
            return ""
        
        # Match exact format: 04-10
        return f"unit_number = '{unit_number}'"


# Example usage
if __name__ == "__main__":
    analyzer = QueryAnalyzer()
    
    # Test queries
    test_queries = [
        "Show me rent transactions at Blk 855 Woodlands Street 83",
        "Recent sales in Marina Bay",
        "Q1 2024 transactions",
        "Properties under construction in Yishun",
        "Rental listings at #01-03"
    ]
    
    for query in test_queries:
        print(f"\nQuery: {query}")
        result = analyzer.analyze(query)
        print(f"  Activity Type: {result['activity_type']}")
        print(f"  Address Components: {result['address_components']}")
        print(f"  Unit Number: {result['unit_number']}")
        print(f"  Date Filter: {result['date_filter']['sql']}")
        print(f"  Construction Status: {result['construction_status']}")
