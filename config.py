from dataclasses import dataclass


@dataclass
class Config:
    HOST: str = "127.0.0.1"
    PORT: int = 8080
    DEFAULT_MODEL: str = "sonnet"  # Claude model to use
    MAX_TOKENS: int = 4096
