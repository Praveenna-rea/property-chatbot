#!/usr/bin/env python3
"""
Extract all unique areas, districts, and locations from the database
for accurate entity classification
"""
import sys
sys.path.insert(0, '/app')

from utils.database import DBConnectionPool
import json
import re

db = DBConnectionPool()

print("\n" + "="*80)
print("EXTRACTING AREAS, DISTRICTS, AND LOCATIONS FROM DATABASE")
print("="*80)

# Query to get all unique locations from metadata
query = """
SELECT DISTINCT metadata->>'location' as location
FROM ai_app.project_embeddings
WHERE metadata->>'location' IS NOT NULL
ORDER BY location
LIMIT 5000
"""

results = db.execute_query(query)

print(f"\nFound {len(results)} unique locations\n")

# Parse districts, areas, and neighborhoods
districts = set()
areas = set()
neighborhoods = set()

for row in results:
    location = row['location']
    if not location:
        continue
    
    # Format: "D01 • Raffles Place • Cecil Street"
    parts = [p.strip() for p in location.split('•')]
    
    if len(parts) >= 1:
        # First part is usually district
        district_part = parts[0].strip()
        if re.match(r'D\d{2}', district_part):
            districts.add(district_part)
    
    if len(parts) >= 2:
        # Second part is area/town
        area = parts[1].strip().lower()
        areas.add(area)
    
    if len(parts) >= 3:
        # Third part is neighborhood/street
        neighborhood = parts[2].strip().lower()
        neighborhoods.add(neighborhood)

print("="*80)
print(f"DISTRICTS FOUND: {len(districts)}")
print("="*80)
for d in sorted(districts):
    print(f"  {d}")

print("\n" + "="*80)
print(f"AREAS/TOWNS FOUND: {len(areas)}")
print("="*80)
for area in sorted(areas)[:50]:  # Show first 50
    print(f"  {area}")

print("\n" + "="*80)
print(f"NEIGHBORHOODS/STREETS FOUND: {len(neighborhoods)}")
print("="*80)
for neighborhood in sorted(neighborhoods)[:50]:  # Show first 50
    print(f"  {neighborhood}")

# Generate Python code for areas list
print("\n" + "="*80)
print("PYTHON CODE FOR AREAS LIST")
print("="*80)

all_locations = sorted(areas.union(neighborhoods))
print("\nsingapore_areas = [")
for i in range(0, len(all_locations), 5):
    batch = all_locations[i:i+5]
    print(f"    {', '.join([repr(loc) for loc in batch])},")
print("]")

print("\n" + "="*80)
print("DISTRICTS LIST")
print("="*80)
print(f"\nDistricts: {sorted(districts)}")

# Save to file
output = {
    'districts': sorted(districts),
    'areas': sorted(areas),
    'neighborhoods': sorted(neighborhoods),
    'all_locations': sorted(areas.union(neighborhoods))
}

with open('/app/extracted_locations.json', 'w') as f:
    json.dump(output, f, indent=2)

print("\n✅ Saved to /app/extracted_locations.json")
