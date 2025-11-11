"""
Compare Version 1 (SQL-based) vs Version 2 (Vector-based) Chatbot
Analyzes responses for accuracy and quality
"""
import pandas as pd
import numpy as np
from openpyxl import load_workbook
from openpyxl.chart import PieChart, BarChart, Reference
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.styles import PatternFill, Font, Alignment
import re

def analyze_response_quality(response: str, question: str) -> dict:
    """
    Analyze response quality based on content and data presence.
    Returns metrics for comparison.
    """
    if pd.isna(response) or not response or len(str(response)) < 20:
        return {
            'has_data': False,
            'has_numbers': False,
            'has_project_names': False,
            'response_length': 0,
            'is_error': True
        }
    
    response_str = str(response).lower()
    
    # Check for error messages
    is_error = any(err in response_str for err in [
        'error', 'failed', 'could not', 'unable to', 'no data', 
        'not found', 'parameter validation'
    ])
    
    # Check for actual data indicators
    has_numbers = bool(re.search(r'\$[\d,]+|\d+\s*(sqft|psf|bedroom|room)', response_str))
    has_project_names = bool(re.search(r'[A-Z][a-z]+\s+[A-Z][a-z]+|residences|suites|heights|park', str(response)))
    has_data = has_numbers or has_project_names
    
    return {
        'has_data': has_data and not is_error,
        'has_numbers': has_numbers,
        'has_project_names': has_project_names,
        'response_length': len(str(response)),
        'is_error': is_error
    }

def compare_responses(v1_response: str, v2_response: str, question: str) -> str:
    """
    Compare two responses and determine which is better.
    Returns: 'V1 Better', 'V2 Better', 'Both Good', 'Both Poor', 'Tie'
    """
    v1_metrics = analyze_response_quality(v1_response, question)
    v2_metrics = analyze_response_quality(v2_response, question)
    
    # Both have errors
    if v1_metrics['is_error'] and v2_metrics['is_error']:
        return 'Both Poor'
    
    # Only V1 has error
    if v1_metrics['is_error'] and not v2_metrics['is_error']:
        return 'V2 Better'
    
    # Only V2 has error
    if v2_metrics['is_error'] and not v1_metrics['is_error']:
        return 'V1 Better'
    
    # Both have data - compare quality
    v1_score = (
        (2 if v1_metrics['has_data'] else 0) +
        (1 if v1_metrics['has_numbers'] else 0) +
        (1 if v1_metrics['has_project_names'] else 0)
    )
    
    v2_score = (
        (2 if v2_metrics['has_data'] else 0) +
        (1 if v2_metrics['has_numbers'] else 0) +
        (1 if v2_metrics['has_project_names'] else 0)
    )
    
    # Consider response length (prefer more detailed responses)
    if v1_metrics['response_length'] > v2_metrics['response_length'] * 1.5:
        v1_score += 1
    elif v2_metrics['response_length'] > v1_metrics['response_length'] * 1.5:
        v2_score += 1
    
    if v1_score > v2_score:
        return 'V1 Better'
    elif v2_score > v1_score:
        return 'V2 Better'
    elif v1_score >= 3 and v2_score >= 3:
        return 'Both Good'
    else:
        return 'Tie'

def create_comparison_excel():
    """Create comprehensive comparison Excel file"""
    print("Loading benchmark files...")
    
    # Load both files
    v1_df = pd.read_excel('chatbot_myprop_benchmark_results.xlsx')
    v2_df = pd.read_excel('benchmark_results_20251107_000222.xlsx')
    
    print(f"V1 (SQL-based): {len(v1_df)} questions")
    print(f"V2 (Vector-based): {len(v2_df)} questions")
    
    # Match questions between versions
    comparison_data = []
    
    for idx, v2_row in v2_df.iterrows():
        question = v2_row['question']
        
        # Find matching question in V1 (if exists)
        v1_match = v1_df[v1_df['question'] == question]
        
        if len(v1_match) > 0:
            v1_row = v1_match.iloc[0]
            
            # Compare responses
            winner = compare_responses(
                v1_row.get('response', ''),
                v2_row.get('response', ''),
                question
            )
            
            comparison_data.append({
                'question_number': v2_row['question_number'],
                'category': v2_row['category'],
                'question': question,
                'from_old_benchmark': v2_row['from_old_benchmark'],
                
                # V1 metrics
                'v1_response': str(v1_row.get('response', ''))[:500],  # Truncate for Excel
                'v1_success': v1_row.get('success', ''),
                'v1_latency': v1_row.get('latency_seconds', 0),
                'v1_response_length': len(str(v1_row.get('response', ''))),
                
                # V2 metrics
                'v2_response': str(v2_row.get('response', ''))[:500],  # Truncate for Excel
                'v2_success': v2_row.get('success', ''),
                'v2_total_time': v2_row.get('total_time_seconds', 0),
                'v2_response_length': v2_row.get('response_length', 0),
                'v2_projects_found': v2_row.get('projects_found', 0),
                'v2_transactions': v2_row.get('transactions_count', 0),
                'v2_listings': v2_row.get('listings_count', 0),
                
                # Comparison
                'winner': winner,
                'v1_better': 1 if winner == 'V1 Better' else 0,
                'v2_better': 1 if winner == 'V2 Better' else 0,
                'both_good': 1 if winner == 'Both Good' else 0,
                'both_poor': 1 if winner == 'Both Poor' else 0,
                'tie': 1 if winner == 'Tie' else 0
            })
        else:
            # New question not in V1
            comparison_data.append({
                'question_number': v2_row['question_number'],
                'category': v2_row['category'],
                'question': question,
                'from_old_benchmark': 'No',
                'v1_response': 'N/A - New Question',
                'v1_success': 'N/A',
                'v1_latency': 0,
                'v1_response_length': 0,
                'v2_response': str(v2_row.get('response', ''))[:500],
                'v2_success': v2_row.get('success', ''),
                'v2_total_time': v2_row.get('total_time_seconds', 0),
                'v2_response_length': v2_row.get('response_length', 0),
                'v2_projects_found': v2_row.get('projects_found', 0),
                'v2_transactions': v2_row.get('transactions_count', 0),
                'v2_listings': v2_row.get('listings_count', 0),
                'winner': 'V2 Only',
                'v1_better': 0,
                'v2_better': 1,
                'both_good': 0,
                'both_poor': 0,
                'tie': 0
            })
    
    comparison_df = pd.DataFrame(comparison_data)
    
    # Calculate summary statistics
    summary_stats = {
        'Total Questions Compared': len(comparison_df),
        'V1 Better': comparison_df['v1_better'].sum(),
        'V2 Better': comparison_df['v2_better'].sum(),
        'Both Good': comparison_df['both_good'].sum(),
        'Both Poor': comparison_df['both_poor'].sum(),
        'Tie': comparison_df['tie'].sum(),
        'V1 Win Rate': f"{comparison_df['v1_better'].sum() / len(comparison_df) * 100:.1f}%",
        'V2 Win Rate': f"{comparison_df['v2_better'].sum() / len(comparison_df) * 100:.1f}%",
        'V2 Avg Response Time': f"{comparison_df['v2_total_time'].mean():.2f}s",
        'V1 Avg Response Time': f"{comparison_df[comparison_df['v1_latency'] > 0]['v1_latency'].mean():.2f}s"
    }
    
    summary_df = pd.DataFrame([summary_stats])
    
    # Save to Excel with multiple sheets
    output_file = 'chatbot_version_comparison.xlsx'
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        # Summary sheet
        summary_df.to_excel(writer, sheet_name='Summary', index=False)
        
        # Detailed comparison
        comparison_df.to_excel(writer, sheet_name='Detailed Comparison', index=False)
        
        # Category breakdown
        category_summary = comparison_df.groupby('category').agg({
            'v1_better': 'sum',
            'v2_better': 'sum',
            'both_good': 'sum',
            'both_poor': 'sum',
            'tie': 'sum'
        }).reset_index()
        category_summary.to_excel(writer, sheet_name='By Category', index=False)
    
    print(f"\n✅ Comparison saved to: {output_file}")
    
    # Add charts
    add_charts_to_excel(output_file, comparison_df)
    
    # Print summary
    print("\n" + "="*80)
    print("COMPARISON SUMMARY")
    print("="*80)
    for key, value in summary_stats.items():
        print(f"{key:.<40} {value}")
    
    return comparison_df

def add_charts_to_excel(filename: str, df: pd.DataFrame):
    """Add pie chart and histogram to Excel file"""
    print("\nAdding charts to Excel...")
    
    wb = load_workbook(filename)
    
    # Create a new sheet for charts
    if 'Charts' in wb.sheetnames:
        del wb['Charts']
    chart_sheet = wb.create_sheet('Charts', 0)
    
    # Add summary data for charts
    chart_data = [
        ['Outcome', 'Count'],
        ['V1 Better', int(df['v1_better'].sum())],
        ['V2 Better', int(df['v2_better'].sum())],
        ['Both Good', int(df['both_good'].sum())],
        ['Both Poor', int(df['both_poor'].sum())],
        ['Tie', int(df['tie'].sum())]
    ]
    
    for row in chart_data:
        chart_sheet.append(row)
    
    # Create Pie Chart
    pie = PieChart()
    labels = Reference(chart_sheet, min_col=1, min_row=2, max_row=6)
    data = Reference(chart_sheet, min_col=2, min_row=1, max_row=6)
    pie.add_data(data, titles_from_data=True)
    pie.set_categories(labels)
    pie.title = "Chatbot Version Comparison"
    pie.height = 12
    pie.width = 20
    chart_sheet.add_chart(pie, "D2")
    
    # Create Bar Chart for category comparison
    bar = BarChart()
    bar.type = "col"
    bar.style = 10
    bar.title = "Comparison by Outcome"
    bar.y_axis.title = 'Number of Questions'
    bar.x_axis.title = 'Outcome'
    
    data = Reference(chart_sheet, min_col=2, min_row=1, max_row=6)
    cats = Reference(chart_sheet, min_col=1, min_row=2, max_row=6)
    bar.add_data(data, titles_from_data=True)
    bar.set_categories(cats)
    bar.height = 12
    bar.width = 20
    chart_sheet.add_chart(bar, "D22")
    
    # Add performance metrics
    perf_data = [
        ['', 'V1 (SQL)', 'V2 (Vector)'],
        ['Better Responses', int(df['v1_better'].sum()), int(df['v2_better'].sum())],
        ['Win Rate %', f"{df['v1_better'].sum() / len(df) * 100:.1f}%", f"{df['v2_better'].sum() / len(df) * 100:.1f}%"],
        ['Avg Response Time', f"{df[df['v1_latency'] > 0]['v1_latency'].mean():.2f}s", f"{df['v2_total_time'].mean():.2f}s"]
    ]
    
    start_row = 42
    for i, row in enumerate(perf_data):
        for j, value in enumerate(row):
            cell = chart_sheet.cell(row=start_row + i, column=1 + j, value=value)
            if i == 0:  # Header
                cell.font = Font(bold=True, size=12)
                cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
                cell.font = Font(bold=True, color="FFFFFF")
            cell.alignment = Alignment(horizontal='center')
    
    wb.save(filename)
    print(f"✅ Charts added to {filename}")

if __name__ == "__main__":
    try:
        comparison_df = create_comparison_excel()
        print("\n✅ Comparison analysis complete!")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
