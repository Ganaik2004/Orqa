from pathlib import Path

import pytest

from orqa.agents.command_code import create_command_code_plugin
from orqa.agents.plugin import ComposePromptInput, LaunchConfig, PromptDelivery
from orqa.agents.registry import (
    check_binary,
    ensure_binary_on_path,
    resolve_binary,
    resolve_plugin,
)
from orqa.types import Channel


def test_command_code_identity_and_defaults():
    p = create_command_code_plugin()
    assert p.name() == "command-code"
    assert p.default_model() == ""
    assert p.prompt_delivery() is PromptDelivery.POST_LAUNCH
    assert p.binary_name() == "command-code"


def test_command_code_launch_command_and_env():
    p = create_command_code_plugin()
    assert p.get_launch_command(LaunchConfig()) == ["command-code"]
    assert p.get_launch_command(LaunchConfig(model="claude-sonnet-4-6")) == [
        "command-code",
        "-m",
        "claude-sonnet-4-6",
    ]
    assert p.get_environment(LaunchConfig()) == {}


def test_command_code_ready_signal_has_no_sentinel():
    sig = create_command_code_plugin().get_ready_signal()
    assert sig.sentinel is None
    assert sig.fallback_ms == 15_000


def test_command_code_compose_is_post_launch():
    result = create_command_code_plugin().compose_launch_prompt(
        ComposePromptInput(
            system_prompt="x",
            task_prompt="write a README",
            session_id="s",
            system_prompt_file="/tmp/p.txt",
            launch_cfg=LaunchConfig(),
        )
    )
    assert result.use_shell is False
    assert result.shell_line is None
    assert result.post_launch_input == "write a README"
    assert result.post_launch_submit is True


def test_command_code_default_channel_is_tmux():
    assert create_command_code_plugin().default_channel() is Channel.TMUX


def test_resolve_plugin_command_code():
    assert resolve_plugin("command-code").name() == "command-code"


def test_resolve_plugin_unknown_raises():
    with pytest.raises(ValueError):
        resolve_plugin("bogus")


def test_resolve_binary_finds_sh():
    assert resolve_binary("sh", "/bin:/usr/bin") == Path("/bin/sh")


def test_check_binary():
    assert check_binary("sh") is True
    assert check_binary("definitely-not-a-real-binary") is False


def test_ensure_binary_on_path_ok():
    class _Sh:
        def binary_name(self) -> str:
            return "sh"

    ensure_binary_on_path(_Sh(), {"PATH": "/bin:/usr/bin"})


def test_ensure_binary_on_path_missing():
    class _Nope:
        def binary_name(self) -> str:
            return "definitely-not-a-real-binary"

    with pytest.raises(ValueError):
        ensure_binary_on_path(_Nope(), {"PATH": "/usr/bin:/bin"})



def test_resolve_binary_ignores_non_executable_file(tmp_path):
    prog = tmp_path / "tool"
    prog.write_text("#!/bin/sh\n")
    prog.chmod(0o644)  # exists, but not executable
    assert resolve_binary("tool", str(tmp_path)) is None
    prog.chmod(0o755)
    assert resolve_binary("tool", str(tmp_path)) == prog


def test_resolve_binary_ignores_relative_path_entries(tmp_path, monkeypatch):
    prog = tmp_path / "tool"
    prog.write_text("#!/bin/sh\n")
    prog.chmod(0o755)
    monkeypatch.chdir(tmp_path)
    assert resolve_binary("tool", ".") is None


def test_ensure_binary_error_names_binary_and_path():
    class _Nope:
        def binary_name(self) -> str:
            return "definitely-not-a-real-binary"

    with pytest.raises(ValueError, match="definitely-not-a-real-binary"):
        ensure_binary_on_path(_Nope(), {"PATH": "/usr/bin"})


def test_command_code_plugin_has_every_protocol_method():
    p = create_command_code_plugin()
    for name in (
        "name", "default_model", "prompt_delivery", "get_launch_command",
        "get_environment", "get_ready_signal", "compose_launch_prompt",
        "default_channel", "binary_name",
    ):
        assert callable(getattr(p, name)), name