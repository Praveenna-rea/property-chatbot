"""
Extract all unique project names from vector database
This will help improve AI parser accuracy for project name recognition
"""
import psycopg2
import json
from collections import Counter
import re

# Database connection (use Docker host or read from config)
import os

# Try to read from aws_config.json
try:
    with open('aws_config.json', 'r') as f:
        config = json.load(f)
        db_config = config.get('database', {})
        host = db_config.get('host', 'localhost')
        port = db_config.get('port', 5432)
        database = db_config.get('database', 'property_chatbot')
        user = db_config.get('user', 'postgres')
        password = db_config.get('password', 'postgres')
except:
    # Fallback to environment or defaults
    host = os.getenv('DB_HOST', 'localhost')
    port = int(os.getenv('DB_PORT', 5432))
    database = os.getenv('DB_NAME', 'property_chatbot')
    user = os.getenv('DB_USER', 'postgres')
    password = os.getenv('DB_PASSWORD', 'postgres')

print(f"Connecting to database at {host}:{port}...")
conn = psycopg2.connect(
    host=host,
    port=port,
    database=database,
    user=user,
    password=password
)

cursor = conn.cursor()

print("=" * 80)
print("EXTRACTING PROJECT NAMES FROM VECTOR DATABASE")
print("=" * 80)

# Query 1: Get all unique project names from embeddings table
print("\n1. Extracting from embeddings table...")
cursor.execute("""
    SELECT DISTINCT 
        metadata->>'project_name' as project_name,
        metadata->>'property_type' as property_type,
        COUNT(*) as count
    FROM embeddings
    WHERE metadata->>'project_name' IS NOT NULL
    GROUP BY metadata->>'project_name', metadata->>'property_type'
    ORDER BY count DESC
    LIMIT 500
""")

projects = cursor.fetchall()
print(f"   Found {len(projects)} unique projects")

# Analyze project name patterns
print("\n2. Analyzing project name patterns...")

patterns = {
    'the_prefix': [],
    'one_prefix': [],
    'at_symbol': [],
    'residences_suffix': [],
    'peak_suffix': [],
    'bay_suffix': [],
    'towers_suffix': [],
    'court_suffix': [],
    'gardens_suffix': [],
    'heights_suffix': [],
    'ville_suffix': [],
    'single_word': [],
    'blk_prefix': [],
    'numbered': [],
    'other': []
}

property_type_counts = Counter()

for project_name, property_type, count in projects:
    if not project_name or project_name.strip() == '':
        continue
    
    name_lower = project_name.lower().strip()
    property_type_counts[property_type] += 1
    
    # Pattern detection
    if name_lower.startswith('the '):
        patterns['the_prefix'].append((project_name, property_type, count))
    elif name_lower.startswith('one '):
        patterns['one_prefix'].append((project_name, property_type, count))
    elif '@' in name_lower or ' @ ' in name_lower:
        patterns['at_symbol'].append((project_name, property_type, count))
    elif 'residences' in name_lower or 'residence' in name_lower:
        patterns['residences_suffix'].append((project_name, property_type, count))
    elif 'peak' in name_lower:
        patterns['peak_suffix'].append((project_name, property_type, count))
    elif 'bay' in name_lower:
        patterns['bay_suffix'].append((project_name, property_type, count))
    elif 'towers' in name_lower or 'tower' in name_lower:
        patterns['towers_suffix'].append((project_name, property_type, count))
    elif 'court' in name_lower:
        patterns['court_suffix'].append((project_name, property_type, count))
    elif 'gardens' in name_lower or 'garden' in name_lower:
        patterns['gardens_suffix'].append((project_name, property_type, count))
    elif 'heights' in name_lower or 'height' in name_lower:
        patterns['heights_suffix'].append((project_name, property_type, count))
    elif 'ville' in name_lower:
        patterns['ville_suffix'].append((project_name, property_type, count))
    elif name_lower.startswith('blk ') or name_lower.startswith('block '):
        patterns['blk_prefix'].append((project_name, property_type, count))
    elif re.search(r'^\d+[a-z]?\s+', name_lower):
        patterns['numbered'].append((project_name, property_type, count))
    elif len(name_lower.split()) == 1:
        patterns['single_word'].append((project_name, property_type, count))
    else:
        patterns['other'].append((project_name, property_type, count))

# Print pattern analysis
print("\n3. PROJECT NAME PATTERNS:")
print("=" * 80)

for pattern_name, pattern_list in patterns.items():
    if len(pattern_list) > 0:
        print(f"\n{pattern_name.upper().replace('_', ' ')} ({len(pattern_list)} projects):")
        # Show top 20 examples
        for i, (name, ptype, count) in enumerate(pattern_list[:20], 1):
            print(f"   {i:2d}. {name:50s} | {ptype:20s} | {count:3d} records")
        if len(pattern_list) > 20:
            print(f"   ... and {len(pattern_list) - 20} more")

# Print property type distribution
print("\n4. PROPERTY TYPE DISTRIBUTION:")
print("=" * 80)
for ptype, count in property_type_counts.most_common(30):
    print(f"   {ptype:30s}: {count:4d} projects")

# Extract top 100 most common projects
print("\n5. TOP 100 MOST COMMON PROJECTS:")
print("=" * 80)
top_projects = sorted(projects, key=lambda x: x[2], reverse=True)[:100]
for i, (name, ptype, count) in enumerate(top_projects, 1):
    print(f"   {i:3d}. {name:50s} | {ptype:20s} | {count:4d} records")

# Generate AI prompt examples
print("\n6. GENERATING AI PROMPT EXAMPLES:")
print("=" * 80)

# Select diverse examples for AI prompt
ai_examples = []

# Top projects from each pattern
for pattern_name, pattern_list in patterns.items():
    if len(pattern_list) > 0 and pattern_name not in ['blk_prefix', 'numbered', 'other']:
        # Take top 3 from each pattern
        for name, ptype, count in pattern_list[:3]:
            ai_examples.append(name)

print("\nSuggested AI Prompt Examples:")
print("-" * 80)
for i, example in enumerate(ai_examples[:50], 1):
    print(f'"{example.lower()}" → {{"entities": ["{example.lower()}"], "query_type": "simple_search"}}')

# Generate pattern rules for AI
print("\n7. PATTERN RULES FOR AI PROMPT:")
print("=" * 80)
print("""
PROJECT NAME PATTERNS (from database analysis):
- "The [Name]": The Sail, The Duo, The Anchorage, The Peak, The Interlace, The Pinnacle
- "One [Name]": One Pearl Bank, One Shenton, One Raffles Place, One North
- "[Name]@[Location]": Pinnacle@Duxton, Sky@Eleven, Marina@Keppel Bay
- "[Name] Residences": Marina Bay Residences, Shenton Bay Residences, Keppel Bay Residences
- "[Name] Peak": Queens Peak, Reflections at Keppel Bay
- "[Name] Bay": Shenton Bay, Marina Bay, Keppel Bay
- "[Name] Towers": Pearl Bank Towers, Golden Mile Tower
- "[Name] Court": Dover Court, Tanglin Court
- "[Name] Gardens": Botanic Gardens, Dover Gardens
- "[Name] Heights": Dover Heights, Pasir Ris Heights
- "[Name] Ville": Dover Ville, Pasir Ris Ville
- Single word: Sail, Duo, Anchorage, Interlace, Pinnacle
""")

# Save to JSON for reference
output = {
    'total_projects': len(projects),
    'patterns': {k: len(v) for k, v in patterns.items()},
    'property_types': dict(property_type_counts.most_common()),
    'top_100_projects': [
        {'name': name, 'type': ptype, 'count': count}
        for name, ptype, count in top_projects
    ],
    'ai_examples': ai_examples[:50]
}

with open('project_names_analysis.json', 'w') as f:
    json.dump(output, f, indent=2)

print("\n8. SAVED TO: project_names_analysis.json")
print("=" * 80)

cursor.close()
conn.close()

print("\n✅ ANALYSIS COMPLETE!")
print("\nUse the patterns and examples above to enhance the AI parser prompt.")
