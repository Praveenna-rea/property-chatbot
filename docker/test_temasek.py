#!/usr/bin/env python3
import sys
sys.path.insert(0, '/app')

from utils.search import VectorSearch
import json

vs = VectorSearch()

print("\n" + "="*70)
print("VECTOR SEARCH TEST: 'temasek'")
print("="*70)

results = vs.search('temasek', top_k=10, threshold=0.3)

print(f"\nFound {len(results)} results:\n")

for i, r in enumerate(results, 1):
    metadata = json.loads(r['metadata']) if isinstance(r['metadata'], str) else r['metadata']
    print(f"{i}. {metadata.get('name', 'N/A')}")
    print(f"   Similarity: {r['similarity']:.3f}")
    print(f"   Location: {metadata.get('location', 'N/A')}")
    print()

print("="*70)
print("VECTOR SEARCH TEST: 'rental transactions temasek'")
print("="*70)

results2 = vs.search('rental transactions temasek', top_k=10, threshold=0.3)

print(f"\nFound {len(results2)} results:\n")

for i, r in enumerate(results2[:5], 1):
    metadata = json.loads(r['metadata']) if isinstance(r['metadata'], str) else r['metadata']
    print(f"{i}. {metadata.get('name', 'N/A')}")
    print(f"   Similarity: {r['similarity']:.3f}")
    print()
