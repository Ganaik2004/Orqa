from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Protocol

from orqa.types import Channel


class PromptDelivery(Enum):
    INLINE = auto()
    POST_LAUNCH = auto()

@dataclass(frozen = True)
class ReadySignal:
    sentinel : str | None
    fallback_ms : int

@dataclass
class LaunchConfig:
    model : str | None = None

@dataclass
class ComposePromptResult:
    use_shell: bool = False
    shell_line: str | None = None
    launch_args: list[str] | None = None
    post_launch_input: str | None = None
    post_launch_submit: bool = False

@dataclass
class ComposePromptInput:
    system_prompt: str
    task_prompt: str | None
    session_id: str
    system_prompt_file: str
    launch_cfg: LaunchConfig = field(default_factory=LaunchConfig)

class AgentPlugin(Protocol):
    def name(self) -> str: ...
    def default_model(self) -> str: ...
    def prompt_delivery(self) -> PromptDelivery: ...
    def get_launch_command(self, cfg: LaunchConfig) -> list[str]: ...
    def get_environment(self, cfg: LaunchConfig) -> dict[str, str]: ...
    def get_ready_signal(self) -> ReadySignal: ...
    def compose_launch_prompt(self, input: ComposePromptInput) -> ComposePromptResult: ...
    def default_channel(self) -> Channel: ...
    def binary_name(self) -> str: ...



