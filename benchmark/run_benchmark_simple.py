"""
Simplified Benchmark Testing Script
Uses direct module imports from parent directory
"""
import pandas as pd
import time
from datetime import datetime
import sys
import os

# Add parent directory to path
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, parent_dir)

# Now import after path is set
from utils.enhanced_chatbot import EnhancedRAGChatbot

# Initialize services once at module level
print("Initializing chatbot services...")
chatbot = EnhancedRAGChatbot()  # No arguments - it creates its own HybridSearch
print("✅ Services initialized\n")

def test_question(question: str, question_num: int) -> dict:
    """Test a single question"""
    print(f"\n{'='*80}")
    print(f"Question {question_num}/100")
    print(f"{'='*80}")
    print(f"Q: {question[:100]}..." if len(question) > 100 else f"Q: {question}")
    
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
        response_text = ""
        metadata = {}
        
        # Execute query using chat_stream
        for chunk in chatbot.chat_stream(question):
            if isinstance(chunk, tuple):
                # Handle metadata tuple: ('__METADATA__', metadata_dict)
                if len(chunk) == 2 and chunk[0] == '__METADATA__':
                    metadata = chunk[1]
                else:
                    # Other tuples - convert to string
                    response_text += str(chunk[0]) if chunk else ""
            elif isinstance(chunk, dict):
                metadata = chunk
            elif isinstance(chunk, str):
                response_text += chunk
            else:
                # Handle any other type
                response_text += str(chunk)
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Store results
        result['response'] = response_text
        result['response_length'] = len(response_text)
        result['total_time_seconds'] = round(total_time, 2)
        
        if metadata:
            result['projects_found'] = metadata.get('projects_found', 0)
            
            # Extract from data_summary if available
            data_summary = metadata.get('data_summary', {})
            result['transactions_count'] = data_summary.get('total_transactions', 0)
            result['listings_count'] = data_summary.get('total_listings', 0)
            
            # Extract timing info
            timing = metadata.get('timing', {})
            result['retrieval_time_ms'] = timing.get('search_time', 0) * 1000  # Convert to ms
            result['first_token_time_ms'] = timing.get('first_token_time', 0) * 1000  # Convert to ms
        
        # Determine success
        if response_text and len(response_text) > 50:
            result['success'] = 'Pass'
        
        print(f"✅ {result['success']} | Projects: {result['projects_found']} | Time: {result['total_time_seconds']}s")
        
    except Exception as e:
        end_time = time.time()
        result['total_time_seconds'] = round(end_time - start_time, 2)
        result['has_error'] = True
        result['error_message'] = str(e)[:500]
        print(f"❌ Error: {str(e)[:100]}")
    
    return result

def run_benchmark():
    """Run full benchmark"""
    print("="*80)
    print("CHATBOT BENCHMARK TEST")
    print("="*80)
    print(f"Start: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    # Load questions
    df = pd.read_excel('new_chatbot_benchmark_questions.xlsx')
    
    # Ensure columns have correct dtypes to avoid warnings
    df['response'] = df['response'].astype(str)
    df['success'] = df['success'].astype(str)
    df['projects_found'] = pd.to_numeric(df['projects_found'], errors='coerce').fillna(0).astype(int)
    df['transactions_count'] = pd.to_numeric(df['transactions_count'], errors='coerce').fillna(0).astype(int)
    df['listings_count'] = pd.to_numeric(df['listings_count'], errors='coerce').fillna(0).astype(int)
    df['retrieval_time_ms'] = pd.to_numeric(df['retrieval_time_ms'], errors='coerce').fillna(0).astype(float)
    df['first_token_time_ms'] = pd.to_numeric(df['first_token_time_ms'], errors='coerce').fillna(0).astype(float)
    df['total_time_seconds'] = pd.to_numeric(df['total_time_seconds'], errors='coerce').fillna(0).astype(float)
    df['response_length'] = pd.to_numeric(df['response_length'], errors='coerce').fillna(0).astype(int)
    df['has_error'] = df['has_error'].astype(str)
    df['error_message'] = df['error_message'].astype(str)
    
    print(f"Loaded {len(df)} questions\n")
    
    # Test each question
    for idx, row in df.iterrows():
        result = test_question(row['question'], row['question_number'])
        
        # Update DataFrame
        for key, value in result.items():
            df.at[idx, key] = value
        
        # Save progress
        df.to_excel('benchmark_results_in_progress.xlsx', index=False)
        
        # Brief pause
        time.sleep(0.5)
    
    # Final save
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = f'benchmark_results_{timestamp}.xlsx'
    df.to_excel(output_file, index=False)
    
    # Summary
    print("\n" + "="*80)
    print("BENCHMARK COMPLETE")
    print("="*80)
    print(f"End: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Saved: {output_file}\n")
    
    success_count = len(df[df['success'] == 'Pass'])
    print(f"📊 RESULTS:")
    print(f"   ✅ Passed: {success_count}/{len(df)} ({success_count/len(df)*100:.1f}%)")
    print(f"   ⏱️  Avg time: {df['total_time_seconds'].mean():.2f}s")
    print(f"   📝 Avg response: {df['response_length'].mean():.0f} chars")
    
    return df

if __name__ == "__main__":
    try:
        results_df = run_benchmark()
        print("\n✅ Benchmark completed!")
    except KeyboardInterrupt:
        print("\n⚠️  Interrupted - partial results saved")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
