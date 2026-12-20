# BugSense NLP Preprocessing & TF-IDF Vectorization Module

This package implements Member 1's module in BugSense (`src/nlp/`):

- `src/nlp/text_processor.py`: Bug report text combination, normalization, and non-destructive cleaning.
- `src/nlp/vectorizer.py`: Per-project TF-IDF fitting, transformation, artifact saving/loading with `joblib`, and a clean integration interface for the backend and duplicate detection modules.

## Installation

All required libraries (`scikit-learn`, `joblib`, `pandas`, `numpy`, `pytest`) are already listed in the repository root `requirements.txt`.

```powershell
# Activate the virtual environment (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# Install dependencies if setting up from scratch
pip install -r requirements.txt
```

## Generating Local TF-IDF Artifacts

Fitted vectorizers are stored under `artifacts/` and excluded from Git via `.gitignore`. Generate them locally from the cleaned datasets before running the backend:

```powershell
# Fit and save both VS Code and Firefox vectorizers
python -m src.nlp.vectorizer --project all

# Or fit a single project
python -m src.nlp.vectorizer --project vscode
python -m src.nlp.vectorizer --project firefox
```

Generated files (local):
- `artifacts/vscode_tfidf_vectorizer.joblib` & `artifacts/vscode_tfidf_vectorizer.metadata.json`
- `artifacts/firefox_tfidf_vectorizer.joblib` & `artifacts/firefox_tfidf_vectorizer.metadata.json`

## Usage for Backend & Duplicate Detection Modules

```python
from src.nlp import (
    load_project_dataset,
    load_vectorizer,
    process_and_vectorize_report,
    transform_reports,
)

# 1. Load a project's fitted vectorizer once (e.g., at app startup)
vscode_bundle = load_vectorizer("vscode")

# 2. Vectorize historical reports for that project (for duplicate comparison)
vscode_df = load_project_dataset("vscode")
historical_matrix = transform_reports(vscode_bundle, vscode_df)

# 3. Preprocess and vectorize a newly submitted bug report
result = process_and_vectorize_report(
    project="vscode",
    summary="Terminal crashes when splitting pane",
    description="Error in terminalService.ts on VS Code 1.89.0",
    vectorizer=vscode_bundle,  # optional; loads from artifacts/ if omitted
)

# Pass `result.vector` (1 x N sparse TF-IDF matrix) and `historical_matrix`
# to the separate Cosine Similarity duplicate detection module.
print(result.processed_text)
print(result.vector.shape)
```

## Running Tests

```powershell
pytest -v test/
```
