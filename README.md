# Claude OpenAI Bridge

OpenAI-compatible API server powered by Claude Agent SDK. This bridge allows any application built for the OpenAI API to seamlessly use Claude through your Pro/Max subscription.

## Features

| Feature | Description |
|---------|-------------|
| Chat Completions | Full `/v1/chat/completions` endpoint |
| Streaming | Server-Sent Events matching OpenAI format |
| Tool/Function Calling | Converts to Claude's tool format |
| Multimodal (Vision) | Supports image URLs in messages |
| Pro/Max Auth | Uses Claude Code CLI authentication |

## Prerequisites

1. **Install Claude Code CLI** (required for the SDK):
   ```bash
   npm install -g @anthropic-ai/claude-code
   ```

2. **Authenticate with your Pro/Max subscription**:
   ```bash
   claude
   # Select "Log in with your subscription account"
   ```

3. **Install Python dependencies**:
   ```bash
   pip install -e .
   # or
   uv sync
   ```

## Usage

### Start the Server

```bash
python main.py
# or use the CLI command after installation
claude-openai-bridge
```

The server starts at `http://127.0.0.1:8080` by default.

### API Documentation

Once running, visit `http://127.0.0.1:8080/docs` for interactive API documentation.

### Use with OpenAI SDK

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://127.0.0.1:8080/v1",
    api_key="not-needed"  # Auth handled by Claude Code login
)

# Basic chat
response = client.chat.completions.create(
    model="claude-sonnet",
    messages=[{"role": "user", "content": "What is 2+2?"}]
)
print(response.choices[0].message.content)

# Streaming
for chunk in client.chat.completions.create(
    model="claude-sonnet",
    messages=[{"role": "user", "content": "Write a haiku"}],
    stream=True
):
    print(chunk.choices[0].delta.content or "", end="")
```

### Use with curl

```bash
curl http://127.0.0.1:8080/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "claude-sonnet",
    "messages": [{"role": "user", "content": "Hello!"}]
  }'
```

### Available Models

- `claude-sonnet` - Claude Sonnet (default)
- `claude-opus` - Claude Opus
- `claude-haiku` - Claude Haiku

## Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/v1/models` | GET | List available models |
| `/v1/chat/completions` | POST | Create chat completion |
| `/health` | GET | Health check |

## Configuration

Edit `config.py` to change default settings:

```python
@dataclass
class Config:
    HOST: str = "127.0.0.1"
    PORT: int = 8080
    DEFAULT_MODEL: str = "sonnet"
    MAX_TOKENS: int = 4096
```

## Project Structure

```
claude-code-openai/
├── main.py           # FastAPI server and entry point
├── config.py         # Configuration settings
├── models.py         # OpenAI-compatible Pydantic models
├── claude_backend.py # Bridge logic to Claude Agent SDK
├── pyproject.toml    # Project dependencies
└── README.md         # This file
```

## License

MIT
