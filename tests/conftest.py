import pytest

from mini import build_mini_case


@pytest.fixture
def mini_case(tmp_path):
    return build_mini_case(tmp_path / "mini-0001")
