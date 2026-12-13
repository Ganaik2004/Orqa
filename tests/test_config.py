
import pytest

from orqa.daemon.config import config_path, load_config, save_config


@pytest.fixture(autouse=True)
def _isolated_home(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))


def test_save_then_load_round_trip():
    data = {"port": 7424, "pid": 12345}
    save_config(data)
    assert load_config() == data


def test_load_missing_file_returns_empty_dict():
    assert load_config() == {}


def test_load_corrupt_file_returns_empty_dict():
    config_path().parent.mkdir(parents=True, exist_ok=True)
    config_path().write_text("{ this is not json", encoding="utf-8")
    assert load_config() == {}


def test_save_creates_parent_dirs():
    save_config({"port": 7421})
    assert config_path().exists()


def test_save_is_private_0600():
    save_config({"port": 7421})
    mode = config_path().stat().st_mode & 0o777
    assert mode == 0o600


def test_save_overwrites_previous_content():
    save_config({"port": 7421})
    save_config({"port": 9000})
    assert load_config() == {"port": 9000}


def test_no_tmp_file_left_behind():
    save_config({"port": 7421})
    leftovers = list(config_path().parent.glob("*.tmp"))
    assert leftovers == []