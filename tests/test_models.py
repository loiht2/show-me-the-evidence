from evrca.models import _read_key


def test_reads_label_and_key_pair(tmp_path):
    p = tmp_path / "credentials"
    p.write_text("gemini\nFAKE-KEY-123\n")
    assert _read_key(p) == "FAKE-KEY-123"


def test_reads_env_style(tmp_path):
    p = tmp_path / "credentials"
    p.write_text("GOOGLE_API_KEY=FAKE-KEY-456\n")
    assert _read_key(p) == "FAKE-KEY-456"
