flowchart LR
    CLI["orqa CLI"] -->|"add / list modes"| MODES[("modes.json")]
    CLI -->|"agent create --mode"| BUILDER["prompt_builder"]
    MODES -->|"mode context"| BUILDER
    RULES["AGENTS.md"] -->|"L3 rules"| BUILDER
    BUILDER -->|"system prompt"| SPAWN["spawn_session"]
    SPAWN -->|"tmux session"| TMUX["tmux"]
    POLLER["lifecycle poller"] -->|"1 snapshot / s"| TMUX
    POLLER -->|"writes state"| DB[("sessions table")]
    DB -->|"reads"| STATUS["status / summary"]