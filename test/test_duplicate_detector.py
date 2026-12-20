"""Tests for src/detection/duplicate_detector.py (Member 2).

These tests build a tiny vectorizer in memory, so they do NOT need the
artifacts/ folder or the CSV datasets.
"""

import json
import numpy as np
import pytest
from sklearn.metrics.pairwise import cosine_similarity

from src.detection import (
    STATUS_NO_STRONG_MATCH,
    STATUS_POSSIBLE_DUPLICATE,
    DuplicateDetector,
    detect_duplicates,
    load_config,
    rank_matches,
)
from src.detection.duplicate_detector import get_threshold
from src.nlp.text_processor import preprocess_reports
from src.nlp.vectorizer import ProjectVectorizerBundle, create_tfidf_vectorizer, transform_reports

TRAINING = [
    ("Application crashes when clicking login button", "The app closes unexpectedly after pressing login"),
    ("Password reset email not received", "I never get the reset email in my inbox"),
    ("Dashboard takes too long to load", "The dashboard is very slow and shows a spinner"),
    ("File upload fails with error", "Uploading a pdf stops with a network error"),
    ("Dark mode text unreadable", "Some labels are grey on black in dark mode"),
    ("Video playback stutters", "Video freezes every few seconds"),
]

CANDIDATES = [
    {"bug_id": 1, "summary": "Login button crashes the app", "description": "App closes after I press login"},
    {"bug_id": 2, "summary": "Reset email not received", "description": "No password reset email arrives"},
    {"bug_id": 3, "summary": "Slow dashboard", "description": "Dashboard takes very long to load"},
    {"bug_id": 4, "summary": "Upload error", "description": "pdf upload fails with network error"},
]

LOGIN_REPORT = {"summary": "App crashes on login", "description": "Clicking the login button closes the application"}


def make_bundle(project="firefox"):
    docs = preprocess_reports([s for s, _ in TRAINING], [d for _, d in TRAINING])
    vec = create_tfidf_vectorizer(len(docs), min_df=1, max_df=1.0)
    vec.fit(docs)
    return ProjectVectorizerBundle(project=project, vectorizer=vec)


@pytest.fixture()
def detector():
    config = {"top_k": 5, "default_threshold": 0.30, "thresholds": {"firefox": 0.30}}
    return DuplicateDetector(config=config, vectorizers={"firefox": make_bundle()})


# ------------------------------------------------------------------ rank_matches
def test_rank_matches_sorts_high_to_low():
    matches = rank_matches(np.array([0.1, 0.9, 0.5]), ["a", "b", "c"], top_k=3, threshold=0.4)
    assert [m.bug_id for m in matches] == ["b", "c", "a"]
    assert [m.is_possible_duplicate for m in matches] == [True, True, False]


def test_rank_matches_respects_top_k():
    assert len(rank_matches(np.array([0.1, 0.2, 0.3, 0.4]), [1, 2, 3, 4], top_k=2, threshold=0.5)) == 2


def test_rank_matches_skips_zero_scores():
    assert rank_matches(np.array([0.0, 0.0]), [1, 2], top_k=5, threshold=0.5) == []


def test_rank_matches_threshold_is_inclusive():
    assert rank_matches(np.array([0.5]), [1], top_k=1, threshold=0.5)[0].is_possible_duplicate


def test_rank_matches_equal_scores_keep_original_order():
    matches = rank_matches(np.array([0.4, 0.4, 0.4]), ["x", "y", "z"], top_k=3, threshold=0.9)
    assert [m.bug_id for m in matches] == ["x", "y", "z"]


def test_rank_matches_length_mismatch():
    with pytest.raises(ValueError):
        rank_matches(np.array([0.1, 0.2]), [1], top_k=1, threshold=0.5)


# ------------------------------------------------------------------------ config
def test_shipped_config_is_valid():
    config = load_config()
    assert config["top_k"] >= 1
    assert 0 <= config["default_threshold"] <= 1
    assert 0 <= get_threshold(config, "Firefox") <= 1
    assert 0 <= get_threshold(config, "VS Code") <= 1


def test_config_from_custom_file(tmp_path):
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps({"top_k": 3, "default_threshold": 0.2, "thresholds": {"VS Code": 0.6}}))
    config = load_config(path)
    assert config["top_k"] == 3
    assert get_threshold(config, "vscode") == 0.6
    assert get_threshold(config, "firefox") == 0.2  # falls back to the default


def test_config_from_environment_variable(tmp_path, monkeypatch):
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps({"top_k": 2, "default_threshold": 0.7}))
    monkeypatch.setenv("BUGSENSE_MATCHING_CONFIG", str(path))
    assert load_config()["default_threshold"] == 0.7


@pytest.mark.parametrize(
    "bad",
    [
        {"top_k": 0, "default_threshold": 0.5},
        {"top_k": 5, "default_threshold": 1.5},
        {"top_k": 5},
        {"top_k": 5, "default_threshold": 0.5, "thresholds": {"firefox": -0.1}},
        {"top_k": 5, "default_threshold": 0.5, "thresholds": {"chrome": 0.5}},
    ],
)
def test_invalid_config_rejected(tmp_path, bad):
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps(bad))
    with pytest.raises(ValueError):
        load_config(path)


def test_missing_config_file():
    with pytest.raises(FileNotFoundError):
        load_config("does_not_exist.json")


# --------------------------------------------------------------------- detection
def test_similar_report_is_found_and_ranked_first(detector):
    result = detector.detect(LOGIN_REPORT, CANDIDATES, "firefox")
    assert result.status == STATUS_POSSIBLE_DUPLICATE
    assert result.matches[0].bug_id == 1
    assert result.matches[0].is_possible_duplicate


def test_matches_are_sorted_from_best_to_worst(detector):
    scores = [m.similarity_score for m in detector.detect(LOGIN_REPORT, CANDIDATES, "firefox").matches]
    assert scores == sorted(scores, reverse=True)


def test_unrelated_report_gives_no_strong_match(detector):
    unrelated = {"summary": "Printer margin wrong", "description": "Print preview cuts the page edge"}
    result = detector.detect(unrelated, CANDIDATES, "firefox")
    assert result.status == STATUS_NO_STRONG_MATCH
    assert result.possible_duplicates == []


def test_score_equals_plain_cosine_similarity(detector):
    bundle = detector.get_bundle("firefox")
    result = detector.detect(LOGIN_REPORT, CANDIDATES, "firefox")
    new_vec = bundle.vectorizer.transform(preprocess_reports([LOGIN_REPORT["summary"]], [LOGIN_REPORT["description"]]))
    cand = transform_reports(bundle, CANDIDATES)  # mappings with summary/description keys
    expected = cosine_similarity(new_vec, cand).ravel()
    got = {m.bug_id: m.similarity_score for m in result.matches}
    for cand_row, bug in zip(expected, CANDIDATES):
        if cand_row > 0:
            assert got[bug["bug_id"]] == pytest.approx(cand_row)


def test_top_k_is_respected(detector):
    assert len(detector.detect(LOGIN_REPORT, CANDIDATES, "firefox", top_k=2).matches) <= 2


def test_threshold_can_be_overridden(detector):
    strict = detector.detect(LOGIN_REPORT, CANDIDATES, "firefox", threshold=0.99)
    loose = detector.detect(LOGIN_REPORT, CANDIDATES, "firefox", threshold=0.01)
    assert strict.status == STATUS_NO_STRONG_MATCH
    assert loose.status == STATUS_POSSIBLE_DUPLICATE
    assert strict.threshold == 0.99


def test_threshold_comes_from_config(detector):
    assert detector.detect(LOGIN_REPORT, CANDIDATES, "firefox").threshold == 0.30


def test_report_is_not_compared_with_itself_when_excluded(detector):
    same_as_1 = {"summary": CANDIDATES[0]["summary"], "description": CANDIDATES[0]["description"]}
    assert detector.detect(same_as_1, CANDIDATES, "firefox").matches[0].bug_id == 1
    result = detector.detect(same_as_1, CANDIDATES, "firefox", exclude_bug_id=1)
    assert 1 not in [m.bug_id for m in result.matches]
    assert result.num_candidates == 3


def test_exclude_works_with_string_or_int_ids(detector):
    result = detector.detect(LOGIN_REPORT, CANDIDATES, "firefox", exclude_bug_id="1")
    assert 1 not in [m.bug_id for m in result.matches]


def test_no_previous_reports_is_not_an_error(detector):
    result = detector.detect(LOGIN_REPORT, [], "firefox")
    assert result.status == STATUS_NO_STRONG_MATCH
    assert result.matches == [] and result.num_candidates == 0


def test_only_candidate_excluded_gives_no_match(detector):
    result = detector.detect(LOGIN_REPORT, CANDIDATES[:1], "firefox", exclude_bug_id=1)
    assert result.status == STATUS_NO_STRONG_MATCH and result.num_candidates == 0


def test_duplicate_candidate_ids_are_counted_once(detector):
    result = detector.detect(LOGIN_REPORT, CANDIDATES + [CANDIDATES[0]], "firefox")
    assert result.num_candidates == 4


def test_candidates_with_missing_text_do_not_crash(detector):
    cands = CANDIDATES + [{"bug_id": 9, "summary": None, "description": None}]
    assert detector.detect(LOGIN_REPORT, cands, "firefox").num_candidates == 5


def test_new_report_with_only_unknown_words_gives_no_match(detector):
    result = detector.detect({"summary": "zzqx wobbleflux", "description": ""}, CANDIDATES, "firefox")
    assert result.status == STATUS_NO_STRONG_MATCH and result.matches == []


def test_summary_only_and_description_only_reports_work(detector):
    assert detector.detect({"summary": "login crash", "description": ""}, CANDIDATES, "firefox").matches
    assert detector.detect({"summary": None, "description": "login crash"}, CANDIDATES, "firefox").matches


def test_unicode_and_very_long_text(detector):
    long_report = {"summary": "login 💥 崩溃", "description": "login button crash " * 5000}
    assert detector.detect(long_report, CANDIDATES, "firefox").matches


# --------------------------------------------------------------- bad input
@pytest.mark.parametrize("report", [{"summary": "", "description": ""}, {"summary": "  ", "description": None}, {}])
def test_empty_new_report_is_rejected(detector, report):
    with pytest.raises(ValueError):
        detector.detect(report, CANDIDATES, "firefox")


def test_new_report_must_be_a_dictionary(detector):
    with pytest.raises(TypeError):
        detector.detect("just text", CANDIDATES, "firefox")


@pytest.mark.parametrize("project", ["chrome", "", None, 5])
def test_unsupported_project_is_rejected(detector, project):
    with pytest.raises(ValueError):
        detector.detect(LOGIN_REPORT, CANDIDATES, project)


def test_candidate_without_bug_id_is_rejected(detector):
    with pytest.raises(ValueError):
        detector.detect(LOGIN_REPORT, [{"summary": "x", "description": "y"}], "firefox")


@pytest.mark.parametrize("top_k", [0, -1, 2.5, "5", True])
def test_bad_top_k_rejected(detector, top_k):
    with pytest.raises(ValueError):
        detector.detect(LOGIN_REPORT, CANDIDATES, "firefox", top_k=top_k)


@pytest.mark.parametrize("threshold", [-0.1, 1.1, "0.5", [0.5]])
def test_bad_threshold_rejected(detector, threshold):
    with pytest.raises(ValueError):
        detector.detect(LOGIN_REPORT, CANDIDATES, "firefox", threshold=threshold)


# -------------------------------------------------- projects stay separate
def test_each_project_uses_its_own_vectorizer(tmp_path):
    det = DuplicateDetector(
        config={"top_k": 5, "default_threshold": 0.3, "thresholds": {}},
        vectorizers={"firefox": make_bundle("firefox")},
        artifacts_dir=tmp_path,  # empty folder: no VS Code vectorizer exists
    )
    assert det.detect(LOGIN_REPORT, CANDIDATES, "firefox").project == "firefox"
    with pytest.raises(FileNotFoundError):  # must NOT silently reuse the Firefox vectorizer
        det.detect(LOGIN_REPORT, CANDIDATES, "VS Code")


def test_project_aliases_are_accepted():
    det = DuplicateDetector(
        config={"top_k": 5, "default_threshold": 0.3, "thresholds": {}},
        vectorizers={"vscode": make_bundle("vscode")},
    )
    assert det.detect(LOGIN_REPORT, CANDIDATES, "VS Code").project == "vscode"


# ------------------------------------------------------------- API response
def test_result_is_json_serialisable(detector):
    payload = detector.detect(LOGIN_REPORT, CANDIDATES, "firefox").to_dict()
    decoded = json.loads(json.dumps(payload))
    assert set(decoded) == {"project", "status", "threshold", "top_k", "num_candidates", "top_score", "matches"}
    assert set(decoded["matches"][0]) == {"bug_id", "similarity_score", "is_possible_duplicate"}


# ------------------------------------------------------------------ speed cache
def test_cached_reports_are_not_vectorized_again(detector, monkeypatch):
    import src.detection.duplicate_detector as dd

    calls = []
    real = dd.transform_reports
    monkeypatch.setattr(dd, "transform_reports", lambda b, texts, **kw: calls.append(len(texts)) or real(b, texts, **kw))
    first = detector.detect(LOGIN_REPORT, CANDIDATES, "firefox")
    second = detector.detect(LOGIN_REPORT, CANDIDATES, "firefox")
    assert calls == [4]  # the second call reused all 4 vectors
    assert first.to_dict() == second.to_dict()


def test_edited_report_is_vectorized_again(detector):
    before = detector.detect(LOGIN_REPORT, CANDIDATES, "firefox")
    edited = [dict(c) for c in CANDIDATES]
    edited[0] = {"bug_id": 1, "summary": "Printer margin wrong", "description": "Print preview cuts page edge"}
    after = detector.detect(LOGIN_REPORT, edited, "firefox")
    assert before.matches[0].bug_id == 1
    assert 1 not in [m.bug_id for m in after.matches]  # the edited text shares no known word any more


# ------------------------------------------------------ top-level helper API
def test_detect_duplicates_top_level_helper(detector, monkeypatch):
    import src.detection.duplicate_detector as dd

    monkeypatch.setattr(dd, "get_default_detector", lambda: detector)
    result = detect_duplicates(LOGIN_REPORT, CANDIDATES, "firefox", exclude_bug_id=4)
    assert result.project == "firefox"
    assert result.status == STATUS_POSSIBLE_DUPLICATE
    assert result.matches[0].bug_id == 1
    assert result.num_candidates == 3
