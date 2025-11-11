"""
Analyze "I apologise" responses from V2 benchmark
Identify root causes and areas for improvement
"""
import pandas as pd
import re
from collections import defaultdict

def extract_apology_reason(response: str) -> str:
    """Extract the reason for apology from response"""
    if pd.isna(response):
        return "Empty Response"
    
    response_lower = str(response).lower()
    
    # Check for various apology patterns and reasons
    if "i apologise" not in response_lower and "i apologize" not in response_lower:
        return "Not an apology"
    
    # Extract the reason after "but" or "however"
    patterns = [
        r"i apologi[sz]e.*?but\s+(.+?)[\.\n]",
        r"i apologi[sz]e.*?however[,\s]+(.+?)[\.\n]",
        r"i apologi[sz]e[,\s]+(.+?)[\.\n]"
    ]
    
    for pattern in patterns:
        match = re.search(pattern, response_lower, re.IGNORECASE | re.DOTALL)
        if match:
            reason = match.group(1).strip()
            # Truncate if too long
            return reason[:200] if len(reason) > 200 else reason
    
    return "Generic apology - no specific reason found"

def categorize_issue(response: str, question: str) -> dict:
    """Categorize the type of issue"""
    response_lower = str(response).lower()
    question_lower = str(question).lower()
    
    categories = []
    root_cause = []
    
    # Data availability issues
    if any(phrase in response_lower for phrase in [
        "don't have", "do not have", "don't currently have", "not available",
        "no data", "no information", "no records", "no transactions"
    ]):
        categories.append("Data Availability")
        root_cause.append("Missing data in database")
    
    # Specific data type issues
    if any(phrase in response_lower for phrase in [
        "floor level", "floor height", "floor-specific", "floor information"
    ]):
        categories.append("Floor Data Missing")
        root_cause.append("Floor/level information not in metadata")
    
    if any(phrase in response_lower for phrase in [
        "unit type", "bedroom", "room configuration", "unit size"
    ]):
        categories.append("Unit Type Data Missing")
        root_cause.append("Unit configuration details not available")
    
    if any(phrase in response_lower for phrase in [
        "view", "facing", "orientation"
    ]):
        categories.append("View/Orientation Data Missing")
        root_cause.append("View quality/orientation not tracked")
    
    if any(phrase in response_lower for phrase in [
        "amenities", "facilities", "poi", "nearby"
    ]):
        categories.append("POI/Amenities Data Missing")
        root_cause.append("POI and amenities data not integrated")
    
    if any(phrase in response_lower for phrase in [
        "maintenance", "maintenance fee", "service charge"
    ]):
        categories.append("Maintenance Fee Data Missing")
        root_cause.append("Maintenance fees not in database")
    
    if any(phrase in response_lower for phrase in [
        "developer", "development company"
    ]):
        categories.append("Developer Data Missing")
        root_cause.append("Developer information not tracked")
    
    if any(phrase in response_lower for phrase in [
        "launch date", "top date", "completion date"
    ]):
        categories.append("Project Timeline Data Missing")
        root_cause.append("Launch/TOP dates not available")
    
    if any(phrase in response_lower for phrase in [
        "tenure", "lease", "freehold", "leasehold"
    ]):
        categories.append("Tenure Data Missing")
        root_cause.append("Tenure information not in metadata")
    
    # Query complexity issues
    if any(phrase in response_lower for phrase in [
        "correlation", "statistical analysis", "regression"
    ]):
        categories.append("Statistical Analysis")
        root_cause.append("Complex statistical queries not supported")
    
    if any(phrase in response_lower for phrase in [
        "predict", "forecast", "future", "will be"
    ]):
        categories.append("Predictive Analysis")
        root_cause.append("Predictive capabilities not implemented")
    
    if any(phrase in question_lower for phrase in [
        "compare", "versus", "vs", "difference between"
    ]) and "comparison" not in response_lower:
        categories.append("Comparison Query")
        root_cause.append("May need better comparison logic")
    
    # Temporal issues
    if any(phrase in question_lower for phrase in [
        "trend", "over time", "evolution", "change"
    ]):
        categories.append("Temporal Analysis")
        root_cause.append("Time-series analysis may be limited")
    
    # Specific location issues
    if any(phrase in response_lower for phrase in [
        "specific location", "exact address", "street"
    ]):
        categories.append("Granular Location Data")
        root_cause.append("Street-level location data limited")
    
    if not categories:
        categories.append("Other/Unclear")
        root_cause.append("Reason unclear - needs manual review")
    
    return {
        'categories': categories,
        'root_causes': root_cause
    }

def analyze_apologies():
    """Main analysis function"""
    print("Loading V2 benchmark results...")
    df = pd.read_excel('benchmark_results_20251107_000222.xlsx')
    
    print(f"Total questions: {len(df)}")
    
    # Find all apology responses
    apology_mask = df['response'].str.contains('apologi[sz]e', case=False, na=False, regex=True)
    apology_df = df[apology_mask].copy()
    
    print(f"Apology responses found: {len(apology_df)}")
    
    if len(apology_df) == 0:
        print("No apology responses found!")
        return
    
    # Analyze each apology
    analysis_data = []
    
    for idx, row in apology_df.iterrows():
        question = row['question']
        response = row['response']
        category = row['category']
        
        # Extract reason
        reason = extract_apology_reason(response)
        
        # Categorize issue
        issue_info = categorize_issue(response, question)
        
        analysis_data.append({
            'question_number': row['question_number'],
            'category': category,
            'question': question,
            'response_snippet': str(response)[:300] + "..." if len(str(response)) > 300 else str(response),
            'full_response': str(response),
            'apology_reason': reason,
            'issue_categories': ', '.join(issue_info['categories']),
            'root_causes': ', '.join(issue_info['root_causes']),
            'projects_found': row.get('projects_found', 0),
            'transactions_count': row.get('transactions_count', 0),
            'listings_count': row.get('listings_count', 0)
        })
    
    analysis_df = pd.DataFrame(analysis_data)
    
    # Save detailed analysis
    output_file = 'apology_responses_analysis.xlsx'
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        # Detailed analysis
        analysis_df.to_excel(writer, sheet_name='Detailed Analysis', index=False)
        
        # Category summary
        category_counts = defaultdict(int)
        root_cause_counts = defaultdict(int)
        
        for _, row in analysis_df.iterrows():
            for cat in row['issue_categories'].split(', '):
                category_counts[cat] += 1
            for cause in row['root_causes'].split(', '):
                root_cause_counts[cause] += 1
        
        category_summary = pd.DataFrame([
            {'Issue Category': k, 'Count': v, 'Percentage': f"{v/len(analysis_df)*100:.1f}%"}
            for k, v in sorted(category_counts.items(), key=lambda x: x[1], reverse=True)
        ])
        category_summary.to_excel(writer, sheet_name='Issue Categories', index=False)
        
        root_cause_summary = pd.DataFrame([
            {'Root Cause': k, 'Count': v, 'Percentage': f"{v/len(analysis_df)*100:.1f}%"}
            for k, v in sorted(root_cause_counts.items(), key=lambda x: x[1], reverse=True)
        ])
        root_cause_summary.to_excel(writer, sheet_name='Root Causes', index=False)
    
    print(f"\n✅ Analysis saved to: {output_file}")
    
    # Print summary
    print("\n" + "="*80)
    print("APOLOGY RESPONSE ANALYSIS SUMMARY")
    print("="*80)
    print(f"Total apology responses: {len(analysis_df)}")
    print(f"Percentage of total: {len(analysis_df)/len(df)*100:.1f}%")
    
    print("\n📊 TOP ISSUE CATEGORIES:")
    for cat, count in sorted(category_counts.items(), key=lambda x: x[1], reverse=True)[:10]:
        print(f"   {cat:.<50} {count} ({count/len(analysis_df)*100:.1f}%)")
    
    print("\n🔍 TOP ROOT CAUSES:")
    for cause, count in sorted(root_cause_counts.items(), key=lambda x: x[1], reverse=True)[:10]:
        print(f"   {cause:.<50} {count} ({count/len(analysis_df)*100:.1f}%)")
    
    return analysis_df, category_counts, root_cause_counts

if __name__ == "__main__":
    try:
        analysis_df, category_counts, root_cause_counts = analyze_apologies()
        print("\n✅ Analysis complete!")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
