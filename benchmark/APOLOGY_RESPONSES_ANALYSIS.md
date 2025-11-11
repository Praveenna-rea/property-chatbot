# Apology Responses Analysis - V2 Chatbot
## Comprehensive Analysis of Failed Queries and Improvement Areas

**Date**: 2025-11-07  
**Source**: benchmark_results_20251107_000222.xlsx  
**Total Questions**: 100  
**Apology Responses**: 33 (33.0%)

---

## Executive Summary

Out of 100 benchmark questions, **33 questions (33%)** resulted in apology responses where the chatbot could not provide satisfactory answers. This analysis identifies the root causes and provides actionable recommendations for improvement.

### Critical Finding
The majority of failures are due to **missing metadata fields** in the database, not algorithmic issues with the vector search or LLM.

---

## 📊 Issue Categories Breakdown

### 1. **Unit Type Data Missing** - 14 occurrences (42.4%)
**Problem**: Questions about specific bedroom counts, unit configurations, or unit types cannot be answered.

**Root Cause**: 
- Unit configuration details (1BR, 2BR, 3BR, etc.) not available in metadata
- `bedroom_count` or `unit_type` fields missing or not populated

**Example Questions**:
- "What are the transaction volumes for 3-bedroom units across all districts in 2023?"
- "Compare transaction volumes for 3-bedroom versus 4-bedroom condos in 2024"
- "Show me transactions for corner units in Marina One"

**Impact**: HIGH - Many user queries involve bedroom counts

**Solution Required**:
```sql
-- Add to project_embeddings metadata
ALTER TABLE ai_app.project_embeddings 
ADD COLUMN IF NOT EXISTS unit_types JSONB;

-- Populate with structure like:
{
  "1BR": {"count": 50, "avg_size_sqft": 500},
  "2BR": {"count": 100, "avg_size_sqft": 750},
  "3BR": {"count": 80, "avg_size_sqft": 1000}
}
```

**Priority**: 🔴 CRITICAL

---

### 2. **View/Orientation Data Missing** - 13 occurrences (39.4%)
**Problem**: Questions about views (pool view, sea view, unblocked view) cannot be answered.

**Root Cause**: 
- View quality and orientation not tracked in metadata
- No field for `view_type`, `facing_direction`, or `view_quality`

**Example Questions**:
- "Show me transactions for units with pool view in Marina Bay"
- "Analyze the price premium for units with unblocked views versus those with partial or blocked views in District 9"

**Impact**: MEDIUM-HIGH - Premium properties often queried by view

**Solution Required**:
```sql
-- Add view information to metadata
{
  "view_type": ["sea", "city", "pool", "garden"],
  "view_quality": "unblocked",
  "facing": "south"
}
```

**Priority**: 🟠 HIGH

---

### 3. **General Data Availability** - 11 occurrences (33.3%)
**Problem**: Generic "no data available" responses for various queries.

**Root Cause**: 
- Insufficient data in database for specific queries
- Data exists but not properly indexed or searchable
- Temporal data gaps (e.g., specific date ranges)

**Example Questions**:
- "What are the average prices in RCR region?"
- "Show me subsale transactions in 2023"

**Impact**: MEDIUM - Varies by query type

**Solution Required**:
- Audit data completeness
- Ensure all transaction types are captured
- Add region classification to metadata

**Priority**: 🟠 HIGH

---

### 4. **Tenure Data Missing** - 9 occurrences (27.3%)
**Problem**: Questions about freehold vs leasehold cannot be answered.

**Root Cause**: 
- Tenure information not in metadata
- No `tenure_type` or `lease_remaining` fields

**Example Questions**:
- "Compare leasehold vs freehold prices in District 15"
- "Compare the capital appreciation of freehold versus 99-year leasehold properties in District 10"

**Impact**: MEDIUM - Important for investment decisions

**Solution Required**:
```sql
-- Add tenure to metadata
{
  "tenure_type": "freehold" | "leasehold" | "999-year",
  "lease_remaining_years": 95,
  "lease_start_date": "2010-01-01"
}
```

**Priority**: 🟠 HIGH

---

### 5. **Floor Data Missing** - 6 occurrences (18.2%)
**Problem**: Questions about specific floors or floor-level analysis cannot be answered.

**Root Cause**: 
- Floor/level information not in metadata
- Transaction data may have floor info but not aggregated in embeddings

**Example Questions**:
- "Give me all transactions for Stirling Residences from floors 30 and above"
- "Which floor level at The Interlace has seen the highest price appreciation in the last 2 years?"

**Impact**: MEDIUM - Important for high-rise properties

**Solution Required**:
```sql
-- Add floor information to metadata
{
  "floor_range": {"min": 1, "max": 50},
  "total_floors": 50,
  "floor_distribution": {
    "low": {"floors": "1-10", "unit_count": 40},
    "mid": {"floors": "11-30", "unit_count": 80},
    "high": {"floors": "31-50", "unit_count": 80}
  }
}
```

**Priority**: 🟡 MEDIUM

---

### 6. **POI/Amenities Data Missing** - 5 occurrences (15.2%)
**Problem**: Questions about nearby amenities, MRT, schools cannot be answered.

**Root Cause**: 
- POI data not integrated into database
- No proximity information to key landmarks

**Example Questions**:
- "Show me 2 bedroom condos for rent along Circle Line"
- "Show private condo transactions near Great World MRT that happened after January 2025"

**Impact**: HIGH - Very common user query pattern

**Solution Required**:
```sql
-- Add POI data to metadata
{
  "nearby_mrt": [
    {"name": "Orchard MRT", "line": "NS", "distance_m": 500}
  ],
  "nearby_schools": [
    {"name": "Raffles Girls School", "distance_m": 800}
  ],
  "amenities": ["mall", "park", "supermarket"]
}
```

**Priority**: 🟠 HIGH (but requires external data source)

---

### 7. **Predictive Analysis** - 2 occurrences (6.1%)
**Problem**: Questions asking for predictions or forecasts.

**Root Cause**: 
- Predictive capabilities not implemented
- Chatbot is designed for historical data, not forecasting

**Example Questions**:
- "What will be the price trend for District 10 in 2025?"

**Impact**: LOW - Out of scope for current system

**Solution Required**:
- Clearly communicate limitations in system prompt
- Suggest alternative phrasing (e.g., "recent trends" instead of "future predictions")

**Priority**: 🟢 LOW (design limitation, not a bug)

---

### 8. **Temporal Analysis** - 1 occurrence (3.0%)
**Problem**: Complex time-series analysis queries.

**Root Cause**: 
- Time-series aggregation may be limited
- Trend analysis requires more sophisticated processing

**Example Questions**:
- "How have HDB prices in Tampines changed over the last year?"

**Impact**: LOW - Most temporal queries work fine

**Solution Required**:
- Enhance query analyzer to better detect temporal patterns
- Improve data aggregation for time-series queries

**Priority**: 🟢 LOW

---

### 9. **Granular Location Data** - 1 occurrence (3.0%)
**Problem**: Street-level or very specific location queries.

**Root Cause**: 
- Location data may be at project level, not street level
- Address parsing may be incomplete

**Impact**: LOW - Rare occurrence

**Solution Required**:
- Ensure full address in metadata
- Add street name indexing

**Priority**: 🟢 LOW

---

## 🎯 Prioritized Action Plan

### Phase 1: Critical Fixes (Weeks 1-2)
**Priority**: 🔴 CRITICAL

1. **Add Unit Type Data**
   - Extract bedroom counts from transaction data
   - Populate `unit_types` in metadata
   - Update embeddings with unit configuration info
   - **Impact**: Fixes 42.4% of apology responses

2. **Add View/Orientation Data**
   - Source view information from listings
   - Add `view_type` and `facing` to metadata
   - **Impact**: Fixes 39.4% of apology responses

3. **Add Tenure Information**
   - Extract tenure from property records
   - Add `tenure_type` and `lease_remaining` to metadata
   - **Impact**: Fixes 27.3% of apology responses

**Expected Result**: Reduce apology rate from 33% to ~10%

---

### Phase 2: High-Value Enhancements (Weeks 3-4)
**Priority**: 🟠 HIGH

4. **Integrate POI Data**
   - Source MRT, school, mall proximity data
   - Add to metadata with distances
   - **Impact**: Fixes 15.2% + enables new query types

5. **Add Floor-Level Data**
   - Extract floor info from transactions
   - Aggregate by floor ranges
   - **Impact**: Fixes 18.2% of apology responses

6. **Audit Data Completeness**
   - Identify gaps in transaction data
   - Ensure all regions/districts covered
   - Add region classification
   - **Impact**: Fixes 33.3% general data issues

---

### Phase 3: Nice-to-Have (Weeks 5-6)
**Priority**: 🟡 MEDIUM

7. **Enhance Temporal Analysis**
   - Improve time-series aggregation
   - Add trend detection algorithms

8. **Better Error Messages**
   - More specific apology messages
   - Suggest alternative queries
   - Guide users to available data

---

## 📈 Expected Improvements

### Current State
- **Apology Rate**: 33% (33/100 questions)
- **Success Rate**: 67%

### After Phase 1 (Critical Fixes)
- **Projected Apology Rate**: ~10%
- **Projected Success Rate**: ~90%
- **Questions Fixed**: ~23 out of 33

### After Phase 2 (High-Value Enhancements)
- **Projected Apology Rate**: ~5%
- **Projected Success Rate**: ~95%
- **Questions Fixed**: ~30 out of 33

### After Phase 3 (Nice-to-Have)
- **Projected Apology Rate**: ~2-3%
- **Projected Success Rate**: ~97-98%

---

## 🔧 Technical Implementation Guide

### 1. Database Schema Updates

```sql
-- Add new metadata fields to project_embeddings
ALTER TABLE ai_app.project_embeddings 
ADD COLUMN IF NOT EXISTS enhanced_metadata JSONB;

-- Update with comprehensive metadata structure
UPDATE ai_app.project_embeddings
SET enhanced_metadata = jsonb_build_object(
    'unit_types', (
        -- Aggregate from transactions
        SELECT jsonb_object_agg(
            bedroom_count::text,
            jsonb_build_object(
                'count', COUNT(*),
                'avg_size_sqft', AVG(size_sqft),
                'avg_psf', AVG(price_psf)
            )
        )
        FROM transactions
        WHERE project_id = project_embeddings.project_dwid
        GROUP BY bedroom_count
    ),
    'tenure', (
        SELECT jsonb_build_object(
            'type', tenure_type,
            'lease_remaining', lease_years
        )
        FROM properties
        WHERE project_id = project_embeddings.project_dwid
        LIMIT 1
    ),
    'views', (
        -- From listings or property details
        SELECT jsonb_agg(DISTINCT view_type)
        FROM listings
        WHERE project_id = project_embeddings.project_dwid
    )
);
```

### 2. Vector Search Updates

```python
# Update search.py to filter by new metadata fields

def search(self, query: str, unit_type: str = None, tenure: str = None, 
           view_type: str = None, floor_range: tuple = None, **kwargs):
    """Enhanced search with new filters"""
    
    where_clauses = []
    
    # Unit type filter
    if unit_type:
        where_clauses.append(
            f"enhanced_metadata->'unit_types' ? '{unit_type}'"
        )
    
    # Tenure filter
    if tenure:
        where_clauses.append(
            f"enhanced_metadata->'tenure'->>'type' = '{tenure}'"
        )
    
    # View filter
    if view_type:
        where_clauses.append(
            f"enhanced_metadata->'views' @> '[{view_type}]'::jsonb"
        )
    
    # Floor range filter
    if floor_range:
        min_floor, max_floor = floor_range
        where_clauses.append(
            f"(enhanced_metadata->'floor_range'->>'min')::int <= {max_floor} AND "
            f"(enhanced_metadata->'floor_range'->>'max')::int >= {min_floor}"
        )
    
    # ... rest of search logic
```

### 3. Query Analyzer Updates

```python
# Update query_analyzer.py to extract new entities

def extract_unit_type(self, query: str) -> str:
    """Extract bedroom count from query"""
    patterns = [
        r'(\d+)[-\s]?(bed|br|bedroom)',
        r'(studio|one|two|three|four|five)[-\s]?(bed|br|bedroom)'
    ]
    # ... implementation
    
def extract_tenure(self, query: str) -> str:
    """Extract tenure type from query"""
    if re.search(r'\bfreehold\b', query, re.I):
        return 'freehold'
    if re.search(r'\bleasehold\b|\b99[-\s]?year\b', query, re.I):
        return 'leasehold'
    return None

def extract_view_type(self, query: str) -> str:
    """Extract view preference from query"""
    view_keywords = {
        'sea': ['sea view', 'ocean view', 'waterfront'],
        'city': ['city view', 'skyline'],
        'pool': ['pool view', 'poolside'],
        'garden': ['garden view', 'greenery']
    }
    # ... implementation
```

---

## 📋 Data Collection Requirements

### Required Data Sources

1. **Unit Type Data**
   - Source: Transaction records
   - Fields: `bedroom_count`, `unit_type`, `size_sqft`
   - Effort: LOW (data exists, needs aggregation)

2. **Tenure Data**
   - Source: URA property database / title deeds
   - Fields: `tenure_type`, `lease_start_date`, `lease_years`
   - Effort: MEDIUM (may need external API)

3. **View/Orientation Data**
   - Source: Listing descriptions, property brochures
   - Fields: `view_type`, `facing_direction`, `view_quality`
   - Effort: MEDIUM-HIGH (may need ML to extract from text)

4. **POI Data**
   - Source: OneMap API, Google Places API
   - Fields: MRT stations, schools, malls with distances
   - Effort: MEDIUM (external API integration)

5. **Floor Data**
   - Source: Transaction records
   - Fields: `floor_number`, `floor_range`
   - Effort: LOW (data exists in transactions)

---

## 📊 Success Metrics

### Key Performance Indicators (KPIs)

1. **Apology Rate**
   - Current: 33%
   - Target: <5%
   - Measurement: % of responses containing "I apologise"

2. **Data Coverage**
   - Unit Types: Target 95% of projects
   - Tenure: Target 100% of projects
   - Views: Target 70% of projects (where applicable)
   - POI: Target 100% of projects

3. **Query Success Rate**
   - Current: 67%
   - Target: >95%
   - Measurement: % of queries with satisfactory answers

4. **User Satisfaction**
   - Measure through feedback
   - Target: >4.5/5.0 rating

---

## 🔍 Detailed Question-by-Question Analysis

See `apology_responses_analysis.xlsx` for:
- Complete list of all 33 apology responses
- Full question text
- Full response text
- Categorized issues
- Root causes
- Recommended fixes

---

## 📝 Conclusion

The V2 chatbot's 33% apology rate is primarily due to **missing metadata**, not algorithmic failures. The vector search and LLM components are working well.

**Key Takeaway**: Focus on data enrichment rather than algorithm changes.

**Recommended Approach**:
1. Start with Phase 1 (unit types, views, tenure) - **highest ROI**
2. Monitor improvement in apology rate
3. Proceed to Phase 2 based on user feedback
4. Continuously audit and improve data quality

**Timeline**: 4-6 weeks to achieve <5% apology rate

---

**Generated**: 2025-11-07  
**Analysis Tool**: `analyze_apology_responses.py`  
**Data Source**: `benchmark_results_20251107_000222.xlsx`  
**Output Files**: 
- `apology_responses_analysis.xlsx` (detailed breakdown)
- `APOLOGY_RESPONSES_ANALYSIS.md` (this document)
