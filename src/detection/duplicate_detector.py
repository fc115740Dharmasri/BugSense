"""Duplicate detection for BugSense (Member 2).

Member 1's module turns text into TF-IDF vectors. This module takes those vectors and:

1. compares a NEW bug report with the PREVIOUS reports of the SAME project (cosine similarity),
2. ranks the previous reports from most to least similar,
3. returns the top matches,
4. decides "possible_duplicate" or "no_strong_match" using a threshold from the config file.

The backend (Member 3) only needs ONE call:

    from src.detection import detect_duplicates

    result = detect_duplicates(
        new_report={"summary": "...", "description": "..."},
        candidates=[{"bug_id": 1001, "summary": "...", "description": "..."}, ...],  # same project only
        project="firefox",            # "firefox" or "vscode" (the category)
        exclude_bug_id=None,          # set this when an existing report is edited and re-checked
    )
    result.to_dict()                  # JSON-friendly dictionary for the API response
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Union

import numpy as np
from scipy.sparse import vstack
from sklearn.metrics.pairwise import cosine_similarity

from src.nlp.vectorizer import (
    ProjectVectorizerBundle,
    load_vectorizer,
    normalize_project_name,
    process_and_vectorize_report,
    transform_reports,
)

DEFAULT_CONFIG_PATH = Path(__file__).with_name("matching_config.json")
CONFIG_ENV_VAR = "BUGSENSE_MATCHING_CONFIG"

STATUS_POSSIBLE_DUPLICATE = "possible_duplicate"
STATUS_NO_STRONG_MATCH = "no_strong_match"


# --------------------------------------------------------------------------- #
# Configuration (threshold and top_k live in matching_config.json)
# --------------------------------------------------------------------------- #
def _check_threshold(value: Any, name: str = "threshold") -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number between 0 and 1, got {value!r}.")
    if not 0.0 <= float(value) <= 1.0:
        raise ValueError(f"{name} must be between 0 and 1, got {value}.")
    return float(value)


def _check_top_k(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"top_k must be a whole number of at least 1, got {value!r}.")
    return value


def load_config(path: Optional[Union[str, Path]] = None) -> Dict[str, Any]:
    """Read and validate the matching configuration.

    Order of choice: the ``path`` argument, then the BUGSENSE_MATCHING_CONFIG
    environment variable, then ``matching_config.json`` next to this file.
    """
    resolved = Path(path or os.environ.get(CONFIG_ENV_VAR) or DEFAULT_CONFIG_PATH)
    if not resolved.exists():
        raise FileNotFoundError(f"Matching config file not found: {resolved}")
    raw = json.loads(resolved.read_text(encoding="utf-8"))

    config: Dict[str, Any] = {
        "top_k": _check_top_k(raw.get("top_k", 5)),
        "default_threshold": _check_threshold(raw.get("default_threshold"), "default_threshold"),
        "thresholds": {},
    }
    for project, value in (raw.get("thresholds") or {}).items():
        config["thresholds"][normalize_project_name(project)] = _check_threshold(
            value, f"thresholds[{project}]"
        )
    return config


def get_threshold(config: Mapping[str, Any], project: str) -> float:
    """Threshold for one project (falls back to the default threshold)."""
    return config["thresholds"].get(normalize_project_name(project), config["default_threshold"])


# --------------------------------------------------------------------------- #
# Result objects
# --------------------------------------------------------------------------- #
@dataclass
class Match:
    bug_id: Any
    similarity_score: float  # 0 to 1
    is_possible_duplicate: bool  # True when the score reaches the threshold

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bug_id": self.bug_id,
            "similarity_score": round(self.similarity_score, 4),
            "is_possible_duplicate": self.is_possible_duplicate,
        }


@dataclass
class DetectionResult:
    project: str
    status: str  # "possible_duplicate" or "no_strong_match"
    threshold: float
    top_k: int
    num_candidates: int  # how many previous reports were compared
    matches: List[Match] = field(default_factory=list)  # best first, only scores above 0

    @property
    def top_score(self) -> float:
        return self.matches[0].similarity_score if self.matches else 0.0

    @property
    def possible_duplicates(self) -> List[Match]:
        return [m for m in self.matches if m.is_possible_duplicate]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project": self.project,
            "status": self.status,
            "threshold": self.threshold,
            "top_k": self.top_k,
            "num_candidates": self.num_candidates,
            "top_score": round(self.top_score, 4),
            "matches": [m.to_dict() for m in self.matches],
        }


# --------------------------------------------------------------------------- #
# Core ranking step (pure function, easy to test)
# --------------------------------------------------------------------------- #
def rank_matches(
    scores: np.ndarray,
    bug_ids: Sequence[Any],
    top_k: int,
    threshold: float,
) -> List[Match]:
    """Sort scores from high to low and return the best ``top_k`` (score > 0)."""
    scores = np.asarray(scores, dtype=float).ravel()
    if len(scores) != len(bug_ids):
        raise ValueError("scores and bug_ids must have the same length.")
    # stable sort: equal scores keep their original order
    order = np.argsort(-scores, kind="stable")[:top_k]
    return [
        Match(bug_ids[i], float(scores[i]), bool(scores[i] >= threshold))
        for i in order
        if scores[i] > 0
    ]


# --------------------------------------------------------------------------- #
# The detector
# --------------------------------------------------------------------------- #
def _read_report_text(report: Mapping[str, Any]) -> tuple:
    if not isinstance(report, Mapping):
        raise TypeError("new_report must be a dictionary with 'summary' and 'description'.")
    summary = report.get("summary", report.get("Summary"))
    description = report.get("description", report.get("Description"))
    return summary, description


class DuplicateDetector:
    """Compares a new bug report with earlier reports of the same project.

    Create it ONCE when the backend starts. The fitted vectorizers are loaded
    from ``artifacts/`` the first time each project is used and then reused.
    """

    def __init__(
        self,
        config: Optional[Mapping[str, Any]] = None,
        vectorizers: Optional[Mapping[str, ProjectVectorizerBundle]] = None,
        artifacts_dir: Optional[Union[str, Path]] = None,
    ) -> None:
        self.config = dict(config) if config is not None else load_config()
        self._bundles: Dict[str, ProjectVectorizerBundle] = {
            normalize_project_name(name): bundle for name, bundle in (vectorizers or {}).items()
        }
        self._artifacts_dir = artifacts_dir
        # (project, vectorizer, bug_id) -> (text fingerprint, vector). Reports already
        # vectorized are not processed again; an edited report is detected by its fingerprint.
        self._row_cache: Dict[tuple, tuple] = {}

    def get_bundle(self, project: str) -> ProjectVectorizerBundle:
        """Return the fitted vectorizer of ONE project (loaded once, then cached)."""
        project = normalize_project_name(project)
        if project not in self._bundles:
            kwargs = {"artifacts_dir": self._artifacts_dir} if self._artifacts_dir else {}
            self._bundles[project] = load_vectorizer(project, **kwargs)
        return self._bundles[project]

    def _candidate_matrix(self, bundle, project: str, bug_ids: List[Any], texts: List[tuple]):
        """TF-IDF matrix of the earlier reports; only new or edited reports are vectorized."""
        keys = [(project, id(bundle.vectorizer), str(b)) for b in bug_ids]
        prints = [hash((str(s or ""), str(d or ""))) for s, d in texts]
        missing = [i for i, (k, fp) in enumerate(zip(keys, prints))
                   if self._row_cache.get(k, (None, None))[0] != fp]
        if missing:
            fresh = transform_reports(bundle, [texts[i] for i in missing]).tocsr()
            for position, i in enumerate(missing):
                self._row_cache[keys[i]] = (prints[i], fresh[position])
        return vstack([self._row_cache[k][1] for k in keys], format="csr")

    def detect(
        self,
        new_report: Mapping[str, Any],
        candidates: Sequence[Mapping[str, Any]],
        project: str,
        *,
        exclude_bug_id: Any = None,
        top_k: Optional[int] = None,
        threshold: Optional[float] = None,
    ) -> DetectionResult:
        """Check ``new_report`` against ``candidates`` (earlier reports of the SAME project).

        Raises ValueError for a bad project name, empty report text, bad top_k or
        bad threshold. A project with no earlier reports is not an error: the
        result is simply "no_strong_match".
        """
        project = normalize_project_name(project)
        top_k = self.config["top_k"] if top_k is None else _check_top_k(top_k)
        threshold = (
            get_threshold(self.config, project)
            if threshold is None
            else _check_threshold(threshold)
        )

        # 1. Member 1: clean the new report and turn it into a TF-IDF vector
        bundle = self.get_bundle(project)
        summary, description = _read_report_text(new_report)
        new_vector = process_and_vectorize_report(
            project, summary, description, vectorizer=bundle
        ).vector

        # 2. Keep only usable candidates (drop the report itself when it is being edited)
        bug_ids: List[Any] = []
        texts: List[tuple] = []
        seen = set()
        for item in candidates or []:
            if not isinstance(item, Mapping) or "bug_id" not in item:
                raise ValueError("Every candidate must be a dictionary with a 'bug_id'.")
            key = str(item["bug_id"])
            if key in seen or (exclude_bug_id is not None and key == str(exclude_bug_id)):
                continue
            seen.add(key)
            bug_ids.append(item["bug_id"])
            texts.append((item.get("summary", item.get("Summary")),
                          item.get("description", item.get("Description"))))

        if not bug_ids:  # first report of a project
            return DetectionResult(project, STATUS_NO_STRONG_MATCH, threshold, top_k, 0, [])

        # 3. Member 1: vectors of the earlier reports (same vectorizer = same "language")
        candidate_matrix = self._candidate_matrix(bundle, project, bug_ids, texts)

        # 4. Cosine similarity + ranking + threshold decision
        scores = cosine_similarity(new_vector, candidate_matrix).ravel()
        matches = rank_matches(scores, bug_ids, top_k, threshold)
        status = (
            STATUS_POSSIBLE_DUPLICATE
            if any(m.is_possible_duplicate for m in matches)
            else STATUS_NO_STRONG_MATCH
        )
        return DetectionResult(project, status, threshold, top_k, len(bug_ids), matches)


_default_detector: Optional[DuplicateDetector] = None


def get_default_detector() -> DuplicateDetector:
    """Shared detector so the vectorizers are loaded only once."""
    global _default_detector
    if _default_detector is None:
        _default_detector = DuplicateDetector()
    return _default_detector


def detect_duplicates(
    new_report: Mapping[str, Any],
    candidates: Sequence[Mapping[str, Any]],
    project: str,
    *,
    exclude_bug_id: Any = None,
    top_k: Optional[int] = None,
    threshold: Optional[float] = None,
) -> DetectionResult:
    """Function the backend calls. See the module docstring for an example."""
    return get_default_detector().detect(
        new_report,
        candidates,
        project,
        exclude_bug_id=exclude_bug_id,
        top_k=top_k,
        threshold=threshold,
    )
