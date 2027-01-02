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

- `app.py`
- `backend/` — FastAPI REST API (`main.py`, `config.py`, `models.py`, `routers/`, `tests/`)
- `frontend/` — React + Vite web application (`src/`, `package.json`, `vite.config.js`)
- `src/`
  - `nlp/` (`text_processor.py`, `vectorizer.py`, `README.md`)
  - `detection/` (`duplicate_detector.py`, `matching_config.json`)
- `data/` — Cleaned historical bug report datasets (7 project categories)
- `test/` — NLP preprocessing and duplicate detection tests
- `docs/` — Project documentation
- `artifacts/` — Generated locally per project (`*.joblib`); ignored by Git

## Installation

Run these one-time setup steps from the **project root folder (`BugSense/`)** in VS Code PowerShell.

### 1. Create and Activate the Python Virtual Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

- `python -m venv .venv` – Creates a local Python virtual environment in `.venv`.
- `.\.venv\Scripts\Activate.ps1` – Activates the virtual environment for the current terminal.

### 2. Install Backend Dependencies

```powershell
pip install -r requirements.txt -r backend\requirements.txt
Copy-Item backend\.env.example backend\.env
```

- `pip install -r requirements.txt -r backend\requirements.txt` – Installs the shared NLP packages and FastAPI backend packages.
- `Copy-Item backend\.env.example backend\.env` – Creates your local backend `.env` file with safe local defaults.

### 3. Install Frontend Dependencies

```powershell
cd frontend
npm install
cd ..
```

- `cd frontend` – Moves into the React frontend folder.
- `npm install` – Installs the frontend Node.js packages listed in `frontend/package.json`.
- `cd ..` – Returns to the project root folder.

## NLP Module & Artifact Generation

The fitted TF-IDF vectorizer files in `artifacts/` are ignored by Git to keep the repository lightweight. On a fresh setup, generate them once from the **project root folder (`BugSense/`)** with `.venv` activated:

```powershell
python -m src.nlp.vectorizer --project all
```

- **Why it is needed:** Builds the per-project TF-IDF models used by the backend for duplicate bug detection.
- **Run once only:** You do **not** need to repeat this step every time you start the application — the backend loads the saved models automatically on startup. Re-run only if the CSV datasets change.

Run the NLP module tests anytime with:

```powershell
pytest -v test/
```

See [src/nlp/README.md](src/nlp/README.md) for detailed usage and integration examples.

## How to Run

BugSense requires **two separate VS Code terminals** running at the same time. Start both terminals in the **project root folder (`BugSense/`)**.

### Terminal 1 – Backend

Start from the project root folder (`BugSense/`):

```powershell
cd backend
..\.venv\Scripts\Activate.ps1
pip install -r ..\requirements.txt -r requirements.txt
uvicorn backend.main:app --app-dir .. --reload
```

- `cd backend` – Navigates into the `backend` folder.
- `..\.venv\Scripts\Activate.ps1` – Activates the project's virtual environment located in the parent root folder.
- `pip install -r ..\requirements.txt -r requirements.txt` – Installs or updates backend and NLP packages (can be skipped if already installed during setup).
- `uvicorn backend.main:app --app-dir .. --reload` – Starts the FastAPI backend server with auto-reload (`--app-dir ..` lets Python resolve the `backend` and `src` packages from the root folder) and automatically loads the NLP models from `artifacts/`.

### Terminal 2 – Frontend

Start from the project root folder (`BugSense/`):

```powershell
cd frontend
npm install
npm run dev
```

- `cd frontend` – Navigates into the `frontend` folder.
- `npm install` – Installs frontend dependencies (can be skipped on later runs if packages have not changed).
- `npm run dev` – Starts the Vite React development server and forwards API requests to the backend.

### Local URLs

- **Frontend App:** `http://localhost:5173`
- **Backend API:** `http://127.0.0.1:8000`
- **Backend API Docs (Swagger UI):** `http://127.0.0.1:8000/docs`
