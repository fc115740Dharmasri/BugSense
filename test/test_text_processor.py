"""Unit tests for src.nlp.text_processor."""

import math

import pandas as pd
import pytest

from src.nlp.text_processor import (
    clean_text,
    combine_summary_and_description,
    preprocess_bug_report,
    preprocess_reports,
)


def test_combine_summary_and_description():
    assert combine_summary_and_description("Crash on startup", "App freezes") == (
        "Crash on startup App freezes"
    )
    assert combine_summary_and_description("Only summary", None) == "Only summary"
    assert combine_summary_and_description("", "Only description") == "Only description"
    assert combine_summary_and_description(None, float("nan")) == ""


def test_clean_text_preserves_technical_tokens_and_lowercases():
    raw = (
        "Error 0x80070005 in C:\\app\\terminalService.ts (v1.89.0)! "
        "ERR_CONNECTION_REFUSED doesn't recover on utf-8."
    )
    cleaned = clean_text(raw)

    assert cleaned == (
        "error 0x80070005 in c app terminalservice.ts v1.89.0 "
        "err_connection_refused doesnt recover on utf-8"
    )


def test_clean_text_removes_markdown_noise_and_normalizes_whitespace():
    raw = "### Steps:\n\n-   Click `Save`   \r\n---   \t  [Done]..."
    assert clean_text(raw) == "steps click save done"


@pytest.mark.parametrize("bad_input", [None, "", "   \n\t ", float("nan"), math.nan, pd.NA])
def test_empty_and_missing_input_handling(bad_input):
    assert clean_text(bad_input) == ""
    assert preprocess_bug_report(bad_input, bad_input) == ""


def test_preprocess_bug_report_handles_partial_missing_fields():
    assert preprocess_bug_report("Window freezes!", None) == "window freezes"
    assert preprocess_bug_report(None, "Error code: EACCES") == "error code eacces"


def test_preprocess_reports_validates_length():
    result = preprocess_reports(["Bug A", "Bug B"], ["Desc A", None])
    assert result == ["bug a desc a", "bug b"]

    with pytest.raises(ValueError, match="same length"):
        preprocess_reports(["Bug A"], ["Desc A", "Desc B"])


def test_literal_null_none_nan_strings_preserved():
    assert clean_text("null") == "null"
    assert clean_text("None") == "none"
    assert clean_text("NaN") == "nan"
    assert preprocess_bug_report("null", "Crash when value is NaN in Chromium 472") == (
        "null crash when value is nan in chromium 472"
    )
    assert preprocess_bug_report("null", None) == "null"
    assert preprocess_bug_report("null", float("nan")) == "null"
