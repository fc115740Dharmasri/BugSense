# BugSense - Duplicate Detection (Member 2)

Takes the TF-IDF vectors from `src/nlp` (Member 1) and decides whether a new bug report
may be a duplicate of an earlier report **of the same project**.

| File | Purpose |
|---|---|
| `duplicate_detector.py` | Cosine similarity, ranking, top matches, threshold decision |
| `matching_config.json` | `top_k` and the similarity threshold (per project) - change here, not in code |
| `evaluate_threshold.py` | Measures Hit@k / precision / recall / F1 to choose the threshold from data |
| `evaluation_results_firefox.csv` | Output of the evaluation for Firefox (evidence for the report) |
| `../../test/test_duplicate_detector.py` | 54 tests (no artifacts or CSV files needed) |

## How the backend (Member 3) calls it

```python
from src.detection import detect_duplicates

result = detect_duplicates(
    new_report={"summary": "...", "description": "..."},
    candidates=[{"bug_id": 1001, "summary": "...", "description": "..."}, ...],  # SAME project only
    project="firefox",        # category: "firefox" or "vscode" (chooses the vectorizer)
    exclude_bug_id=None,      # pass the report's own id when an EDITED report is re-checked
)
response = result.to_dict()
```

Create the detector once at start-up (`DuplicateDetector()`) and reuse it: vectorizers are loaded
once and already-vectorized reports are cached, so repeated checks are fast.

Response:

```json
{
  "project": "firefox",
  "status": "possible_duplicate",
  "threshold": 0.5,
  "top_k": 5,
  "num_candidates": 120,
  "top_score": 0.8123,
  "matches": [
    {"bug_id": 1001, "similarity_score": 0.8123, "is_possible_duplicate": true},
    {"bug_id": 987,  "similarity_score": 0.3411, "is_possible_duplicate": false}
  ]
}
```

* `status` is `possible_duplicate` when the best score reaches the threshold, otherwise `no_strong_match`.
* `matches` = up to `top_k` earlier reports, best first (scores of 0 are left out).
* A project with no earlier reports returns `no_strong_match` (not an error).
* Bad input (empty report, unknown project, bad threshold) raises `ValueError`.
* The new report is never saved by this module and a user's submission is never rejected.

## Run

```
python -m pytest -v test/test_duplicate_detector.py

# choose / re-check the threshold (needs artifacts from `python -m src.nlp.vectorizer --project all`)
python -m src.detection.evaluate_threshold --project firefox \
    --pairs-csv data/firefox/firefox_bugs_relationships_final.csv \
    --dup-col "Issue id" --orig-col "Duplicate id" --out src/detection/evaluation_results_firefox.csv
```
