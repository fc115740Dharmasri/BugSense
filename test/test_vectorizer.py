"""Unit and integration tests for src.nlp.vectorizer."""

from pathlib import Path

import pandas as pd
import pytest
from sklearn.feature_extraction.text import TfidfVectorizer

from src.nlp.vectorizer import (
    ProjectVectorizerBundle,
    fit_and_save_project_vectorizer,
    fit_project_vectorizer,
    load_vectorizer,
    normalize_project_name,
    process_and_vectorize_report,
    save_vectorizer,
    transform_reports,
    transform_text,
)


def _write_project_csv(base_dir: Path, project: str, rows: list[dict]) -> Path:
    project_dir = base_dir / project
    project_dir.mkdir(parents=True, exist_ok=True)
    csv_path = project_dir / f"{project}_bugs_final.csv"
    pd.DataFrame(rows).to_csv(csv_path, index=False)
    return csv_path


@pytest.fixture
def sample_data_dir(tmp_path: Path) -> Path:
    data_dir = tmp_path / "data"
    _write_project_csv(
        data_dir,
        "vscode",
        [
            {
                "Issue id": 101,
                "Summary": "Integrated terminal crashes on split",
                "Description": "Splitting pwsh terminal throws error in terminalService.ts v1.89.0",
            },
            {
                "Issue id": 102,
                "Summary": "Keybinding configuration command name wrong",
                "Description": "Accessibility help shows incorrect command id for panel chat",
            },
            {
                "Issue id": 103,
                "Summary": "Extension host crash during workspace reload",
                "Description": "Extension host terminates with ERR_IPC_DISCONNECTED",
            },
        ],
    )
    _write_project_csv(
        data_dir,
        "firefox",
        [
            {
                "Issue id": 201,
                "Summary": "Address bar does not elide long origin",
                "Description": "Mozilla Firefox 71.0 shows full subdomain instead of eliding origin",
            },
            {
                "Issue id": 202,
                "Summary": "Tab crash in Gecko rendering engine",
                "Description": "Browser tab crashes when WebGL canvas loses context",
            },
            {
                "Issue id": 203,
                "Summary": "Bookmark sync fails with 0x80070005",
                "Description": "Firefox sync reports access denied error after profile update",
            },
        ],
    )
    return data_dir


def test_normalize_project_name():
    assert normalize_project_name("VS Code") == "vscode"
    assert normalize_project_name("Visual Studio Code") == "vscode"
    assert normalize_project_name("Mozilla Firefox") == "firefox"

    with pytest.raises(ValueError, match="Unsupported project"):
        normalize_project_name("safari")


def test_fit_separate_project_vectorizers_and_keep_vocabularies_separate(sample_data_dir: Path):
    vscode_bundle = fit_project_vectorizer("vscode", data_dir=sample_data_dir)
    firefox_bundle = fit_project_vectorizer("firefox", data_dir=sample_data_dir)

    assert vscode_bundle.project == "vscode"
    assert firefox_bundle.project == "firefox"
    assert vscode_bundle.metadata["num_documents"] == 3
    assert firefox_bundle.metadata["num_documents"] == 3

    vscode_vocab = set(vscode_bundle.vectorizer.vocabulary_.keys())
    firefox_vocab = set(firefox_bundle.vectorizer.vocabulary_.keys())

    assert "terminalservice.ts" in vscode_vocab
    assert "terminalservice.ts" not in firefox_vocab
    assert "gecko" in firefox_vocab
    assert "gecko" not in vscode_vocab


def test_transform_new_report_and_batch_reports(sample_data_dir: Path):
    bundle = fit_project_vectorizer("vscode", data_dir=sample_data_dir)

    vec = transform_text(
        bundle,
        summary="Terminal split fails",
        description="Crash in terminalService.ts on 1.89.0",
    )
    assert vec.shape == (1, len(bundle.vectorizer.vocabulary_))
    assert vec.nnz > 0

    df_batch = pd.DataFrame(
        [
            {"Summary": "Terminal crashes", "Description": "pwsh terminal split error"},
            {"Summary": "Panel chat keybinding", "Description": "command name incorrect"},
        ]
    )
    matrix = transform_reports(bundle, df_batch)
    assert matrix.shape == (2, len(bundle.vectorizer.vocabulary_))
    assert matrix.nnz > 0


def test_save_and_load_vectorizer_roundtrip(sample_data_dir: Path, tmp_path: Path):
    artifacts_dir = tmp_path / "artifacts"
    bundle, saved_path = fit_and_save_project_vectorizer(
        "firefox",
        data_dir=sample_data_dir,
        artifacts_dir=artifacts_dir,
    )

    assert saved_path == artifacts_dir / "firefox_tfidf_vectorizer.joblib"
    assert saved_path.exists()
    assert saved_path.with_suffix(".metadata.json").exists()

    loaded_bundle = load_vectorizer("firefox", artifacts_dir=artifacts_dir)
    assert isinstance(loaded_bundle, ProjectVectorizerBundle)
    assert loaded_bundle.project == "firefox"
    assert loaded_bundle.metadata["vocabulary_size"] == len(bundle.vectorizer.vocabulary_)

    original_vec = transform_text(bundle, "Address bar bug", "Firefox 71.0 origin elision")
    loaded_vec = transform_text(loaded_bundle, "Address bar bug", "Firefox 71.0 origin elision")
    assert (original_vec - loaded_vec).nnz == 0


def test_process_and_vectorize_report_backend_interface(sample_data_dir: Path, tmp_path: Path):
    artifacts_dir = tmp_path / "artifacts"
    fit_and_save_project_vectorizer("vscode", data_dir=sample_data_dir, artifacts_dir=artifacts_dir)
    fit_and_save_project_vectorizer("firefox", data_dir=sample_data_dir, artifacts_dir=artifacts_dir)

    result = process_and_vectorize_report(
        project="VS Code",
        summary="Terminal Crash!",
        description="See terminalService.ts (v1.89.0)",
        artifacts_dir=artifacts_dir,
    )

    assert result.project == "vscode"
    assert result.processed_text == "terminal crash see terminalservice.ts v1.89.0"
    assert result.vector.shape == (1, result.num_features)
    assert result.vector.nnz > 0

    vscode_bundle = load_vectorizer("vscode", artifacts_dir=artifacts_dir)
    with pytest.raises(ValueError, match="belongs to project|not 'firefox'"):
        process_and_vectorize_report(
            project="firefox",
            summary="Bug",
            description="Details",
            vectorizer=vscode_bundle,
        )


def test_error_handling_for_missing_empty_and_invalid_inputs(tmp_path: Path):
    missing_csv = tmp_path / "does_not_exist.csv"
    with pytest.raises(FileNotFoundError):
        fit_project_vectorizer("vscode", dataset_path=missing_csv)

    empty_csv = tmp_path / "empty.csv"
    empty_csv.write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="empty"):
        fit_project_vectorizer("vscode", dataset_path=empty_csv)

    bad_cols_csv = tmp_path / "bad_cols.csv"
    pd.DataFrame([{"Issue id": 1, "Title": "Missing Summary/Description"}]).to_csv(
        bad_cols_csv, index=False
    )
    with pytest.raises(ValueError, match="missing required column"):
        fit_project_vectorizer("firefox", dataset_path=bad_cols_csv)

    unfitted = TfidfVectorizer()
    with pytest.raises(ValueError, match="not fitted"):
        transform_text(unfitted, "Summary", "Description")

    with pytest.raises(ValueError, match="not fitted"):
        save_vectorizer(unfitted, project="vscode", artifacts_dir=tmp_path)

    with pytest.raises(FileNotFoundError):
        load_vectorizer("vscode", artifacts_dir=tmp_path / "missing_artifacts")


def test_summary_only_projects_apache_eclipse_kde(tmp_path: Path):
    assert normalize_project_name("Apache") == "apache"
    assert normalize_project_name("Eclipse") == "eclipse"
    assert normalize_project_name("KDE") == "kde"

    data_dir = tmp_path / "data"
    artifacts_dir = tmp_path / "artifacts"

    datasets = {
        "apache": [
            {"Issue id": 1, "Summary": "Log4j NullPointerException in Category.error 1.0.2", "Description": ""},
            {"Issue id": 2, "Summary": "Apache httpd mod_rewrite crash on startup", "Description": ""},
        ],
        "eclipse": [
            {"Issue id": 10, "Summary": "Platform Team external editor usability issue", "Description": ""},
            {"Issue id": 11, "Summary": "SWT widget flicker in Eclipse 2.0", "Description": ""},
        ],
        "kde": [
            {"Issue id": 20, "Summary": "kdm does not reset session after logout", "Description": ""},
            {"Issue id": 21, "Summary": "kghostview print range broken in beta3", "Description": ""},
        ],
    }

    loaded = {}
    for proj, rows in datasets.items():
        _write_project_csv(data_dir, proj, rows)
        bundle, saved_path = fit_and_save_project_vectorizer(
            proj, data_dir=data_dir, artifacts_dir=artifacts_dir
        )
        assert saved_path == artifacts_dir / f"{proj}_tfidf_vectorizer.joblib"
        loaded[proj] = load_vectorizer(proj, artifacts_dir=artifacts_dir)
        assert loaded[proj].project == proj
        assert loaded[proj].metadata["num_documents"] == 2

    # Summary-only transformation works cleanly with empty or None description
    res_apache = process_and_vectorize_report(
        "apache", "Log4j NullPointerException 1.0.2", "", vectorizer=loaded["apache"]
    )
    assert res_apache.project == "apache"
    assert res_apache.vector.nnz > 0

    res_kde = process_and_vectorize_report(
        "kde", "kdm session logout", None, vectorizer=loaded["kde"]
    )
    assert res_kde.project == "kde"
    assert res_kde.vector.nnz > 0

    # Vocabularies remain isolated across projects
    assert "log4j" in loaded["apache"].vectorizer.vocabulary_
    assert "log4j" not in loaded["eclipse"].vectorizer.vocabulary_
    assert "kdm" in loaded["kde"].vectorizer.vocabulary_
    assert "kdm" not in loaded["apache"].vectorizer.vocabulary_

    with pytest.raises(ValueError, match="not 'eclipse'"):
        process_and_vectorize_report("eclipse", "test", "", vectorizer=loaded["apache"])


def test_chromium_vectorizer_aliases_empty_desc_and_isolation(tmp_path: Path):
    assert normalize_project_name("chromium") == "chromium"
    assert normalize_project_name("Google Chromium") == "chromium"
    assert normalize_project_name("Chrome") == "chromium"
    assert normalize_project_name("Google Chrome") == "chromium"

    data_dir = tmp_path / "data"
    artifacts_dir = tmp_path / "artifacts"
    _write_project_csv(
        data_dir,
        "chromium",
        [
            {
                "Issue id": 50016,
                "Summary": "about:plugins fails to disable flash NPSWF32.dll",
                "Description": "Regression in Chromium 472 with C:\\WINDOWS\\system32\\NPSWF32.dll",
            },
            {
                "Issue id": 50017,
                "Summary": "Blink layout crash on flexbox resize",
                "Description": "",
            },
            {
                "Issue id": 102969,
                "Summary": "null",
                "Description": "Literal null title bug report",
            },
        ],
    )
    _write_project_csv(
        data_dir,
        "firefox",
        [
            {
                "Issue id": 1606532,
                "Summary": "Address bar does not elide origin",
                "Description": "Firefox Gecko origin elision bug",
            },
        ],
    )

    chrom_bundle, saved_path = fit_and_save_project_vectorizer(
        "chromium", data_dir=data_dir, artifacts_dir=artifacts_dir
    )
    assert saved_path == artifacts_dir / "chromium_tfidf_vectorizer.joblib"
    loaded_chrom = load_vectorizer("chromium", artifacts_dir=artifacts_dir)
    assert loaded_chrom.project == "chromium"
    assert loaded_chrom.metadata["num_documents"] == 3
    assert "null" in loaded_chrom.vectorizer.vocabulary_

    # Transform report with full description, empty description, and NaN description
    res_full = process_and_vectorize_report(
        "Google Chrome",
        "about:plugins flash bug",
        "NPSWF32.dll cannot be disabled",
        vectorizer=loaded_chrom,
    )
    assert res_full.project == "chromium"
    assert res_full.vector.nnz > 0

    res_empty_desc = process_and_vectorize_report(
        "chromium", "Blink layout crash", "", vectorizer=loaded_chrom
    )
    assert res_empty_desc.project == "chromium"
    assert res_empty_desc.vector.nnz > 0

    res_nan_desc = process_and_vectorize_report(
        "chromium", "null", float("nan"), vectorizer=loaded_chrom
    )
    assert res_nan_desc.processed_text == "null"
    assert res_nan_desc.vector.nnz > 0

    # Strictly isolated from Firefox
    ff_bundle = fit_project_vectorizer("firefox", data_dir=data_dir)
    assert "npswf32.dll" in loaded_chrom.vectorizer.vocabulary_
    assert "npswf32.dll" not in ff_bundle.vectorizer.vocabulary_
    with pytest.raises(ValueError, match="not 'firefox'"):
        process_and_vectorize_report("firefox", "Blink crash", "", vectorizer=loaded_chrom)
    with pytest.raises(ValueError, match="not 'chromium'"):
        process_and_vectorize_report("chromium", "Gecko bug", "", vectorizer=ff_bundle)


def test_firefox_android_vectorizer_aliases_and_strict_desktop_firefox_isolation(tmp_path: Path):
    assert normalize_project_name("firefox_android") == "firefox_android"
    assert normalize_project_name("Firefox for Android") == "firefox_android"
    assert normalize_project_name("fenix") == "firefox_android"
    assert normalize_project_name("Firefox") == "firefox"

    data_dir = tmp_path / "data"
    artifacts_dir = tmp_path / "artifacts"
    _write_project_csv(
        data_dir,
        "firefox_android",
        [
            {
                "Issue id": 1573950,
                "Summary": "Crash in FragmentManager.ensureExecReady on Android",
                "Description": "androidx.fragment.app.FragmentManager IllegalStateException on Fenix",
            },
            {
                "Issue id": 1573951,
                "Summary": "Android toolbar overlap in landscape mode",
                "Description": "",
            },
        ],
    )
    _write_project_csv(
        data_dir,
        "firefox",
        [
            {
                "Issue id": 1606532,
                "Summary": "Desktop address bar does not elide origin",
                "Description": "Windows 10 desktop Firefox 71.0 urlbar issue",
            },
        ],
    )

    fa_bundle, saved_path = fit_and_save_project_vectorizer(
        "firefox_android", data_dir=data_dir, artifacts_dir=artifacts_dir
    )
    assert saved_path == artifacts_dir / "firefox_android_tfidf_vectorizer.joblib"
    loaded_fa = load_vectorizer("Firefox for Android", artifacts_dir=artifacts_dir)
    assert loaded_fa.project == "firefox_android"
    assert loaded_fa.metadata["num_documents"] == 2

    # Transform both full-description and empty-description reports
    r_full = process_and_vectorize_report(
        "fenix", "FragmentManager crash", "IllegalStateException on Android", vectorizer=loaded_fa
    )
    assert r_full.project == "firefox_android"
    assert r_full.vector.nnz > 0

    r_empty = process_and_vectorize_report(
        "firefox_android", "Android toolbar landscape", "", vectorizer=loaded_fa
    )
    assert r_empty.project == "firefox_android"
    assert r_empty.vector.nnz > 0

    # Strict isolation from Desktop Firefox
    ff_desk = fit_project_vectorizer("firefox", data_dir=data_dir)
    assert "fenix" in loaded_fa.vectorizer.vocabulary_
    assert "fenix" not in ff_desk.vectorizer.vocabulary_
    with pytest.raises(ValueError, match="not 'firefox'"):
        process_and_vectorize_report("firefox", "toolbar bug", "", vectorizer=loaded_fa)
    with pytest.raises(ValueError, match="not 'firefox_android'"):
        process_and_vectorize_report("firefox_android", "urlbar bug", "", vectorizer=ff_desk)
