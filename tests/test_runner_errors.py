from google.adk.models.google_llm import _ResourceExhaustedError

from evrca.runner import _error_kind


def test_adk_wrapped_quota_error_is_api():
    e = _ResourceExhaustedError.__new__(_ResourceExhaustedError)
    assert _error_kind(e) == "api"


def test_plain_exception_is_bug():
    assert _error_kind(KeyError("x")) == "bug"
