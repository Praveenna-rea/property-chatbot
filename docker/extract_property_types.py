#!/usr/bin/env python3
"""
Extract all unique property types from the database
for accurate property type classification
"""
import sys
sys.path.insert(0, '/app')

from utils.database import DBConnectionPool
import json

db = DBConnectionPool()

print("\n" + "="*80)
print("EXTRACTING PROPERTY TYPES FROM DATABASE")
print("="*80)

# Query 1: Property types from embeddings (metadata)
query1 = """
SELECT DISTINCT metadata->>'property_type' as property_type, COUNT(*) as count
FROM ai_app.project_embeddings
WHERE metadata->>'property_type' IS NOT NULL
GROUP BY metadata->>'property_type'
ORDER BY count DESC
"""

results1 = db.execute_query(query1)

print(f"\n{'='*80}")
print(f"PROPERTY TYPES FROM EMBEDDINGS: {len(results1)}")
print(f"{'='*80}")
for row in results1:
    print(f"  {row['property_type']:<30} ({row['count']:>5} projects)")

# Query 2: Property types from transactions
query2 = """
SELECT DISTINCT property_type, COUNT(*) as count
FROM ai_app.transacted_summary_formatted_prod_sg
WHERE property_type IS NOT NULL
  AND country_code = 'SG'
GROUP BY property_type
ORDER BY count DESC
"""

results2 = db.execute_query(query2)

print(f"\n{'='*80}")
print(f"PROPERTY TYPES FROM TRANSACTIONS: {len(results2)}")
print(f"{'='*80}")
for row in results2:
    print(f"  {row['property_type']:<30} ({row['count']:>7} transactions)")

# Query 3: Property types from commercial transactions
query3 = """
SELECT DISTINCT property_type, COUNT(*) as count
FROM ai_app.transacted_commercial_summary_formatted_prod_sg
WHERE property_type IS NOT NULL
  AND country_code = 'SG'
GROUP BY property_type
ORDER BY count DESC
"""

results3 = db.execute_query(query3)

print(f"\n{'='*80}")
print(f"PROPERTY TYPES FROM COMMERCIAL TRANSACTIONS: {len(results3)}")
print(f"{'='*80}")
for row in results3:
    print(f"  {row['property_type']:<30} ({row['count']:>7} transactions)")

# Query 4: Property types from listings
query4 = """
SELECT DISTINCT property_type, COUNT(*) as count
FROM ai_app.listed_summary_prod_sg
WHERE property_type IS NOT NULL
  AND country_code = 'SG'
GROUP BY property_type
ORDER BY count DESC
"""

results4 = db.execute_query(query4)

print(f"\n{'='*80}")
print(f"PROPERTY TYPES FROM LISTINGS: {len(results4)}")
print(f"{'='*80}")
for row in results4:
    print(f"  {row['property_type']:<30} ({row['count']:>7} listings)")

# Combine all unique property types
all_types = set()
for row in results1:
    if row['property_type']:
        all_types.add(row['property_type'].lower())
for row in results2:
    if row['property_type']:
        all_types.add(row['property_type'].lower())
for row in results3:
    if row['property_type']:
        all_types.add(row['property_type'].lower())
for row in results4:
    if row['property_type']:
        all_types.add(row['property_type'].lower())

# Categorize property types
residential = []
commercial = []
landed = []
hdb = []
other = []

for ptype in sorted(all_types):
    ptype_lower = ptype.lower()
    
    # HDB types
    if 'hdb' in ptype_lower or 'executive' in ptype_lower or 'dbss' in ptype_lower:
        hdb.append(ptype)
    # Landed types
    elif any(x in ptype_lower for x in ['bungalow', 'terrace', 'semi-detached', 'detached', 'landed', 'townhouse', 'cluster']):
        landed.append(ptype)
    # Commercial types
    elif any(x in ptype_lower for x in ['commercial', 'office', 'retail', 'shop', 'industrial', 'warehouse', 'factory', 'hotel']):
        commercial.append(ptype)
    # Residential types
    elif any(x in ptype_lower for x in ['condo', 'apartment', 'flat', 'residence', 'studio', 'penthouse', 'loft']):
        residential.append(ptype)
    else:
        other.append(ptype)

print(f"\n{'='*80}")
print(f"CATEGORIZED PROPERTY TYPES")
print(f"{'='*80}")

print(f"\nHDB ({len(hdb)}):")
for ptype in hdb:
    print(f"  - {ptype}")

print(f"\nRESIDENTIAL ({len(residential)}):")
for ptype in residential:
    print(f"  - {ptype}")

print(f"\nLANDED ({len(landed)}):")
for ptype in landed:
    print(f"  - {ptype}")

print(f"\nCOMMERCIAL ({len(commercial)}):")
for ptype in commercial:
    print(f"  - {ptype}")

print(f"\nOTHER ({len(other)}):")
for ptype in other:
    print(f"  - {ptype}")

# Generate Python code
print(f"\n{'='*80}")
print("PYTHON CODE FOR PROPERTY TYPE MAPPING")
print(f"{'='*80}")

print("""
PROPERTY_TYPE_MAPPING = {
    # HDB Types""")
for ptype in hdb:
    print(f"    '{ptype}': 'hdb',")

print("""
    # Residential Types""")
for ptype in residential:
    print(f"    '{ptype}': 'condo',")

print("""
    # Landed Types""")
for ptype in landed:
    print(f"    '{ptype}': 'landed',")

print("""
    # Commercial Types""")
for ptype in commercial:
    print(f"    '{ptype}': 'commercial',")

print("""}
""")

# Save to file
output = {
    'all_types': sorted(all_types),
    'hdb': hdb,
    'residential': residential,
    'landed': landed,
    'commercial': commercial,
    'other': other
}

with open('/app/extracted_property_types.json', 'w') as f:
    json.dump(output, f, indent=2)

print(f"\n✅ Saved to /app/extracted_property_types.json")
print(f"\nTotal unique property types: {len(all_types)}")
