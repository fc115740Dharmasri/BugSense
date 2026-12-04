# BugSense
# Duplicate Bug Report Detector

## Project Overview

An NLP-based web application designed to
identify textually similar software bug reports.

## Main Features

- Compare two bug reports
- Calculate similarity percentage
- Search existing bug reports
- Rank similar bug reports
- Display dataset information

## Technologies

- Python
- Pandas
- NLTK
- Scikit-learn
- TF-IDF
- Cosine Similarity
- Streamlit
- SQLite

## Project Structure

- app.py
- src/
  - nlp/ (`text_processor.py`, `vectorizer.py`, `README.md`)
- data/
- test/
- docs/
- artifacts/ (generated locally; ignored by Git)

## Installation

1. Clone the repository.
2. Create a virtual environment.
3. Install requirements: `pip install -r requirements.txt`

## NLP Module & Artifact Generation

Generate the per-project TF-IDF vectorizer artifacts locally before running the application:

```powershell
python -m src.nlp.vectorizer --project all
```

Run the NLP module tests with:

```powershell
pytest -v test/
```

See [src/nlp/README.md](src/nlp/README.md) for detailed usage and integration examples.

## How to Run

streamlit run app.py