"""Shared BugSense domain constants, authoritative 7-category catalog, and UTC clock."""
from datetime import datetime, timezone

CATEGORIES = (
    "Firefox",
    "VS Code",
    "Apache",
    "Eclipse",
    "KDE",
    "Chromium",
    "Firefox for Android",
)

SUMMARY_ONLY_CATEGORIES = {"Apache", "Eclipse", "KDE"}
STATUSES = ("New", "Pending", "Duplicate")

# Authoritative 7 integrated NLP datasets (verified against data/ & src/detection/matching_config.json)
CATEGORY_CATALOG = (
    {
        "key": "firefox",
        "display_name": "Firefox",
        "description": "Submit and detect duplicate bug reports related to the Mozilla Firefox browser.",
        "similarity_threshold": 0.50,
        "has_descriptions": True,
        "relationship_type": "verified",
        "historical_report_count": 24226,
        "verified_pair_count": 2108,
        "predicted_pair_count": 0,
        "artifact_filename": "firefox_tfidf_vectorizer.joblib",
        "color_theme": "purple",
        "sort_order": 1,
    },
    {
        "key": "vscode",
        "display_name": "VS Code",
        "description": "Submit and detect duplicate bug reports related to Visual Studio Code.",
        "similarity_threshold": 0.50,
        "has_descriptions": True,
        "relationship_type": "verified",
        "historical_report_count": 32575,
        "verified_pair_count": 371,
        "predicted_pair_count": 0,
        "artifact_filename": "vscode_tfidf_vectorizer.joblib",
        "color_theme": "blue",
        "sort_order": 2,
    },
    {
        "key": "apache",
        "display_name": "Apache",
        "description": "Submit and detect duplicate bug reports related to Apache Software Foundation projects.",
        "similarity_threshold": 0.60,
        "has_descriptions": False,
        "relationship_type": "verified",
        "historical_report_count": 43988,
        "verified_pair_count": 3613,
        "predicted_pair_count": 0,
        "artifact_filename": "apache_tfidf_vectorizer.joblib",
        "color_theme": "green",
        "sort_order": 3,
    },
    {
        "key": "eclipse",
        "display_name": "Eclipse",
        "description": "Submit and detect duplicate bug reports related to the Eclipse IDE and platform.",
        "similarity_threshold": 0.70,
        "has_descriptions": False,
        "relationship_type": "verified",
        "historical_report_count": 503063,
        "verified_pair_count": 52341,
        "predicted_pair_count": 0,
        "artifact_filename": "eclipse_tfidf_vectorizer.joblib",
        "color_theme": "purple",
        "sort_order": 4,
    },
    {
        "key": "kde",
        "display_name": "KDE",
        "description": "Submit and detect duplicate bug reports related to the KDE desktop and applications.",
        "similarity_threshold": 0.65,
        "has_descriptions": False,
        "relationship_type": "verified",
        "historical_report_count": 363780,
        "verified_pair_count": 81653,
        "predicted_pair_count": 0,
        "artifact_filename": "kde_tfidf_vectorizer.joblib",
        "color_theme": "blue",
        "sort_order": 5,
    },
    {
        "key": "chromium",
        "display_name": "Chromium",
        "description": "Submit and detect duplicate bug reports related to the Google Chrome / Chromium browser.",
        "similarity_threshold": 0.50,
        "has_descriptions": True,
        "relationship_type": "predicted_unverified",
        "historical_report_count": 382911,
        "verified_pair_count": 0,
        "predicted_pair_count": 17783,
        "artifact_filename": "chromium_tfidf_vectorizer.joblib",
        "color_theme": "green",
        "sort_order": 6,
    },
    {
        "key": "firefox_android",
        "display_name": "Firefox for Android",
        "description": "Submit and detect duplicate bug reports related to Mozilla Firefox for Android.",
        "similarity_threshold": 0.70,
        "has_descriptions": True,
        "relationship_type": "verified",
        "historical_report_count": 24435,
        "verified_pair_count": 1722,
        "predicted_pair_count": 0,
        "artifact_filename": "firefox_android_tfidf_vectorizer.joblib",
        "color_theme": "purple",
        "sort_order": 7,
    },
)

KEY_TO_DISPLAY_CATEGORY = {item["key"]: item["display_name"] for item in CATEGORY_CATALOG}
DISPLAY_TO_KEY_CATEGORY = {item["display_name"].lower(): item["key"] for item in CATEGORY_CATALOG}


def utcnow() -> datetime:
    """Naive UTC timestamp for consistent SQLite and PostgreSQL storage."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
