from orqa.agents.plugin import (
    AgentPlugin,
    ComposePromptInput,
    ComposePromptResult,
    LaunchConfig,
    PromptDelivery,
    ReadySignal,
)
from orqa.types import Channel


class CommandCodePlugin:
    def name(self) -> str:
        return "command-code"

    def default_model(self) -> str:
        return ""

    def prompt_delivery(self) -> PromptDelivery:
        return PromptDelivery.POST_LAUNCH

    def get_launch_command(self , cfg : LaunchConfig ) -> list[str]:
        args = ["command-code"]
        if cfg.model:
            args += ["-m" , cfg.model]

        return args

    def get_environment(self , cfg : LaunchConfig) -> dict[str , str]:
        return {}

    def get_ready_signal(self) -> ReadySignal:
        return ReadySignal(sentinel=None , fallback_ms = 15_000)

    def compose_launch_prompt(self , input : ComposePromptInput) -> ComposePromptResult:
        return ComposePromptResult(
            use_shell = False,
            post_launch_input = input.task_prompt,
            post_launch_submit = True
        )

    def default_channel(self) -> Channel:
        return Channel.TMUX

    def binary_name(self) -> str:
        return 'command-code'

def create_command_code_plugin() -> AgentPlugin:
    return CommandCodePlugin()

