# Benchmark Test - In Progress

## Status
🔄 **RUNNING** - Testing 100 questions against the chatbot

## What's Happening
The script `run_benchmark_simple.py` is:
1. Loading 100 questions from `new_chatbot_benchmark_questions.xlsx`
2. Testing each question against the live chatbot
3. Recording responses and metrics
4. Saving progress after each question to `benchmark_results_in_progress.xlsx`

## Expected Duration
- **Per question**: ~5-10 seconds
- **Total time**: ~8-15 minutes for 100 questions

## Output Files
- `benchmark_results_in_progress.xlsx` - Updated after each question (safe to check progress)
- `benchmark_results_YYYYMMDD_HHMMSS.xlsx` - Final results when complete

## Metrics Being Collected
- ✅ Response text
- ✅ Success/Fail status
- ✅ Projects found
- ✅ Transactions count
- ✅ Listings count
- ✅ Retrieval time (ms)
- ✅ First token time (ms)
- ✅ Total time (seconds)
- ✅ Response length
- ✅ Error status and messages

## How to Monitor
1. Check terminal output for progress
2. Open `benchmark_results_in_progress.xlsx` to see completed questions
3. Look for "BENCHMARK COMPLETE" message when done

## If Interrupted
- Partial results are saved in `benchmark_results_in_progress.xlsx`
- You can resume or restart as needed
