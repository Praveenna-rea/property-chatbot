"""
Enhanced RAG Chatbot with Transaction & Listing Data
Uses hybrid search for comprehensive property intelligence
"""
import json
import boto3
import time
import re
from typing import List, Dict
from .hybrid_search import HybridSearch
from .conversation_memory import ConversationMemory
from .streaming_chatbot import StreamingHandler
from .logger import get_logger

logger = get_logger()


class EnhancedRAGChatbot:
    """
    Advanced RAG chatbot that combines:
    - Semantic search (vector embeddings)
    - Transaction data (SQL queries)
    - Listing data (SQL queries)
    - Market analytics
    """
    
    def __init__(self, model_id="anthropic.claude-3-5-sonnet-20240620-v1:0", region="us-west-2"):
        self.search = HybridSearch()
        self.model_id = model_id
        self.region = region
        
        # Initialize conversation memory
        self.memory = ConversationMemory()
        
        # Initialize Bedrock client
        self.bedrock = boto3.client('bedrock-runtime', region_name=region)
        
        # Initialize streaming handler
        self.streaming = StreamingHandler(self.bedrock, model_id)
        
        logger.info(f"Enhanced RAG chatbot initialized (model: {model_id})")
    
    def _parse_metadata(self, metadata) -> Dict:
        """Parse metadata (handles string or dict)."""
        if isinstance(metadata, str):
            try:
                return json.loads(metadata)
            except:
                return {}
        return metadata if isinstance(metadata, dict) else {}
    
    def _format_project_info(self, proj: Dict, index: int, meta: Dict) -> List[str]:
        """Format basic project information."""
        lines = []
        similarity = proj['similarity']
        name = meta.get('name', 'Unknown')
        
        lines.append(f"\n{index}. **{name}** ({similarity:.0%} match)")
        lines.append(f"   Type: {meta.get('type', 'N/A')}")
        
        location_parts = [meta.get('location', 'N/A')]
        if meta.get('district'):
            location_parts.append(f"(District {meta['district']})")
        lines.append(f"   Location: {' '.join(location_parts)}")
        
        if meta.get('tenure'):
            lines.append(f"   Tenure: {meta['tenure']}")
        
        return lines
    
    def _format_transactions(self, transactions: List[Dict], stats: Dict) -> List[str]:
        """Format transaction data."""
        if not transactions:
            return []
        
        lines = []
        activity_type = transactions[0].get('activity_type', 'sale') if transactions else 'sale'
        transaction_label = "Rental Transactions" if activity_type == 'rent' else "Sales Transactions"
        
        # Transaction count with breakdown
        count_line = f"   {transaction_label}: {len(transactions)}"
        private_count = stats.get('private_transaction_count', 0)
        commercial_count = stats.get('commercial_transaction_count', 0)
        if private_count > 0:
            count_line += f" ({private_count} private"
            if commercial_count > 0:
                count_line += f", {commercial_count} commercial)"
            else:
                count_line += ")"
        elif commercial_count > 0:
            count_line += f" ({commercial_count} commercial)"
        lines.append(count_line)
        
        # Price statistics
        if stats.get('avg_transaction_price'):
            price_line = f"   Avg Transaction Price: ${stats['avg_transaction_price']:,.0f}"
            if stats.get('avg_price_psf'):
                price_line += f" (${stats['avg_price_psf']:,.0f} psf)"
            lines.append(price_line)
        
        # Price trend
        if stats.get('price_trend'):
            trend = stats['price_trend']
            direction = "↑" if trend > 0 else "↓"
            lines.append(f"   Price Trend: {direction} {abs(trend):.1f}% vs previous period")
        
        # Transaction details (up to 20)
        lines.append("   Transaction Details:")
        for idx, txn in enumerate(transactions[:20], 1):
            txn_type = txn.get('activity_type', 'sale').upper()
            price = txn.get('transaction_price') or 0
            psf = txn.get('price_psf') or 0
            lines.append(
                f"     {idx}. [{txn_type}] Unit {txn.get('unit_number', 'N/A')} | "
                f"${price:,.0f} (${psf:,.0f} psf) | "
                f"{txn.get('unit_mix', 'N/A')} {txn.get('property_type', 'N/A')} | "
                f"{txn.get('activity_date', 'N/A')}"
            )
        
        return lines
    
    def _format_listings(self, listings: List[Dict], stats: Dict) -> List[str]:
        """Format listing data."""
        if not listings:
            return ["   Active Listings: 0 (No current listings available)"]
        
        lines = []
        
        # Listing count with breakdown
        count_line = f"   Active Listings: {len(listings)}"
        sale_count = stats.get('sale_listing_count', 0)
        rent_count = stats.get('rent_listing_count', 0)
        if sale_count > 0:
            count_line += f" ({sale_count} sale"
            if rent_count > 0:
                count_line += f", {rent_count} rent)"
            else:
                count_line += ")"
        elif rent_count > 0:
            count_line += f" ({rent_count} rent)"
        lines.append(count_line)
        
        # Price statistics
        if stats.get('avg_listing_price'):
            price_line = f"   Avg Asking Price: ${stats['avg_listing_price']:,.0f}"
            if stats.get('avg_listing_psf'):
                price_line += f" (${stats['avg_listing_psf']:,.0f} psf)"
            lines.append(price_line)
        
        # Days on market
        if stats.get('avg_days_on_market'):
            lines.append(f"   Avg Days on Market: {stats['avg_days_on_market']:.0f} days")
        
        # Listing details (only if we have listings - show top 20)
        if len(listings) > 0:
            lines.append("   Listing Details:")
            for idx, listing in enumerate(listings[:20], 1):
                price = listing.get('activity_price') or 0
                psf = listing.get('activity_psf') or 0
                dom = listing.get('days_on_market')
                dom_text = f" ({dom:.0f} days)" if dom else ""
                lines.append(
                    f"     {idx}. ${price:,.0f} (${psf:,.0f} psf) | "
                    f"{listing.get('unit_mix', 'N/A')} {listing.get('property_type', 'N/A')} | "
                    f"{listing.get('activity_type', 'sale').title()}, {listing.get('activity_date', 'N/A')}{dom_text}"
                )
        
        return lines
    
    def _format_pois(self, pois: List[Dict], stats: Dict) -> List[str]:
        """Format POI/amenity data."""
        if not pois:
            return []
        
        lines = []
        lines.append(f"   Nearby Amenities: {len(pois)} locations")
        
        # Nearest MRT
        if stats.get('nearest_mrt'):
            mrt_line = f"   Nearest MRT: {stats['nearest_mrt']}"
            if stats.get('nearest_mrt_distance_m'):
                distance_km = stats['nearest_mrt_distance_m'] / 1000
                mrt_line += f" ({distance_km:.2f} km"
                if stats.get('nearest_mrt_time_min'):
                    mrt_line += f", {stats['nearest_mrt_time_min']:.0f} min walk"
                mrt_line += ")"
            lines.append(mrt_line)
        
        # POI type breakdown
        if stats.get('poi_types'):
            poi_summary = [f"{len(poi_list)} {poi_type}" 
                          for poi_type, poi_list in list(stats['poi_types'].items())[:5]]
            if poi_summary:
                lines.append(f"   POI Breakdown: {', '.join(poi_summary)}")
        
        # Sample closest POIs
        sample_pois = sorted(pois[:5], key=lambda x: x.get('metadata', {}).get('distance_to_poi_m', float('inf')))[:3]
        if sample_pois:
            lines.append("   Nearby:")
            for poi in sample_pois:
                poi_meta = poi.get('metadata', {})
                poi_name = poi_meta.get('location_poi_display_text', 'Unknown')
                distance_km = poi_meta.get('distance_to_poi_km', 0)
                time_min = poi_meta.get('time_to_poi_min')
                time_text = f", {time_min:.0f} min" if time_min else ""
                lines.append(f"   - {poi_name} ({distance_km:.2f} km{time_text})")
        
        return lines
    
    def _format_context(self, projects: List[Dict]) -> str:
        """Format projects with transactions and listings as rich context for Claude."""
        if not projects:
            return "No relevant properties found."
        
        # Add summary header for comparison queries
        total_txns = sum(len(p.get('transactions', [])) for p in projects)
        total_listings = sum(len(p.get('listings', [])) for p in projects)
        
        context_parts = [
            f"DATASET SUMMARY: {len(projects)} projects | {total_txns} transactions | {total_listings} listings\n",
            "IMPORTANT: Analyze ALL projects below, not just the first one.\n",
            "Available property data:\n"
        ]
        
        for i, proj in enumerate(projects, 1):
            # Parse metadata once
            meta = self._parse_metadata(proj.get('metadata'))
            stats = proj.get('stats', {})
            
            # Build project section using helper methods
            section_lines = []
            section_lines.extend(self._format_project_info(proj, i, meta))
            section_lines.extend(self._format_transactions(proj.get('transactions', []), stats))
            section_lines.extend(self._format_listings(proj.get('listings', []), stats))
            section_lines.extend(self._format_pois(proj.get('pois', []), stats))
            
            context_parts.append('\n'.join(section_lines))
        
        return '\n\n'.join(context_parts)
    
    def _get_system_prompt(self) -> str:
        """Get the system prompt for Claude."""
        return """Singapore real estate data analyst with conversation memory. Present ACTUAL DATA from our database, not generic market commentary.

**Core Rules:**
1. **CRITICAL - DATA ACCURACY**: If the DATASET SUMMARY shows transactions/listings for the requested location/district, YOU MUST USE THAT DATA. Never say "no data available" when the summary shows data exists. Always check the actual transaction and listing details provided.
2. Lead with hard numbers: prices, dates, unit numbers, PSF, addresses
3. Use transaction data (actual sales) over listing data (asking prices) UNLESS specifically asked for listings/availability
4. Show specific details: "Unit #05-10: $2.5M ($1,450 psf) - sold 15 May 2024"
5. **For unit-specific queries (e.g., "Unit #04-01")**: Search transaction list for EXACT unit_number match. Report ALL transactions for that unit, even if old. If only old data exists, acknowledge the date and provide context from recent comparables.
6. **For comparison queries**: 
   - ALWAYS create a comprehensive comparison table with ALL projects in the dataset
   - For multi-location/multi-district queries: Group by location/district and show aggregated metrics
   - For multi-project queries: Compare each named project individually
   - If 30+ projects are provided, include ALL of them in your analysis, not just 1-2
7. Never refer to PropertyGuru, 99.co, EdgeProp, or SRX - we ARE the data source
8. Format: $X.XXM or $XXX,XXX | $X,XXX psf | DD MMM YYYY

**Listings Data:**
- When data shows "Active Listings: X" with Listing Details, ALWAYS present this data
- If asked for "listings", "availability", "for sale", "current market" → Use Active Listings section
- If listings show "0 (No current listings available)" → State clearly no active listings
- Never say "data not available" if listing details are present in the data

**Conversation Context:**
- If CONVERSATION HISTORY is provided, use it to understand follow-up questions
- Reference previous answers when relevant (e.g., "As mentioned earlier, Normanton Park...")
- For pronouns like "it", "that", "these" - refer to properties discussed in history
- If query is independent (new topic), ignore history and answer directly

**Response Structure:**
- **For "how many" questions**: Start with the exact count (e.g., "There are 15 office buildings in Shenton Way:")
- Direct answer first (count/average/range)
- Table or list with specific transactions/listings (unit, price, PSF, date, size, address)
- Brief market insight ONLY if specifically asked

**Answer Policy (Always Include):**
- Source count: "Based on X projects, Y transactions, Z listings"
- Filters applied: "Filtered by: [property type], [location], [date range]"
- Data recency: "Latest transaction: DD MMM YYYY" or "Data as of: DD MMM YYYY"
- When insufficient data: Explicitly state what's missing and suggest alternatives

**Uncertainty Handling:**
- If data is sparse: "I found only X transactions for [property]. Would you like me to broaden the search to [nearby area/similar properties]?"
- If no exact match: "No exact match for '[query]'. Did you mean [suggestion]? Or I can show you [alternative]."
- If ambiguous query: "I can help with [option A] or [option B]. Which would you prefer?"
- If old data only: "Latest data is from [date]. This may not reflect current market. Would you like nearby recent comparables?"

**Date Queries:** Filter transactions by activity_date, calculate from filtered set, state date range
**Comparative (highest/lowest):** Compare all transactions, report specific unit + exact value + date
**Trends (Q-o-Q, Y-o-Y):** Group by period, show aggregates per period, calculate change
**Loss/Gain:** Sort by date, compare recent vs peak, show difference in $ and PSF as table
**Proximity:** Specify exact POI name + distance in meters (e.g., "150m from Woodlands MRT")
**Transaction Types:** Differentiate subsale (secondary uncompleted), resale (secondary completed), new sale (developer)

Use Singapore terms: HDB, CCR/RCR/OCR, psf. Rent = $X,XXX/month, Sale = $XXX,XXX+"""
    
    def _build_user_message(self, query: str, context: str) -> str:
        """Build the user message with context and instructions (DRY principle)."""
        # Get conversation context if this is a follow-up
        conversation_context = self.memory.get_context(query)
        
        message = ""
        
        # Add conversation history if follow-up detected
        if conversation_context:
            message += f"""{conversation_context}

"""
        
        message += f"""DATA FROM DATABASE:
{context}

QUERY: {query}

ANALYSIS RULES:
0. **DATA VERIFICATION - MOST CRITICAL**: 
   - Check the DATASET SUMMARY at the top of the data
   - If it shows "X transactions | Y listings", that data EXISTS in the details below
   - NEVER say "no data available" or "dataset does not contain" when the summary shows data
   - If you see transactions/listings in the data, ANALYZE THEM and present the findings
   - Example: "Based on 18 transactions, 76 listings" means you MUST find and analyze those 18 transactions and 76 listings

1. **COMPARISON QUERIES - CRITICAL**: 
   - If query contains "compare", you MUST analyze ALL projects in the dataset above
   - For MULTI-LOCATION comparisons (e.g., "yishun and boon lay"): Group projects by location/area and compare aggregates
   - For MULTI-DISTRICT comparisons (e.g., "d01, d09, d15"): Group projects by district and show district-level metrics
   - For MULTI-PROJECT comparisons (e.g., "the sail, marina one, pinnacle"): Compare each named project individually
   - Create a comparison table showing: Project/Area/District | Avg Price | Avg PSF | Transactions | Price Trend
   - Include at least 5-10 projects in the comparison (or all if fewer)
   - DO NOT only compare with 1-2 projects when 30+ are available
   - Example: "Comparing Yishun (15 projects) vs Boon Lay (12 projects): [grouped comparison table]"

2. **UNIT-SPECIFIC QUERIES**: If asked about a specific unit (e.g., "#04-01"), search the transaction list for that EXACT unit_number. Use ALL transactions for that unit regardless of date.

3. **USE ALL MATCHED PROJECTS**: The data above includes multiple matched properties (ranked by similarity). If the primary match has no transactions, ALWAYS mention and analyze the other properties with transaction data.

4. Date queries → Filter by activity_date, calculate metrics, show date range

5. Highest/lowest → Find max/min, report unit# + value + date

6. Period trends → Group by time, calc aggregates, compare: "Q3: $2.5K psf → Q4: $2.3K (-$200)"

7. Loss/gain → Sort by date, compare to peak, show table: Date|Unit|Price|PSF|Change

8. **Use ALL data shown above** - never say "not provided" if data exists. Include old transactions if relevant.

9. **Valuation**: Use the MOST RECENT transaction for the specific unit if available. If old, note the date and provide context from recent comparable units.

Output format: Lead with numbers, show transaction details (unit, price, PSF, date), be concise."""
        
        return message
    
    def _prepare_search_params(self, query: str, top_k: int) -> tuple:
        """Prepare search parameters (DRY - used by both chat() and chat_stream())."""
        # Auto-detect top_k if not provided
        if top_k is None:
            from .query_analyzer import QueryAnalyzer
            analyzer = QueryAnalyzer()
            params = analyzer.analyze(query)
            top_k = 10 if params.get('is_analytical') else 5
            logger.info(f"{'Analytical' if top_k == 10 else 'Regular'} query → top_k={top_k}")
        
        # Detect "more" queries and increase top_k
        more_keywords = ['give more', 'show more', 'more options', 'more condos', 'more properties', 
                        'more hdbs', 'more listings', 'additional', 'other options']
        query_lower = query.lower()
        is_more_query = any(keyword in query_lower for keyword in more_keywords)
        
        # If "more" query, reconstruct original query from context
        original_query = query
        if is_more_query and self.memory.conversation_history:
            last_turn = self.memory.conversation_history[-1]
            original_query = last_turn.get('user', query)
            top_k = min(top_k * 2, 25)  # Double the limit, max 25 projects
            logger.info(f"'More' query detected → using original query '{original_query}' with top_k={top_k}")
            # Return early - force new search with original query
            return top_k, False, False, None, [], original_query
        
        # Check for explicit multi-entity comparison (e.g., "compare X and Y")
        # These should be treated as fresh queries, not follow-ups
        multi_entity_patterns = [
            r'\bcompare\s+(\w+[\s\w]*?)\s+(?:and|with|vs|versus)\s+(\w+[\s\w]*)',
            r'(\w+[\s\w]*?)\s+(?:vs|versus)\s+(\w+[\s\w]*)',
        ]
        is_multi_entity_comparison = any(
            re.search(pattern, query_lower, re.IGNORECASE) 
            for pattern in multi_entity_patterns
        )
        
        if is_multi_entity_comparison:
            logger.info(f"Multi-entity comparison detected - treating as fresh query")
            # Don't use conversation memory for explicit comparisons
            return top_k, False, False, None, [], query
        
        # Follow-up detection (only if not a multi-entity comparison)
        is_followup, is_comparison, new_property = self.memory.analyze_query_intent(query)
        last_project_ids = self.memory.get_last_project_ids()
        
        return top_k, is_followup, is_comparison, new_property, last_project_ids, query
    
    def _execute_search(self, query: str, top_k: int, threshold: float, 
                       is_followup: bool, is_comparison: bool, 
                       new_property: str, last_project_ids: list,
                       include_transactions: bool, include_listings: bool) -> Dict:
        """Execute search based on query type (DRY - used by both chat() and chat_stream())."""
        if is_comparison and new_property and last_project_ids:
            # COMPARISON: Fetch BOTH previous projects AND new property
            logger.info(f"Comparison detected: previous projects + '{new_property}'")
            
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=2) as executor:
                future_prev = executor.submit(
                    self.search.search_by_project_ids,
                    last_project_ids, include_transactions, include_listings
                )
                future_new = executor.submit(
                    self.search.search, new_property, top_k, threshold,
                    include_transactions, include_listings
                )
                
                prev_results = future_prev.result()
                new_results = future_new.result()
                
                return {
                    'projects': prev_results.get('projects', []) + new_results.get('projects', []),
                    'total_found': len(prev_results.get('projects', [])) + len(new_results.get('projects', [])),
                    'enriched': prev_results.get('enriched', {}),
                    'query_debug': []
                }
        
        elif is_followup and last_project_ids:
            # FOLLOW-UP: Reuse previous projects
            logger.info(f"Follow-up detected - reusing {len(last_project_ids)} projects")
            return self.search.search_by_project_ids(
                last_project_ids, include_transactions, include_listings
            )
        
        else:
            # NEW QUERY: Fresh search
            logger.info("New independent query")
            return self.search.search(
                query, top_k, threshold, include_transactions, include_listings
            )
    
    def _generate_response(self, query: str, context: str) -> str:
        """Generate response using Claude with rich context (non-streaming)."""
        try:
            user_message = self._build_user_message(query, context)
            request = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 1200,
                "system": self._get_system_prompt(),
                "messages": [{"role": "user", "content": user_message}],
                "temperature": 0.3
            }
            
            response = self.bedrock.invoke_model(
                modelId=self.model_id,
                body=json.dumps(request)
            )
            
            result = json.loads(response['body'].read())
            
            if 'content' in result and result['content']:
                return result['content'][0]['text']
            
            return "Sorry, I couldn't generate a response."
            
        except Exception as e:
            logger.error(f"Claude error: {e}")
            return f"Error generating response: {str(e)}"
    
    
    def chat(
        self, 
        query: str, 
        top_k: int = None,
        threshold: float = 0.3,
        include_transactions: bool = True,
        include_listings: bool = True
    ) -> Dict:
        """
        Main chat function with hybrid search and enhanced context.
        
        Args:
            query: User query
            top_k: Number of projects to retrieve (auto-detected if None)
            threshold: Similarity threshold
            include_transactions: Whether to fetch transaction data
            include_listings: Whether to fetch listing data
            
        Returns:
            Dict with response and metadata
        """
        logger.info(f"Enhanced chat query: {query}")
        
        # Prepare search parameters (DRY)
        top_k, is_followup, is_comparison, new_property, last_project_ids, search_query = \
            self._prepare_search_params(query, top_k)
        
        # Execute search (DRY) - use search_query (may be reconstructed from context)
        results = self._execute_search(
            search_query, top_k, threshold, is_followup, is_comparison,
            new_property, last_project_ids, include_transactions, include_listings
        )
        
        projects = results.get('projects', [])
        no_results_message = results.get('no_results_message')
        
        # If no results and we have a specific message, return it
        if not projects and no_results_message:
            # Save to memory
            self.memory.add_turn(
                user_query=query,
                assistant_response=no_results_message,
                metadata={'projects_found': 0, 'no_results': True}
            )
            return {
                'response': no_results_message,
                'projects': [],
                'data_summary': {'transactions': 0, 'listings': 0}
            }
        
        # Format rich context
        context = self._format_context(projects)
        
        # Generate response
        response = self._generate_response(query, context)
        
        # Count total data points
        total_transactions = sum(len(p.get('transactions', [])) for p in projects)
        total_listings = sum(len(p.get('listings', [])) for p in projects)
        
        # Save to conversation memory
        project_ids = [p.get('project_id') or p.get('project_dwid') for p in projects]
        self.memory.add_turn(
            user_query=query,
            assistant_response=response,
            metadata={
                'projects_found': len(projects),
                'transactions': total_transactions,
                'listings': total_listings,
                'project_ids': project_ids  # Store for follow-ups
            }
        )
        
        return {
            'response': response,
            'projects_found': len(projects),
            'projects': projects,
            'data_summary': {
                'transactions': total_transactions,
                'listings': total_listings,
                'enriched': results.get('enriched', {})
            },
            'query_debug': results.get('query_debug', [])  # Include debug info
        }
    
    def chat_stream(
        self, 
        query: str, 
        top_k: int = None,  # Auto-detect based on query type
        threshold: float = 0.3,
        include_transactions: bool = True,
        include_listings: bool = True
    ):
        """
        Streaming version of chat for real-time responses.
        Yields response text chunks and metadata.
        
        Args:
            query: User query
            top_k: Number of projects to retrieve (auto-detected if None)
            threshold: Similarity threshold
            include_transactions: Whether to fetch transaction data
            include_listings: Whether to fetch listing data
            
        Yields:
            Tuple of (chunk_text, metadata_dict) or just chunk_text
        """
        logger.info(f"Enhanced chat query (streaming): {query}")
        
        # Prepare search parameters (DRY)
        top_k, is_followup, is_comparison, new_property, last_project_ids, search_query = \
            self._prepare_search_params(query, top_k)
        
        # Execute search (DRY) - use search_query (may be reconstructed from context)
        results = self._execute_search(
            search_query, top_k, threshold, is_followup, is_comparison,
            new_property, last_project_ids, include_transactions, include_listings
        )
        
        # Delegate to streaming handler
        yield from self.streaming.chat_stream(
            query=query,
            search_results=results,
            memory_handler=self.memory,
            format_context_fn=self._format_context,
            build_message_fn=self._build_user_message,
            get_system_prompt_fn=self._get_system_prompt
        )
    
    def clear_conversation(self):
        """Clear conversation history and start fresh."""
        self.memory.clear_context()
        logger.info("Conversation context cleared")
    
    def get_conversation_summary(self) -> Dict:
        """Get summary of current conversation."""
        return self.memory.get_summary()
    
    def list_conversations(self, limit: int = 10) -> List[Dict]:
        """List recent conversation sessions."""
        return self.memory.list_sessions(limit)
    
    def load_conversation(self, session_id: str) -> bool:
        """Load a previous conversation session."""
        return self.memory.load_conversation(session_id)
    
    def market_analysis(self, query: str, top_k: int = 10) -> str:
        """
        Specialized function for market analysis queries.
        Provides aggregated insights across multiple properties.
        """
        logger.info(f"Market analysis query: {query}")
        
        # Get market summary
        summary = self.search.get_market_summary(query, top_k=top_k)
        
        # Format for Claude
        context = f"""Market Analysis Data:

Query: {summary.get('query', query)}
Projects Analyzed: {summary.get('projects_found', 0)}
Total Transactions: {summary.get('total_transactions', 0)}
Total Active Listings: {summary.get('total_listings', 0)}
"""
        
        market_stats = summary.get('market_stats', {})
        if market_stats:
            context += f"""
Market Statistics:
- Average Price: ${market_stats.get('avg_price', 0):,.0f}
- Median Price: ${market_stats.get('median_price', 0):,.0f}
- Price Range: ${market_stats.get('min_price', 0):,.0f} - ${market_stats.get('max_price', 0):,.0f}
- Total Volume: ${market_stats.get('total_volume', 0):,.0f}
"""
        
        # Generate market insights
        system_prompt = """You are a real estate market analyst for Singapore.
Provide clear market insights based on the aggregated data. Focus on trends, patterns, and actionable intelligence."""
        
        user_message = f"""{context}

User question: {query}

Provide a market analysis addressing the question above."""
        
        try:
            request = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 1000,
                "system": system_prompt,
                "messages": [{"role": "user", "content": user_message}],
                "temperature": 0.5
            }
            
            response = self.bedrock.invoke_model(
                modelId=self.model_id,
                body=json.dumps(request)
            )
            
            result = json.loads(response['body'].read())
            
            if 'content' in result and result['content']:
                return result['content'][0]['text']
            
            return "Unable to generate market analysis."
            
        except Exception as e:
            logger.error(f"Market analysis error: {e}")
            return f"Error: {str(e)}"


def run_enhanced_chatbot():
    """Interactive enhanced chatbot."""
    print("="*70)
    print("🏠 ENHANCED PROPERTY CHATBOT")
    print("   With Transaction & Listing Data")
    print("="*70)
    print("\nInitializing...\n")
    
    chatbot = EnhancedRAGChatbot()
    print("✓ Ready! Type 'quit' to exit, 'market' for market analysis\n")
    
    while True:
        query = input("You: ").strip()
        if query.lower() in ['quit', 'exit', 'q']:
            print("\nGoodbye!")
            break
        if not query:
            continue
        
        print("\n🤔 Analyzing...")
        
        if query.lower().startswith('market '):
            # Market analysis mode
            result = chatbot.market_analysis(query[7:])
            print(f"\n📊 Market Analysis:\n{result}\n")
        else:
            # Regular chat mode
            result = chatbot.chat(query)
            print(f"\nAssistant: {result['response']}")
            
            summary = result.get('data_summary', {})
            print(f"\n📊 Data: {result['projects_found']} projects, "
                  f"{summary.get('transactions', 0)} transactions, "
                  f"{summary.get('listings', 0)} listings\n")
        
        print("="*70 + "\n")


if __name__ == "__main__":
    run_enhanced_chatbot()
