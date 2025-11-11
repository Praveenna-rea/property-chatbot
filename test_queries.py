#!/usr/bin/env python3
"""
Test script to verify project name searches
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.enhanced_chatbot import EnhancedRAGChatbot
from utils.logger import get_logger

logger = get_logger()

def test_query(chatbot, query, test_name):
    """Test a single query and report results"""
    print(f"\n{'='*80}")
    print(f"TEST: {test_name}")
    print(f"Query: '{query}'")
    print(f"{'='*80}")
    
    try:
        # Execute search
        result = chatbot.chat(query)
        
        # Extract key metrics
        projects = result.get('projects', [])
        num_projects = len(projects)
        
        total_txns = sum(len(p.get('transactions', [])) for p in projects)
        total_listings = sum(len(p.get('listings', [])) for p in projects)
        
        print(f"\n📊 RESULTS:")
        print(f"   Projects Found: {num_projects}")
        
        if num_projects > 0:
            for i, proj in enumerate(projects, 1):
                text = proj.get('text_content', '')
                similarity = proj.get('similarity', 0)
                txns = len(proj.get('transactions', []))
                listings = len(proj.get('listings', []))
                print(f"   {i}. {text[:80]}... (similarity: {similarity:.3f})")
                print(f"      Transactions: {txns}, Listings: {listings}")
        
        print(f"\n   Total Transactions: {total_txns}")
        print(f"   Total Listings: {total_listings}")
        
        # Check response
        response = result.get('response', '')
        if 'Based on' in response:
            based_on_line = [line for line in response.split('\n') if 'Based on' in line]
            if based_on_line:
                print(f"\n   Chatbot Says: {based_on_line[0].strip()}")
        
        # Success criteria
        if num_projects == 1:
            print(f"\n✅ SUCCESS: Found exactly 1 project (high similarity filter worked!)")
        elif num_projects > 1:
            print(f"\n⚠️  WARNING: Found {num_projects} projects (expected 1 for simple query)")
        else:
            print(f"\n❌ FAILURE: No projects found")
        
        if total_txns > 0:
            print(f"✅ SUCCESS: Found {total_txns} transactions")
        else:
            print(f"⚠️  WARNING: No transactions found")
        
        return num_projects == 1 and total_txns > 0
        
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests"""
    print("\n" + "="*80)
    print("TESTING PROJECT NAME SEARCHES")
    print("="*80)
    
    # Initialize chatbot
    print("\n🔧 Initializing chatbot...")
    chatbot = EnhancedRAGChatbot()
    print("✅ Chatbot initialized")
    
    # Test queries
    tests = [
        ("transactions on one pearl bank", "Test 1: One Pearl Bank"),
        ("goodview gardens", "Test 2: Goodview Gardens"),
        ("queens peak", "Test 3: Queens Peak"),
    ]
    
    results = []
    for query, test_name in tests:
        success = test_query(chatbot, query, test_name)
        results.append((test_name, success))
    
    # Summary
    print(f"\n{'='*80}")
    print("TEST SUMMARY")
    print(f"{'='*80}")
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\n{'='*80}")
    print(f"TOTAL: {passed}/{total} tests passed")
    print(f"{'='*80}\n")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
