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
    assert 0 <= get_threshold(config, "Apache") <= 1
    assert 0 <= get_threshold(config, "Eclipse") <= 1
    assert 0 <= get_threshold(config, "KDE") <= 1
    assert 0 <= get_threshold(config, "Chromium") <= 1
    assert 0 <= get_threshold(config, "Chrome") <= 1
    assert 0 <= get_threshold(config, "Firefox for Android") <= 1
    assert 0 <= get_threshold(config, "fenix") <= 1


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
        {"top_k": 5, "default_threshold": 0.5, "thresholds": {"safari": 0.5}},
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


@pytest.mark.parametrize("project", ["safari", "", None, 5])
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


# ------------------------------- Apache / Eclipse / KDE & performance paths
@pytest.mark.parametrize(
    ("project", "candidates", "query", "expected_top_id"),
    [
        (
            "apache",
            [
                {"bug_id": 10, "summary": "Log4j NullPointerException in Category.error 1.0.2", "description": ""},
                {"bug_id": 11, "summary": "Apache mod_ssl handshake fails", "description": ""},
            ],
            {"summary": "NullPointerException in Log4j Category.error 1.0.2", "description": ""},
            10,
        ),
        (
            "eclipse",
            [
                {"bug_id": 20, "summary": "Platform Team external editor fails to open file", "description": ""},
                {"bug_id": 21, "summary": "JDT compiler warning on unused import", "description": ""},
            ],
            {"summary": "External editor fails in Platform Team", "description": ""},
            20,
        ),
        (
            "kde",
            [
                {"bug_id": 30, "summary": "kdm does not reset session after logout", "description": ""},
                {"bug_id": 31, "summary": "kedit print dialog freezes", "description": ""},
            ],
            {"summary": "kdm fails to reset session on logout", "description": ""},
            30,
        ),
    ],
)
def test_apache_eclipse_kde_summary_only_detection(project, candidates, query, expected_top_id, tmp_path):
    docs = preprocess_reports([c["summary"] for c in candidates], [c["description"] for c in candidates])
    vec = create_tfidf_vectorizer(len(docs), min_df=1, max_df=1.0)
    vec.fit(docs)
    bundle = ProjectVectorizerBundle(project=project, vectorizer=vec)

    det = DuplicateDetector(
        config={"top_k": 5, "default_threshold": 0.30, "thresholds": {}},
        vectorizers={project: bundle},
        artifacts_dir=tmp_path,
    )
    res = det.detect(query, candidates, project)
    assert res.project == project
    assert res.status == STATUS_POSSIBLE_DUPLICATE
    assert res.matches[0].bug_id == expected_top_id
    assert len(res.matches) <= 5

    excluded = det.detect(query, candidates, project, exclude_bug_id=expected_top_id)
    assert expected_top_id not in [m.bug_id for m in excluded.matches]

    other_project = "firefox" if project != "firefox" else "vscode"
    with pytest.raises(FileNotFoundError):
        det.detect(query, candidates, other_project)


def test_rank_matches_large_array_fast_path_matches_stable_argsort():
    rng = np.random.default_rng(7)
    scores = rng.choice([0.0, 0.2, 0.5, 0.5, 0.8, 0.8], size=2500)
    scores[42] = 0.95
    scores[1999] = 0.95
    bug_ids = [f"bug-{i}" for i in range(len(scores))]

    got = rank_matches(scores, bug_ids, top_k=5, threshold=0.5)
    expected_order = [i for i in np.argsort(-scores, kind="stable")[:5] if scores[i] > 0]
    assert [m.bug_id for m in got] == [bug_ids[i] for i in expected_order]
    assert [m.similarity_score for m in got] == [float(scores[i]) for i in expected_order]
    assert [m.is_possible_duplicate for m in got] == [bool(scores[i] >= 0.5) for i in expected_order]

    # Also verify sparse-positive case where fewer than top_k scores are > 0
    mostly_zero = np.zeros(2500, dtype=float)
    mostly_zero[100] = 0.6
    mostly_zero[50] = 0.6
    got_sparse = rank_matches(mostly_zero, bug_ids, top_k=5, threshold=0.5)
    assert [m.bug_id for m in got_sparse] == ["bug-50", "bug-100"]


def test_chromium_detection_isolation_and_self_exclusion(tmp_path):
    chrom_cands = [
        {
            "bug_id": 50016,
            "summary": "about:plugins fails to disable duplicate flash plugin",
            "description": "NPSWF32.dll cannot be disabled individually in Chromium 472",
        },
        {
            "bug_id": 50017,
            "summary": "Blink flexbox crash during window resize",
            "description": "",
        },
        {
            "bug_id": 50018,
            "summary": "Omnibox autocomplete hangs on malformed URL",
            "description": "Typing invalid scheme freezes omnibox suggestions",
        },
    ]
    docs = preprocess_reports(
        [c["summary"] for c in chrom_cands],
        [c["description"] for c in chrom_cands],
    )
    vec = create_tfidf_vectorizer(len(docs), min_df=1, max_df=1.0)
    vec.fit(docs)
    chrom_bundle = ProjectVectorizerBundle(project="chromium", vectorizer=vec)

    det = DuplicateDetector(
        config={"top_k": 5, "default_threshold": 0.50, "thresholds": {"chromium": 0.50}},
        vectorizers={"chromium": chrom_bundle},
        artifacts_dir=tmp_path,
    )

    res = det.detect(
        {
            "summary": "about:plugins fails to disable flash plugin",
            "description": "Cannot disable NPSWF32.dll in Chromium 472",
        },
        chrom_cands,
        "Google Chrome",
    )
    assert res.project == "chromium"
    assert res.status == STATUS_POSSIBLE_DUPLICATE
    assert res.matches[0].bug_id == 50016
    assert len(res.matches) <= 5

    excluded = det.detect(
        {
            "summary": "about:plugins fails to disable flash plugin",
            "description": "Cannot disable NPSWF32.dll in Chromium 472",
        },
        chrom_cands,
        "chromium",
        exclude_bug_id=50016,
    )
    assert 50016 not in [m.bug_id for m in excluded.matches]

    empty_desc_res = det.detect(
        {"summary": "Blink flexbox crash during window resize", "description": ""},
        chrom_cands,
        "chromium",
    )
    assert empty_desc_res.status == STATUS_POSSIBLE_DUPLICATE
    assert empty_desc_res.matches[0].bug_id == 50017

    # Must NOT reuse Chromium vectorizer for Firefox
    with pytest.raises(FileNotFoundError):
        det.detect(
            {"summary": "Blink crash", "description": ""},
            chrom_cands,
            "firefox",
        )


def test_chromium_top5_ranking_thresholds_empty_corpus_and_unsaved_report(tmp_path):
    chrom_cands = [
        {"bug_id": 1, "summary": "Blink layout crash in flexbox container", "description": "Crash in LayoutFlexibleBox.cpp"},
        {"bug_id": 2, "summary": "Blink flexbox layout crash on resize", "description": "LayoutFlexibleBox.cpp null pointer"},
        {"bug_id": 3, "summary": "Blink layout crash on grid item", "description": "LayoutGrid crash in Blink"},
        {"bug_id": 4, "summary": "Blink crash during style recalc", "description": "Blink CSS style crash"},
        {"bug_id": 5, "summary": "Layout flexbox overflow in Blink", "description": "Flexbox overflow rendering"},
        {"bug_id": 6, "summary": "Blink tab crash on canvas draw", "description": "Canvas 2D Blink crash"},
        {"bug_id": 7, "summary": "Chromium bookmark bar icon alignment", "description": "Bookmark toolbar spacing issue"},
    ]
    docs = preprocess_reports([c["summary"] for c in chrom_cands], [c["description"] for c in chrom_cands])
    vec = create_tfidf_vectorizer(len(docs), min_df=1, max_df=1.0)
    vec.fit(docs)
    bundle = ProjectVectorizerBundle(project="chromium", vectorizer=vec)
    det = DuplicateDetector(
        config={"top_k": 5, "default_threshold": 0.50, "thresholds": {"chromium": 0.50}},
        vectorizers={"chromium": bundle},
        artifacts_dir=tmp_path,
    )

    # New unsaved report (not present in candidates, exclude_bug_id=None) returns top 5 sorted descending
    unsaved = {"summary": "Blink layout crash in flexbox", "description": "Crash in LayoutFlexibleBox.cpp"}
    res = det.detect(unsaved, chrom_cands, "chromium")
    assert res.project == "chromium"
    assert res.status == STATUS_POSSIBLE_DUPLICATE
    assert len(res.matches) == 5
    scores = [m.similarity_score for m in res.matches]
    assert scores == sorted(scores, reverse=True)
    assert res.matches[0].bug_id == 1

    # Threshold override controls status without rejecting the report
    strict = det.detect(unsaved, chrom_cands, "chromium", threshold=0.99)
    assert strict.status == STATUS_NO_STRONG_MATCH
    assert strict.threshold == 0.99

    # Empty candidate corpus returns no_strong_match cleanly
    empty_res = det.detect(unsaved, [], "chromium")
    assert empty_res.status == STATUS_NO_STRONG_MATCH
    assert empty_res.num_candidates == 0
    assert empty_res.matches == []


def test_firefox_android_detection_top5_self_exclusion_and_desktop_isolation(tmp_path):
    fa_cands = [
        {"bug_id": 1, "summary": "Crash in FragmentManager.ensureExecReady on Android", "description": "androidx IllegalStateException in Fenix"},
        {"bug_id": 2, "summary": "FragmentManager IllegalStateException crash on Android tab switch", "description": "Fenix androidx crash"},
        {"bug_id": 3, "summary": "Android Fenix crash during fragment transaction", "description": "FragmentManager crash"},
        {"bug_id": 4, "summary": "Android app crash on resume in Fenix", "description": "Fragment lifecycle crash"},
        {"bug_id": 5, "summary": "Fenix Android crash opening settings", "description": "Settings fragment exception"},
        {"bug_id": 6, "summary": "Android Fenix toolbar animation crash", "description": "Crash in toolbar view"},
        {"bug_id": 7, "summary": "Bookmark folder rename fails", "description": "Unable to save bookmark title"},
    ]
    docs = preprocess_reports([c["summary"] for c in fa_cands], [c["description"] for c in fa_cands])
    vec = create_tfidf_vectorizer(len(docs), min_df=1, max_df=1.0)
    vec.fit(docs)
    fa_bundle = ProjectVectorizerBundle(project="firefox_android", vectorizer=vec)

    det = DuplicateDetector(
        config={"top_k": 5, "default_threshold": 0.50, "thresholds": {"firefox_android": 0.70}},
        vectorizers={"firefox_android": fa_bundle},
        artifacts_dir=tmp_path,
    )

    # New unsaved report returns Top 5 sorted descending and triggers possible_duplicate
    unsaved = {
        "summary": "Crash in FragmentManager.ensureExecReady on Android",
        "description": "androidx IllegalStateException in Fenix",
    }
    res = det.detect(unsaved, fa_cands, "Firefox for Android")
    assert res.project == "firefox_android"
    assert res.threshold == 0.70
    assert res.status == STATUS_POSSIBLE_DUPLICATE
    assert len(res.matches) == 5
    scores = [m.similarity_score for m in res.matches]
    assert scores == sorted(scores, reverse=True)
    assert res.matches[0].bug_id == 1

    # Self-exclusion removes bug_id=1 cleanly
    excl = det.detect(unsaved, fa_cands, "fenix", exclude_bug_id=1)
    assert 1 not in [m.bug_id for m in excl.matches]
    assert excl.num_candidates == 6

    # Unrelated report returns no_strong_match
    unrel = det.detect({"summary": "Printer margin wrong", "description": "PDF header clipped"}, fa_cands, "firefox_android")
    assert unrel.status == STATUS_NO_STRONG_MATCH

    # Empty candidate corpus returns no_strong_match cleanly
    empty_res = det.detect(unsaved, [], "firefox_android")
    assert empty_res.status == STATUS_NO_STRONG_MATCH and empty_res.num_candidates == 0

    # Strict isolation: must NOT reuse firefox_android vectorizer for Desktop Firefox
    with pytest.raises(FileNotFoundError):
        det.detect(unsaved, fa_cands, "firefox")
