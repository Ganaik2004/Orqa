import pytest

from orqa.daemon.config import save_config
from orqa.daemon.run import _load_browser_epoch


@pytest.fixture(autouse=True)
def _isolated_home(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))


def test_load_browser_epoch_defaults_to_zero():
    assert _load_browser_epoch() == 0


def test_load_browser_epoch_reads_saved_value():
    save_config({"browserEpoch": 7})
    assert _load_browser_epoch() == 7


def test_load_browser_epoch_rejects_garbage():
    save_config({"browserEpoch": "tomorrow"})
    assert _load_browser_epoch() == 0


def test_load_browser_epoch_survives_next_read():
    save_config({"port": 7421, "browserEpoch": 3})
    assert _load_browser_epoch() == 3