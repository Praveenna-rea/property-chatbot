# Chatbot Benchmark Test Suite

## Overview
This benchmark suite contains **100 questions** to test the new vector-based chatbot against the previous SQL-based version.

## Composition
- **80 questions** from the old benchmark (filtered to remove POI-based and overly complex queries)
- **20 new questions** covering scenarios specific to the new chatbot capabilities

## Excluded Question Types
The following types of questions were excluded from the old benchmark:
- **POI-based queries**: Questions about proximity to MRT, schools, etc. (we don't have POI data)
- **Overly complex analytics**: Correlation analysis, maintenance fees, TOP dates, etc.
- **Data we don't have**: School enrollment periods, developer information, view quality metrics

## Column Definitions

### Input Columns
- `question_number`: Sequential ID (1-100)
- `category`: Question type (comparison, specific_project, trend_analysis, etc.)
- `question`: The actual question text
- `from_old_benchmark`: "Yes" if from old benchmark, "No" if new

### Output Columns (to be filled during testing)
- `response`: The chatbot's full response
- `success`: Pass/Fail evaluation
- `projects_found`: Number of projects returned by vector search
- `transactions_count`: Number of transactions fetched
- `listings_count`: Number of listings fetched
- `retrieval_time_ms`: Vector search execution time (milliseconds)
- `first_token_time_ms`: Time to first LLM token (milliseconds)
- `total_time_seconds`: End-to-end response time (seconds)
- `response_length`: Character count of response
- `accuracy_score`: 1-5 rating for factual accuracy
- `relevance_score`: 1-5 rating for relevance to question
- `completeness_score`: 1-5 rating for completeness
- `has_error`: True/False if error occurred
- `error_message`: Error details if any
- `notes`: Manual testing notes

## Category Distribution
```
complex_analysis    17
specific_project    14
comparison          13
price_analysis       7
specific_unit        6
trend_analysis       6
unit_type            4
project_analysis     4
district_query       4
transaction_type     3
region_query         3
area_analysis        3
floor_analysis       3
yield_analysis       3
location_query       3
view_analysis        2
size_filter          2
price_filter         1
proximity            1
commercial           1
```

## Files
- `chatbot_myprop_benchmark_results.xlsx`: Original benchmark from old chatbot (102 questions)
- `new_chatbot_benchmark_questions.xlsx`: New benchmark for testing (100 questions)
- `create_new_benchmark.py`: Script used to generate the benchmark

## Usage
1. Run the chatbot with each question
2. Record the response and metrics in the Excel file
3. Manually evaluate accuracy, relevance, and completeness (1-5 scale)
4. Compare results with old benchmark where applicable

## Success Criteria
- **Response Time**: < 5 seconds for 90% of queries
- **Accuracy**: Average score ≥ 4.0/5.0
- **Success Rate**: ≥ 95% queries return valid responses
- **Relevance**: Average score ≥ 4.0/5.0
