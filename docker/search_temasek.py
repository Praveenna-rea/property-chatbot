#!/usr/bin/env python3
import sys
sys.path.insert(0, '/app')

from utils.database import DBConnectionPool
import json

db = DBConnectionPool()

print("\n" + "="*80)
print("SEARCHING FOR 'TEMASEK' IN DATABASE")
print("="*80)

# Search in text_content
query1 = """
SELECT text_content, metadata
FROM ai_app.project_embeddings
WHERE LOWER(text_content) LIKE '%temasek%'
LIMIT 20
"""

results = db.execute_query(query1)

print(f"\nFound {len(results)} projects with 'temasek' in text_content:\n")

for i, row in enumerate(results[:10], 1):
    metadata = json.loads(row['metadata']) if isinstance(row['metadata'], str) else row['metadata']
    print(f"{i}. {metadata.get('name', 'N/A')}")
    print(f"   Location: {metadata.get('location', 'N/A')}")
    print(f"   Text: {row['text_content'][:100]}...")
    print()
