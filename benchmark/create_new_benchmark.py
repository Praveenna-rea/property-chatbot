import pandas as pd
import random

# Read the existing benchmark file
df = pd.read_excel('chatbot_myprop_benchmark_results.xlsx')

print(f"Total questions in old benchmark: {len(df)}")
print(f"\nCategories: {df['category'].value_counts().to_dict()}")

# Define questions to exclude (POI-based and overly complex)
exclude_keywords = [
    'near', 'mrt', 'primary', 'school',  # POI-based
    'correlation', 'premium for units with unblocked views', 'maintenance fee',  # Too complex
    'time between launch date and TOP', 'school enrollment periods',  # Data we don't have
    'developer has achieved', 'price differential between similar-sized',  # Too complex
    'shoebox units in the CCR', 'capital appreciation of freehold versus',  # Too complex
]

# Filter out questions
def should_exclude(question):
    question_lower = question.lower()
    for keyword in exclude_keywords:
        if keyword.lower() in question_lower:
            return True
    return False

# Separate questions
included_questions = []
excluded_questions = []

for idx, row in df.iterrows():
    if should_exclude(row['question']):
        excluded_questions.append(idx)
    else:
        included_questions.append(idx)

print(f"\nIncluded questions: {len(included_questions)}")
print(f"Excluded questions: {len(excluded_questions)}")

# Select 80 questions from included (prioritize variety of categories)
if len(included_questions) >= 80:
    selected_indices = random.sample(included_questions, 80)
else:
    # If we don't have 80, take all included and fill from excluded (less complex ones)
    selected_indices = included_questions.copy()
    remaining_needed = 80 - len(selected_indices)
    # Add some excluded questions that are less complex
    selected_indices.extend(random.sample(excluded_questions, min(remaining_needed, len(excluded_questions))))

selected_old_questions = df.loc[selected_indices].copy()
selected_old_questions['from_old_benchmark'] = 'Yes'

print(f"\nSelected {len(selected_old_questions)} questions from old benchmark")

# Create 20 new questions (variations and new scenarios)
new_questions = [
    {
        'question_number': 103,
        'category': 'comparison',
        'question': 'Compare 3-bedroom HDB flats in Punggol versus Sengkang over the last 2 years',
        'from_old_benchmark': 'No'
    },
    {
        'question_number': 104,
        'category': 'specific_project',
        'question': 'What are the recent sale transactions for The Pinnacle @ Duxton?',
        'from_old_benchmark': 'No'
    },
    {
        'question_number': 105,
        'category': 'district_query',
        'question': 'Show me all condo transactions in District 9 in 2024',
        'from_old_benchmark': 'No'
    },
    {
        'question_number': 106,
        'category': 'yield_analysis',
        'question': 'What is the rental yield for condos in District 10?',
        'from_old_benchmark': 'No'
    },
    {
        'question_number': 107,
        'category': 'price_analysis',
        'question': 'What is the average PSF for 2-bedroom units in Marina Bay area?',
        'from_old_benchmark': 'No'
    },
    {
        'question_number': 108,
        'category': 'trend_analysis',
        'question': 'How have HDB prices in Tampines changed over the last year?',
        'from_old_benchmark': 'No'
    },
    {
        'question_number': 109,
        'category': 'specific_project',
        'question': 'Give me transaction details for Reflections at Keppel Bay',
        'from_old_benchmark': 'No'
    },
    {
        'question_number': 110,
        'category': 'comparison',
        'question': 'Compare rental prices between District 9 and District 10 condos',
        'from_old_benchmark': 'No'
    },
    {
        'question_number': 111,
        'category': 'location_query',
        'question': 'What are the most expensive HDB transactions in Bishan?',
        'from_old_benchmark': 'No'
    },
    {
        'question_number': 112,
        'category': 'price_analysis',
        'question': 'Show me condos with PSF above $2000 in the CBD area',
        'from_old_benchmark': 'No'
    },
    {
        'question_number': 113,
        'category': 'specific_project',
        'question': 'What is the price range for units at The Interlace?',
        'from_old_benchmark': 'No'
    },
    {
        'question_number': 114,
        'category': 'trend_analysis',
        'question': 'Are condo prices in Orchard area increasing or decreasing?',
        'from_old_benchmark': 'No'
    },
    {
        'question_number': 115,
        'category': 'location_query',
        'question': 'List all new launch condos in Queenstown',
        'from_old_benchmark': 'No'
    },
    {
        'question_number': 116,
        'category': 'comparison',
        'question': 'Compare HDB resale prices in Woodlands versus Yishun',
        'from_old_benchmark': 'No'
    },
    {
        'question_number': 117,
        'category': 'specific_unit',
        'question': 'What is the transaction history for unit #05-10 at Marina Bay Suites?',
        'from_old_benchmark': 'No'
    },
    {
        'question_number': 118,
        'category': 'price_analysis',
        'question': 'What is the median sale price for 4-room HDB flats in Jurong?',
        'from_old_benchmark': 'No'
    },
    {
        'question_number': 119,
        'category': 'yield_analysis',
        'question': 'Which projects in District 15 have the best rental yields?',
        'from_old_benchmark': 'No'
    },
    {
        'question_number': 120,
        'category': 'trend_analysis',
        'question': 'Show me the price trend for executive condos in Sengkang',
        'from_old_benchmark': 'No'
    },
    {
        'question_number': 121,
        'category': 'location_query',
        'question': 'What are the latest condo listings in Bukit Timah?',
        'from_old_benchmark': 'No'
    },
    {
        'question_number': 122,
        'category': 'comparison',
        'question': 'Compare transaction volumes for 3-bedroom versus 4-bedroom condos in 2024',
        'from_old_benchmark': 'No'
    },
]

# Create DataFrame for new questions
new_questions_df = pd.DataFrame(new_questions)

# Combine old and new questions
final_benchmark = pd.concat([selected_old_questions, new_questions_df], ignore_index=True)

# Renumber questions
final_benchmark['question_number'] = range(1, len(final_benchmark) + 1)

# Create new chatbot-relevant columns (remove old SQL-based columns)
new_columns = {
    'question_number': final_benchmark['question_number'],
    'category': final_benchmark['category'],
    'question': final_benchmark['question'],
    'from_old_benchmark': final_benchmark['from_old_benchmark'],
    'response': '',  # To be filled during testing
    'success': '',  # Pass/Fail
    'projects_found': '',  # Number of projects returned
    'transactions_count': '',  # Number of transactions
    'listings_count': '',  # Number of listings
    'retrieval_time_ms': '',  # Vector search time
    'first_token_time_ms': '',  # Time to first LLM token
    'total_time_seconds': '',  # End-to-end time
    'response_length': '',  # Character count of response
    'accuracy_score': '',  # 1-5 rating
    'relevance_score': '',  # 1-5 rating
    'completeness_score': '',  # 1-5 rating
    'has_error': '',  # True/False
    'error_message': '',  # Error details if any
    'notes': ''  # Manual notes
}

final_benchmark = pd.DataFrame(new_columns)

# Sort by question number
final_benchmark = final_benchmark.sort_values('question_number').reset_index(drop=True)

print(f"\n{'='*80}")
print(f"FINAL BENCHMARK SUMMARY")
print(f"{'='*80}")
print(f"Total questions: {len(final_benchmark)}")
print(f"From old benchmark: {len(final_benchmark[final_benchmark['from_old_benchmark'] == 'Yes'])}")
print(f"New questions: {len(final_benchmark[final_benchmark['from_old_benchmark'] == 'No'])}")
print(f"\nCategory distribution:")
print(final_benchmark['category'].value_counts())

# Save to Excel
output_file = 'new_chatbot_benchmark_questions.xlsx'
final_benchmark.to_excel(output_file, index=False)
print(f"\n✅ Saved to: {output_file}")

# Display first 10 questions
print(f"\n{'='*80}")
print("FIRST 10 QUESTIONS:")
print(f"{'='*80}")
for idx, row in final_benchmark.head(10).iterrows():
    old_marker = "📋 OLD" if row['from_old_benchmark'] == 'Yes' else "✨ NEW"
    print(f"\n{row['question_number']}. {old_marker} [{row['category']}]")
    print(f"   {row['question']}")
