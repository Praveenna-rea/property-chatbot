"""
Benchmark Testing Script for New Chatbot
Tests all 100 questions and records responses with metrics
"""
import pandas as pd
import requests
import time
import json
from datetime import datetime

# Configuration
CHATBOT_URL = "http://localhost:8567"  # Streamlit app URL
API_ENDPOINT = f"{CHATBOT_URL}/api/query"  # Adjust if you have a direct API endpoint

def test_question_via_streamlit(question: str, question_num: int) -> dict:
    """
    Test a single question against the chatbot.
    Since we're using Streamlit, we'll need to make HTTP requests.
    """
    print(f"\n{'='*80}")
    print(f"Testing Question {question_num}")
    print(f"{'='*80}")
    print(f"Q: {question}")
    
    result = {
        'response': '',
        'success': 'Fail',
        'projects_found': 0,
        'transactions_count': 0,
        'listings_count': 0,
        'retrieval_time_ms': 0,
        'first_token_time_ms': 0,
        'total_time_seconds': 0,
        'response_length': 0,
        'has_error': False,
        'error_message': ''
    }
    
    start_time = time.time()
    
    try:
        # For now, we'll use a simple approach - you can enhance this
        # to parse Streamlit's response or use the actual API if available
        
        # Since Streamlit doesn't have a direct API, we'll simulate by:
        # 1. Making a request to the chatbot
        # 2. Parsing the response
        
        # Alternative: Use the underlying search functions directly
        # Let's import and use the actual chatbot functions
        import sys
        import os
        parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        sys.path.insert(0, parent_dir)
        
        from utils.hybrid_search import HybridSearch
        from utils.database import Database
        from utils.embedding_service import EmbeddingService
        from utils.vector_search import VectorSearch
        from utils.enhanced_chatbot import EnhancedChatbot
        
        # Initialize services
        db = Database()
        embedding_service = EmbeddingService()
        vector_search = VectorSearch(db, embedding_service)
        hybrid_search = HybridSearch(db, vector_search)
        chatbot = EnhancedChatbot(hybrid_search, db)
        
        # Execute query
        print("Executing query...")
        response_text = ""
        metadata = {}
        
        # Use the chatbot's query method
        for chunk in chatbot.query(question):
            if isinstance(chunk, dict):
                # Metadata chunk
                metadata = chunk
            else:
                # Text chunk
                response_text += chunk
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Extract metrics from metadata
        result['response'] = response_text
        result['response_length'] = len(response_text)
        result['total_time_seconds'] = round(total_time, 2)
        
        if metadata:
            result['projects_found'] = metadata.get('projects_found', 0)
            result['transactions_count'] = metadata.get('transactions_count', 0)
            result['listings_count'] = metadata.get('listings_count', 0)
            result['retrieval_time_ms'] = metadata.get('retrieval_time', 0)
            result['first_token_time_ms'] = metadata.get('first_token_time', 0)
        
        # Determine success
        if response_text and len(response_text) > 50 and not any(err in response_text.lower() for err in ['error', 'failed', 'could not']):
            result['success'] = 'Pass'
        
        print(f"✅ Success: {result['success']}")
        print(f"📊 Projects: {result['projects_found']}, Transactions: {result['transactions_count']}, Listings: {result['listings_count']}")
        print(f"⏱️  Time: {result['total_time_seconds']}s")
        print(f"📝 Response length: {result['response_length']} chars")
        
    except Exception as e:
        end_time = time.time()
        result['total_time_seconds'] = round(end_time - start_time, 2)
        result['has_error'] = True
        result['error_message'] = str(e)
        result['success'] = 'Fail'
        print(f"❌ Error: {e}")
    
    return result

def run_benchmark():
    """Run the full benchmark test suite"""
    print("="*80)
    print("CHATBOT BENCHMARK TEST")
    print("="*80)
    print(f"Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Load questions
    df = pd.read_excel('new_chatbot_benchmark_questions.xlsx')
    print(f"\nLoaded {len(df)} questions")
    
    # Test each question
    results = []
    for idx, row in df.iterrows():
        question_num = row['question_number']
        question = row['question']
        
        # Test the question
        result = test_question_via_streamlit(question, question_num)
        
        # Update row with results
        for key, value in result.items():
            df.at[idx, key] = value
        
        # Save progress after each question (in case of interruption)
        df.to_excel('benchmark_results_in_progress.xlsx', index=False)
        
        # Small delay to avoid overwhelming the system
        time.sleep(1)
    
    # Final save
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = f'benchmark_results_{timestamp}.xlsx'
    df.to_excel(output_file, index=False)
    
    # Print summary
    print("\n" + "="*80)
    print("BENCHMARK COMPLETE")
    print("="*80)
    print(f"End time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"\nResults saved to: {output_file}")
    
    # Calculate statistics
    success_count = len(df[df['success'] == 'Pass'])
    fail_count = len(df[df['success'] == 'Fail'])
    avg_time = df['total_time_seconds'].mean()
    avg_response_length = df['response_length'].mean()
    
    print(f"\n📊 SUMMARY STATISTICS:")
    print(f"   Total questions: {len(df)}")
    print(f"   ✅ Passed: {success_count} ({success_count/len(df)*100:.1f}%)")
    print(f"   ❌ Failed: {fail_count} ({fail_count/len(df)*100:.1f}%)")
    print(f"   ⏱️  Avg time: {avg_time:.2f}s")
    print(f"   📝 Avg response length: {avg_response_length:.0f} chars")
    
    # Category breakdown
    print(f"\n📋 SUCCESS BY CATEGORY:")
    category_stats = df.groupby('category').agg({
        'success': lambda x: f"{(x == 'Pass').sum()}/{len(x)}",
        'total_time_seconds': 'mean'
    }).round(2)
    print(category_stats)
    
    return df

if __name__ == "__main__":
    try:
        results_df = run_benchmark()
        print("\n✅ Benchmark testing completed successfully!")
    except KeyboardInterrupt:
        print("\n\n⚠️  Benchmark interrupted by user")
        print("Partial results saved to: benchmark_results_in_progress.xlsx")
    except Exception as e:
        print(f"\n\n❌ Benchmark failed with error: {e}")
        import traceback
        traceback.print_exc()
