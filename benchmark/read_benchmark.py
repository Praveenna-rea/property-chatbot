import pandas as pd

# Read the existing benchmark file
df = pd.read_excel('chatbot_myprop_benchmark_results.xlsx')

print(f"Total questions: {len(df)}")
print(f"\nColumns: {df.columns.tolist()}")
print("\n" + "="*80)
print("ALL QUESTIONS:")
print("="*80)

for i, row in df.iterrows():
    print(f"\n{i+1}. {row['question']}")
    print(f"   Category: {row['category']}")
    if pd.notna(row.get('expected_answer')):
        print(f"   Expected: {row['expected_answer'][:100]}...")
