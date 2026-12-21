"""TF-IDF vectorization and artifact management for BugSense.

Supports fitting, saving, loading, and transforming bug reports separately per
software project (``vscode``, ``firefox``, ``apache``, ``eclipse``, ``kde``,
``chromium``, and ``firefox_android``) using scikit-learn's ``TfidfVectorizer``
and ``joblib``.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple, Union

import joblib
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.utils.validation import check_is_fitted

from src.nlp.text_processor import preprocess_bug_report, preprocess_reports

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"

SUPPORTED_PROJECTS: Tuple[str, ...] = (
    "vscode",
    "firefox",
    "apache",
    "eclipse",
    "kde",
    "chromium",
    "firefox_android",
)

_PROJECT_ALIASES: Dict[str, str] = {
    "vscode": "vscode",
    "vs code": "vscode",
    "vs_code": "vscode",
    "vs-code": "vscode",
    "visual studio code": "vscode",
    "firefox": "firefox",
    "mozilla firefox": "firefox",
    "mozilla_firefox": "firefox",
    "mozilla-firefox": "firefox",
    "apache": "apache",
    "apache software foundation": "apache",
    "eclipse": "eclipse",
    "kde": "kde",
    "chromium": "chromium",
    "google chromium": "chromium",
    "google_chromium": "chromium",
    "google-chromium": "chromium",
    "chrome": "chromium",
    "google chrome": "chromium",
    "google_chrome": "chromium",
    "google-chrome": "chromium",
    "firefox_android": "firefox_android",
    "firefox-android": "firefox_android",
    "firefox for android": "firefox_android",
    "firefox_for_android": "firefox_android",
    "firefox-for-android": "firefox_android",
    "mozilla firefox for android": "firefox_android",
    "fenix": "firefox_android",
}

DEFAULT_DATASET_RELATIVE_PATHS: Dict[str, Path] = {
    "vscode": Path("vscode") / "vscode_bugs_final.csv",
    "firefox": Path("firefox") / "firefox_bugs_final.csv",
    "apache": Path("apache") / "apache_bugs_final.csv",
    "eclipse": Path("eclipse") / "eclipse_bugs_final.csv",
    "kde": Path("kde") / "kde_bugs_final.csv",
    "chromium": Path("chromium") / "chromium_bugs_final.csv",
    "firefox_android": Path("firefox_android") / "firefox_android_bugs_final.csv",
}

DEFAULT_ARTIFACT_FILENAMES: Dict[str, str] = {
    "vscode": "vscode_tfidf_vectorizer.joblib",
    "firefox": "firefox_tfidf_vectorizer.joblib",
    "apache": "apache_tfidf_vectorizer.joblib",
    "eclipse": "eclipse_tfidf_vectorizer.joblib",
    "kde": "kde_tfidf_vectorizer.joblib",
    "chromium": "chromium_tfidf_vectorizer.joblib",
    "firefox_android": "firefox_android_tfidf_vectorizer.joblib",
}

REQUIRED_COLUMNS: Tuple[str, ...] = ("Summary", "Description")

# Token regex keeps technical identifiers like 1.89.0, app.py, utf-8, err_timeout.
TECHNICAL_TOKEN_PATTERN = r"(?u)\b\w+(?:[._-]\w+)*\b"

VectorizerLike = Union[TfidfVectorizer, "ProjectVectorizerBundle"]


@dataclass
class ProjectVectorizerBundle:
    """Container pairing a fitted ``TfidfVectorizer`` with project metadata."""

    project: str
    vectorizer: TfidfVectorizer
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class VectorizedReport:
    """Output structure returned to backend / duplicate-detection modules."""

    project: str
    processed_text: str
    vector: csr_matrix
    num_features: int


def normalize_project_name(project: str) -> str:
    """Validate and normalize a supported project name."""
    if not isinstance(project, str) or not project.strip():
        raise ValueError(
            f"Project name must be a non-empty string. Supported projects: {SUPPORTED_PROJECTS}."
        )
    normalized = _PROJECT_ALIASES.get(project.strip().lower())
    if normalized is None:
        raise ValueError(
            f"Unsupported project '{project}'. Supported projects: {SUPPORTED_PROJECTS}."
        )
    return normalized


def get_dataset_path(
    project: str,
    dataset_path: Optional[Union[str, Path]] = None,
    data_dir: Union[str, Path] = DEFAULT_DATA_DIR,
) -> Path:
    """Resolve the CSV dataset path for a project."""
    normalized = normalize_project_name(project)
    if dataset_path is not None:
        return Path(dataset_path)
    return Path(data_dir) / DEFAULT_DATASET_RELATIVE_PATHS[normalized]


def get_artifact_path(
    project: str,
    artifact_path: Optional[Union[str, Path]] = None,
    artifacts_dir: Union[str, Path] = DEFAULT_ARTIFACTS_DIR,
) -> Path:
    """Resolve the ``.joblib`` artifact path for a project."""
    normalized = normalize_project_name(project)
    if artifact_path is not None:
        return Path(artifact_path)
    return Path(artifacts_dir) / DEFAULT_ARTIFACT_FILENAMES[normalized]


def load_project_dataset(
    project: str,
    dataset_path: Optional[Union[str, Path]] = None,
    data_dir: Union[str, Path] = DEFAULT_DATA_DIR,
) -> pd.DataFrame:
    """Load and validate a project's historical bug report CSV dataset."""
    normalized = normalize_project_name(project)
    resolved_path = get_dataset_path(normalized, dataset_path=dataset_path, data_dir=data_dir)

    if not resolved_path.exists():
        raise FileNotFoundError(
            f"Dataset file for project '{normalized}' not found at: {resolved_path}"
        )
    if not resolved_path.is_file():
        raise ValueError(
            f"Dataset path for project '{normalized}' is not a file: {resolved_path}"
        )
    if resolved_path.stat().st_size == 0:
        raise ValueError(
            f"Dataset file for project '{normalized}' is empty (0 bytes): {resolved_path}"
        )

    try:
        # keep_default_na=False preserves literal technical text such as "null", "None", or "NaN"
        df = pd.read_csv(resolved_path, keep_default_na=False)
    except pd.errors.EmptyDataError as exc:
        raise ValueError(
            f"Dataset file for project '{normalized}' contains no parseable data: {resolved_path}"
        ) from exc

    if df.empty:
        raise ValueError(
            f"Dataset for project '{normalized}' has 0 bug reports: {resolved_path}"
        )

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(
            f"Dataset for project '{normalized}' is missing required column(s): "
            f"{missing_cols}. Found columns: {list(df.columns)}"
        )

    return df


def _unwrap_vectorizer(vectorizer_or_bundle: VectorizerLike) -> Tuple[TfidfVectorizer, Optional[str]]:
    """Extract a fitted ``TfidfVectorizer`` and optional project name."""
    if isinstance(vectorizer_or_bundle, ProjectVectorizerBundle):
        vec = vectorizer_or_bundle.vectorizer
        project = vectorizer_or_bundle.project
    elif isinstance(vectorizer_or_bundle, TfidfVectorizer):
        vec = vectorizer_or_bundle
        project = None
    else:
        raise TypeError(
            "Expected a TfidfVectorizer or ProjectVectorizerBundle, "
            f"got {type(vectorizer_or_bundle).__name__}."
        )

    try:
        check_is_fitted(vec)
    except Exception as exc:
        raise ValueError("TfidfVectorizer is not fitted. Fit or load a vectorizer first.") from exc

    return vec, project


def create_tfidf_vectorizer(
    num_documents: int,
    **overrides: Any,
) -> TfidfVectorizer:
    """Create a configured ``TfidfVectorizer`` tailored to bug reports."""
    default_min_df = 2 if num_documents >= 10 else 1
    default_max_df = 0.95 if num_documents >= 10 else 1.0

    params: Dict[str, Any] = {
        "lowercase": False,  # Handled consistently by text_processor.py
        "token_pattern": TECHNICAL_TOKEN_PATTERN,
        "ngram_range": (1, 2),
        "min_df": default_min_df,
        "max_df": default_max_df,
        "max_features": 100_000,
        "sublinear_tf": True,
    }
    params.update(overrides)
    return TfidfVectorizer(**params)


def fit_project_vectorizer(
    project: str,
    dataset_path: Optional[Union[str, Path]] = None,
    data_dir: Union[str, Path] = DEFAULT_DATA_DIR,
    **vectorizer_kwargs: Any,
) -> ProjectVectorizerBundle:
    """Load a project's dataset, preprocess texts, and fit a separate TF-IDF vectorizer."""
    normalized = normalize_project_name(project)
    resolved_path = get_dataset_path(normalized, dataset_path=dataset_path, data_dir=data_dir)
    df = load_project_dataset(normalized, dataset_path=resolved_path, data_dir=data_dir)

    processed_docs = preprocess_reports(df["Summary"], df["Description"])
    if not any(doc for doc in processed_docs):
        raise ValueError(
            f"Dataset for project '{normalized}' contains no non-empty text after preprocessing."
        )

    vectorizer = create_tfidf_vectorizer(len(processed_docs), **vectorizer_kwargs)
    vectorizer.fit(processed_docs)

    try:
        stored_dataset_path = resolved_path.relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        stored_dataset_path = str(resolved_path)

    metadata: Dict[str, Any] = {
        "project": normalized,
        "dataset_path": stored_dataset_path,
        "num_documents": len(processed_docs),
        "vocabulary_size": len(vectorizer.vocabulary_),
        "vectorizer_params": {
            key: list(value) if isinstance(value, tuple) else str(value)
            if not isinstance(value, (int, float, bool, type(None)))
            else value
            for key, value in vectorizer.get_params().items()
        },
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    }

    return ProjectVectorizerBundle(
        project=normalized,
        vectorizer=vectorizer,
        metadata=metadata,
    )


def transform_text(
    vectorizer: VectorizerLike,
    summary: Optional[Any] = None,
    description: Optional[Any] = None,
    *,
    preprocessed_text: Optional[str] = None,
) -> csr_matrix:
    """Transform a single bug report into a TF-IDF vector using a fitted vectorizer."""
    vec, _ = _unwrap_vectorizer(vectorizer)

    if preprocessed_text is not None:
        if not isinstance(preprocessed_text, str):
            raise TypeError(
                f"preprocessed_text must be a str, got {type(preprocessed_text).__name__}."
            )
        text = preprocessed_text
    else:
        text = preprocess_bug_report(summary, description)

    if not text:
        raise ValueError(
            "Cannot transform an empty bug report. Provide non-empty summary or description."
        )

    return vec.transform([text])


def transform_reports(
    vectorizer: VectorizerLike,
    reports: Union[pd.DataFrame, Sequence[Tuple[Any, Any]], Sequence[Mapping[str, Any]]],
    summary_col: str = "Summary",
    description_col: str = "Description",
) -> csr_matrix:
    """Transform multiple bug reports into a sparse TF-IDF matrix."""
    vec, _ = _unwrap_vectorizer(vectorizer)

    if isinstance(reports, pd.DataFrame):
        if reports.empty:
            raise ValueError("Cannot transform an empty DataFrame of bug reports.")
        missing_cols = [c for c in (summary_col, description_col) if c not in reports.columns]
        if missing_cols:
            raise ValueError(
                f"DataFrame is missing required column(s): {missing_cols}."
            )
        processed_docs = preprocess_reports(reports[summary_col], reports[description_col])
    elif isinstance(reports, Iterable) and not isinstance(reports, (str, bytes)):
        rows = list(reports)
        if not rows:
            raise ValueError("Cannot transform an empty sequence of bug reports.")
        summaries: List[Any] = []
        descriptions: List[Any] = []
        for idx, row in enumerate(rows):
            if isinstance(row, Mapping):
                summaries.append(row.get(summary_col, row.get("summary")))
                descriptions.append(row.get(description_col, row.get("description")))
            elif isinstance(row, (tuple, list)) and len(row) == 2:
                summaries.append(row[0])
                descriptions.append(row[1])
            else:
                raise TypeError(
                    f"Report item at index {idx} must be a (summary, description) tuple or mapping."
                )
        processed_docs = preprocess_reports(summaries, descriptions)
    else:
        raise TypeError(
            "reports must be a pandas DataFrame or sequence of (summary, description) items."
        )

    return vec.transform(processed_docs)


def save_vectorizer(
    vectorizer: VectorizerLike,
    project: Optional[str] = None,
    output_path: Optional[Union[str, Path]] = None,
    artifacts_dir: Union[str, Path] = DEFAULT_ARTIFACTS_DIR,
    metadata: Optional[Dict[str, Any]] = None,
) -> Path:
    """Save a fitted vectorizer and its metadata to disk using joblib."""
    vec, inferred_project = _unwrap_vectorizer(vectorizer)

    target_project = project or inferred_project
    if target_project is None:
        raise ValueError(
            "Project name is required when saving a bare TfidfVectorizer."
        )
    normalized = normalize_project_name(target_project)
    resolved_output = get_artifact_path(
        normalized, artifact_path=output_path, artifacts_dir=artifacts_dir
    )
    resolved_output.parent.mkdir(parents=True, exist_ok=True)

    merged_metadata: Dict[str, Any] = {}
    if isinstance(vectorizer, ProjectVectorizerBundle):
        merged_metadata.update(vectorizer.metadata)
    if metadata:
        merged_metadata.update(metadata)
    merged_metadata.setdefault("project", normalized)
    merged_metadata.setdefault("vocabulary_size", len(vec.vocabulary_))

    payload = {
        "project": normalized,
        "vectorizer": vec,
        "metadata": merged_metadata,
    }
    joblib.dump(payload, resolved_output, compress=3)

    metadata_path = resolved_output.with_suffix(".metadata.json")
    metadata_path.write_text(json.dumps(merged_metadata, indent=2), encoding="utf-8")

    return resolved_output


def load_vectorizer(
    project: Optional[str] = None,
    artifact_path: Optional[Union[str, Path]] = None,
    artifacts_dir: Union[str, Path] = DEFAULT_ARTIFACTS_DIR,
) -> ProjectVectorizerBundle:
    """Load a previously saved project vectorizer bundle from disk."""
    if project is None and artifact_path is None:
        raise ValueError("Provide either 'project' or 'artifact_path' to load a vectorizer.")

    if project is not None:
        normalized = normalize_project_name(project)
        resolved_path = get_artifact_path(
            normalized, artifact_path=artifact_path, artifacts_dir=artifacts_dir
        )
    else:
        normalized = None
        resolved_path = Path(artifact_path)  # type: ignore[arg-type]

    if not resolved_path.exists():
        raise FileNotFoundError(
            f"Saved vectorizer artifact not found at: {resolved_path}"
        )

    loaded = joblib.load(resolved_path)

    if isinstance(loaded, ProjectVectorizerBundle):
        bundle = loaded
    elif isinstance(loaded, dict) and "vectorizer" in loaded:
        bundle = ProjectVectorizerBundle(
            project=loaded.get("project") or normalized or "unknown",
            vectorizer=loaded["vectorizer"],
            metadata=loaded.get("metadata", {}),
        )
    elif isinstance(loaded, TfidfVectorizer):
        bundle = ProjectVectorizerBundle(
            project=normalized or "unknown",
            vectorizer=loaded,
            metadata={"project": normalized or "unknown", "vocabulary_size": len(loaded.vocabulary_)},
        )
    else:
        raise ValueError(
            f"Invalid vectorizer artifact format in {resolved_path}: {type(loaded).__name__}"
        )

    if normalized is not None and bundle.project != normalized:
        raise ValueError(
            f"Loaded vectorizer belongs to project '{bundle.project}', "
            f"expected '{normalized}'."
        )

    check_is_fitted(bundle.vectorizer)
    return bundle


def fit_and_save_project_vectorizer(
    project: str,
    dataset_path: Optional[Union[str, Path]] = None,
    output_path: Optional[Union[str, Path]] = None,
    data_dir: Union[str, Path] = DEFAULT_DATA_DIR,
    artifacts_dir: Union[str, Path] = DEFAULT_ARTIFACTS_DIR,
    **vectorizer_kwargs: Any,
) -> Tuple[ProjectVectorizerBundle, Path]:
    """Convenience helper to fit a project's TF-IDF vectorizer and save it to disk."""
    bundle = fit_project_vectorizer(
        project=project,
        dataset_path=dataset_path,
        data_dir=data_dir,
        **vectorizer_kwargs,
    )
    saved_path = save_vectorizer(
        bundle,
        project=bundle.project,
        output_path=output_path,
        artifacts_dir=artifacts_dir,
    )
    return bundle, saved_path


def process_and_vectorize_report(
    project: str,
    summary: Optional[Any],
    description: Optional[Any],
    *,
    vectorizer: Optional[VectorizerLike] = None,
    artifact_path: Optional[Union[str, Path]] = None,
    artifacts_dir: Union[str, Path] = DEFAULT_ARTIFACTS_DIR,
) -> VectorizedReport:
    """Backend integration entrypoint for preprocessing and vectorizing a new bug report.

    Selects the specified project, uses the provided fitted vectorizer (or loads
    the saved artifact for that project), cleans the Summary and Description,
    and returns both the processed text and the sparse TF-IDF vector.
    """
    normalized = normalize_project_name(project)

    if vectorizer is None:
        bundle = load_vectorizer(
            project=normalized,
            artifact_path=artifact_path,
            artifacts_dir=artifacts_dir,
        )
    else:
        vec, vec_project = _unwrap_vectorizer(vectorizer)
        if vec_project is not None and vec_project != normalized:
            raise ValueError(
                f"Provided vectorizer is for project '{vec_project}', not '{normalized}'."
            )
        bundle = ProjectVectorizerBundle(project=normalized, vectorizer=vec)

    processed_text = preprocess_bug_report(summary, description)
    if not processed_text:
        raise ValueError(
            "Bug report contains no usable text after preprocessing."
        )

    vector = transform_text(bundle, preprocessed_text=processed_text)
    return VectorizedReport(
        project=normalized,
        processed_text=processed_text,
        vector=vector,
        num_features=vector.shape[1],
    )


def _build_cli_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Fit, save, or test BugSense project TF-IDF vectorizers."
    )
    parser.add_argument(
        "--project",
        choices=[*SUPPORTED_PROJECTS, "all"],
        default="all",
        help="Target project to fit (default: all).",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help="Directory containing project dataset folders.",
    )
    parser.add_argument(
        "--artifacts-dir",
        type=Path,
        default=DEFAULT_ARTIFACTS_DIR,
        help="Directory where fitted .joblib artifacts will be saved.",
    )
    return parser


def main() -> None:
    parser = _build_cli_parser()
    args = parser.parse_args()

    projects = SUPPORTED_PROJECTS if args.project == "all" else (args.project,)
    for proj in projects:
        bundle, saved_path = fit_and_save_project_vectorizer(
            project=proj,
            data_dir=args.data_dir,
            artifacts_dir=args.artifacts_dir,
        )
        print(
            f"[{bundle.project}] Fitted {bundle.metadata['num_documents']} reports | "
            f"vocab={bundle.metadata['vocabulary_size']} | saved={saved_path}"
        )


if __name__ == "__main__":
    main()
