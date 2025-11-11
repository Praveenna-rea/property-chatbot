#!/usr/bin/env python3
import sys
sys.path.insert(0, '/app')

from utils.search import VectorSearch
import json

vs = VectorSearch()

print("\n" + "="*70)
print("VECTOR SEARCH TEST: 'one pearl bank'")
print("="*70)

results = vs.search('one pearl bank', top_k=5, threshold=0.3)

print(f"\nFound {len(results)} results:\n")

for i, r in enumerate(results, 1):
    metadata = json.loads(r['metadata']) if isinstance(r['metadata'], str) else r['metadata']
    print(f"{i}. {metadata.get('name', 'N/A')}")
    print(f"   Similarity: {r['similarity']:.3f}")
    print(f"   Location: {metadata.get('location', 'N/A')}")
    print(f"   Type: {metadata.get('type', 'N/A')}")
    print()

print("="*70)
print("VECTOR SEARCH TEST: '1 pearl bank'")
print("="*70)

results2 = vs.search('1 pearl bank', top_k=5, threshold=0.3)

print(f"\nFound {len(results2)} results:\n")

for i, r in enumerate(results2, 1):
    metadata = json.loads(r['metadata']) if isinstance(r['metadata'], str) else r['metadata']
    print(f"{i}. {metadata.get('name', 'N/A')}")
    print(f"   Similarity: {r['similarity']:.3f}")
    print()

print("="*70)
print("CONCLUSION")
print("="*70)

if results:
    top_meta = json.loads(results[0]['metadata']) if isinstance(results[0]['metadata'], str) else results[0]['metadata']
    top_name = top_meta.get('name', '')
    
    if 'pearl bank' in top_name.lower():
        print(f"✅ SUCCESS: Top result is '{top_name}'")
        print(f"   Similarity: {results[0]['similarity']:.3f}")
        print(f"   This is the correct project!")
    else:
        print(f"❌ ISSUE: Top result is '{top_name}'")
        print(f"   Expected: One Pearl Bank")
else:
    print("❌ No results found")
