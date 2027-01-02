"""BugSense NLP preprocessing and TF-IDF vectorization package."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from src.nlp.text_processor import (
        clean_text,
        combine_summary_and_description,
        preprocess_bug_report,
        preprocess_reports,
    )
    from src.nlp.vectorizer import (
        DEFAULT_ARTIFACTS_DIR,
        DEFAULT_DATA_DIR,
        SUPPORTED_PROJECTS,
        ProjectVectorizerBundle,
        VectorizedReport,
        fit_and_save_project_vectorizer,
        fit_project_vectorizer,
        get_artifact_path,
        get_dataset_path,
        load_project_dataset,
        load_vectorizer,
        normalize_project_name,
        process_and_vectorize_report,
        save_vectorizer,
        transform_reports,
        transform_text,
    )

_TEXT_PROCESSOR_EXPORTS = {
    "clean_text",
    "combine_summary_and_description",
    "preprocess_bug_report",
    "preprocess_reports",
}

_VECTORIZER_EXPORTS = {
    "DEFAULT_ARTIFACTS_DIR",
    "DEFAULT_DATA_DIR",
    "ProjectVectorizerBundle",
    "SUPPORTED_PROJECTS",
    "VectorizedReport",
    "fit_and_save_project_vectorizer",
    "fit_project_vectorizer",
    "get_artifact_path",
    "get_dataset_path",
    "load_project_dataset",
    "load_vectorizer",
    "normalize_project_name",
    "process_and_vectorize_report",
    "save_vectorizer",
    "transform_reports",
    "transform_text",
}

__all__ = sorted(_TEXT_PROCESSOR_EXPORTS | _VECTORIZER_EXPORTS)


def __getattr__(name: str) -> Any:
    if name in _TEXT_PROCESSOR_EXPORTS:
        module = import_module("src.nlp.text_processor")
        return getattr(module, name)
    if name in _VECTORIZER_EXPORTS:
        module = import_module("src.nlp.vectorizer")
        return getattr(module, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
