import re

import pytest

from orqa.agents.modes import (
    MAX_CONTEXT_LEN,
    MAX_MODEL_LEN,
    MAX_MODES,
    MAX_NAME_LEN,
    STARTER_MODES,
    add_mode,
    edit_mode,
    ensure_starter_modes,
    generate_mode_id,
    load_modes,
    modes_file,
    remove_mode,
    reset_mode,
    resolve_mode,
)


@pytest.fixture(autouse=True)
def _isolated_home(tmp_path, monkeypatch):
    monkeypatch.setenv("ORQA_HOME", str(tmp_path / "data"))


def _add(**overrides):
    base = dict(name="planner", cli="command-code", context="Plan first, write no code.")
    base.update(overrides)
    return add_mode(**base)


def test_add_mode_round_trip():
    mode = _add()
    assert mode.name == "planner"
    assert mode.cli == "command-code"
    assert mode.model is None

    loaded = load_modes()
    assert len(loaded) == 1
    assert loaded[0].id == mode.id
    assert loaded[0].context == "Plan first, write no code."


def test_modes_file_is_camel_case_on_disk():
    _add()
    raw = modes_file().read_text(encoding="utf-8")
    assert "createdAt" in raw
    assert "created_at" not in raw


def test_resolve_by_id_and_name():
    mode = _add()
    assert resolve_mode(mode.id).name == "planner"
    assert resolve_mode("planner").id == mode.id
    assert resolve_mode("nope") is None


def test_add_mode_trims_name_and_context():
    mode = _add(name="  planner  ", context="  Plan first.  ")
    assert mode.name == "planner"
    assert mode.context == "Plan first."


def test_validation_rejects_bad_input():
    with pytest.raises(ValueError):
        _add(name="")
    with pytest.raises(ValueError):
        _add(name="x" * (MAX_NAME_LEN + 1))
    with pytest.raises(ValueError):
        _add(context="x" * (MAX_CONTEXT_LEN + 1))
    with pytest.raises(ValueError):
        _add(model="m" * (MAX_MODEL_LEN + 1))
    with pytest.raises(ValueError):
        _add(cli="cursor")


def test_add_mode_rejects_duplicate_name():
    _add()
    with pytest.raises(ValueError):
        _add()


def test_add_mode_enforces_max_modes():
    for i in range(MAX_MODES):
        _add(name=f"mode-{i}")
    with pytest.raises(ValueError):
        _add(name="one-too-many")


def test_load_modes_handles_missing_and_corrupt_file():
    assert load_modes() == []
    modes_file().parent.mkdir(parents=True, exist_ok=True)
    modes_file().write_text("{ this is not json", encoding="utf-8")
    assert load_modes() == []


def test_generate_mode_id_format():
    assert re.fullmatch(r"mode-\d+-[0-9a-f]{5}", generate_mode_id())


def test_remove_mode():
    mode = _add()
    assert remove_mode(mode.id) is True
    assert load_modes() == []
    assert remove_mode(mode.id) is False


def test_ensure_starter_modes_creates_defaults():
    created = ensure_starter_modes()
    names = {m.name for m in created}
    assert names == {"coding", "planning", "review"}
    assert len(load_modes()) == 3


def test_ensure_starter_modes_is_idempotent():
    ensure_starter_modes()
    second = ensure_starter_modes()
    assert second == []
    assert len(load_modes()) == 3


def test_ensure_starter_modes_respects_user_mode():
    add_mode(name="coding", cli="command-code", context="My personal style.")
    created = ensure_starter_modes()
    assert {m.name for m in created} == {"planning", "review"}
    coding = load_modes()[0]
    assert coding.context == "My personal style."


def test_ensure_starter_modes_respects_max_modes():
    for i in range(MAX_MODES):
        add_mode(name=f"custom-{i}", cli="command-code", context="c")
    assert ensure_starter_modes() == []
    assert len(load_modes()) == MAX_MODES

def test_edit_mode_updates_in_place():
    mode = _add()
    updated = edit_mode(
        mode_id=mode.id,
        name="planner-v2",
        cli="command-code",
        context="Plan harder.",
        model="model-x",
    )
    assert updated.id == mode.id
    assert updated.name == "planner-v2"
    assert updated.context == "Plan harder."
    assert updated.model == "model-x"
    loaded = load_modes()
    assert loaded[0].id == mode.id
    assert loaded[0].name == "planner-v2"


def test_edit_mode_returns_none_for_unknown_id():
    assert edit_mode(mode_id="nope", name="x", cli="command-code", context="c") is None


def test_edit_mode_rejects_duplicate_name():
    _add(name="one")
    second = _add(name="two")
    with pytest.raises(ValueError):
        edit_mode(mode_id=second.id, name="one", cli="command-code", context="c")


def test_edit_mode_validates_input():
    mode = _add()
    with pytest.raises(ValueError):
        edit_mode(mode_id=mode.id, name="", cli="command-code", context="c")


def test_reset_mode_restores_starter():
    ensure_starter_modes()
    coding = resolve_mode("coding")
    edit_mode(mode_id=coding.id, name="coding", cli="command-code", context="Changed it.")
    reset = reset_mode(coding.id)
    assert reset.context == STARTER_MODES[0]["context"]
    assert reset.cli == "command-code"


def test_reset_mode_rejects_custom_mode():
    custom = _add(name="custom")
    with pytest.raises(ValueError):
        reset_mode(custom.id)


def test_reset_mode_returns_none_for_unknown_id():
    assert reset_mode("nope") is None

