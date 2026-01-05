import json
import asyncio
from typing import AsyncIterator, Optional, List
from claude_agent_sdk import (
    query,
    ClaudeAgentOptions,
    AssistantMessage,
    TextBlock,
    ToolUseBlock,
    ResultMessage,
)
from models import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    ChatCompletionChunk,
    ChatMessage,
    Choice,
    StreamChoice,
    DeltaMessage,
    Usage,
    ToolCall,
    FunctionCall,
)
import uuid
from time import time


def convert_openai_messages_to_prompt(messages: List[ChatMessage]) -> tuple[str, str]:
    """Convert OpenAI-style messages to Claude prompt format."""
    system_prompt = ""
    conversation_parts = []

    for msg in messages:
        if msg.role == "system":
            system_prompt = msg.content if isinstance(msg.content, str) else ""
        elif msg.role == "user":
            if isinstance(msg.content, str):
                conversation_parts.append(f"User: {msg.content}")
            elif isinstance(msg.content, list):
                # Handle multimodal content
                text_parts = []
                for block in msg.content:
                    if isinstance(block, dict):
                        if block.get("type") == "text":
                            text_parts.append(block.get("text", ""))
                        elif block.get("type") == "image_url":
                            # Note: Image handling depends on Claude SDK capabilities
                            text_parts.append("[Image provided]")
                conversation_parts.append(f"User: {' '.join(text_parts)}")
        elif msg.role == "assistant":
            if msg.content:
                conversation_parts.append(f"Assistant: {msg.content}")
            if msg.tool_calls:
                for tc in msg.tool_calls:
                    conversation_parts.append(
                        f"Assistant called tool: {tc.function.name}({tc.function.arguments})"
                    )
        elif msg.role == "tool":
            conversation_parts.append(f"Tool result ({msg.name}): {msg.content}")

    return system_prompt, "\n\n".join(conversation_parts)


def convert_tools_to_claude_format(tools: Optional[List]) -> List[str]:
    """Convert OpenAI tool definitions to Claude allowed_tools format."""
    if not tools:
        return []

    # Claude Code SDK uses built-in tools like Read, Write, Bash, etc.
    # For custom functions, we'd need MCP servers
    allowed = ["Read", "Write", "Bash", "Grep", "Glob", "WebFetch"]
    return allowed


async def generate_completion(
    request: ChatCompletionRequest,
) -> ChatCompletionResponse:
    """Generate a non-streaming completion using Claude Agent SDK."""

    system_prompt, prompt = convert_openai_messages_to_prompt(request.messages)

    options = ClaudeAgentOptions(
        model=(
            request.model.replace("claude-", "")
            if request.model.startswith("claude-")
            else "sonnet"
        ),
        system_prompt=system_prompt or "You are a helpful assistant.",
        max_turns=10,
    )

    if request.tools:
        options.allowed_tools = convert_tools_to_claude_format(request.tools)

    response_text = ""
    tool_calls = []
    input_tokens = 0
    output_tokens = 0

    async for message in query(prompt=prompt, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    response_text += block.text
                elif isinstance(block, ToolUseBlock):
                    tool_calls.append(
                        ToolCall(
                            id=f"call_{uuid.uuid4().hex[:8]}",
                            type="function",
                            function=FunctionCall(
                                name=block.name,
                                arguments=json.dumps(block.input or {}),
                            ),
                        )
                    )
        elif isinstance(message, ResultMessage):
            if hasattr(message, "usage") and message.usage:
                input_tokens = message.usage.get("input_tokens", 0)
                output_tokens = message.usage.get("output_tokens", 0)

    response_message = ChatMessage(
        role="assistant",
        content=response_text if response_text else None,
        tool_calls=tool_calls if tool_calls else None,
    )

    return ChatCompletionResponse(
        model=request.model,
        choices=[Choice(message=response_message, finish_reason="stop")],
        usage=Usage(
            prompt_tokens=input_tokens,
            completion_tokens=output_tokens,
            total_tokens=input_tokens + output_tokens,
        ),
    )


async def generate_stream(
    request: ChatCompletionRequest,
) -> AsyncIterator[ChatCompletionChunk]:
    """Generate a streaming completion using Claude Agent SDK."""

    system_prompt, prompt = convert_openai_messages_to_prompt(request.messages)

    options = ClaudeAgentOptions(
        model=(
            request.model.replace("claude-", "")
            if request.model.startswith("claude-")
            else "sonnet"
        ),
        system_prompt=system_prompt or "You are a helpful assistant.",
        max_turns=10,
    )

    if request.tools:
        options.allowed_tools = convert_tools_to_claude_format(request.tools)

    chunk_id = f"chatcmpl-{uuid.uuid4().hex[:12]}"
    created = int(time())

    # Send initial role chunk
    yield ChatCompletionChunk(
        id=chunk_id,
        created=created,
        model=request.model,
        choices=[StreamChoice(delta=DeltaMessage(role="assistant"))],
    )

    async for message in query(prompt=prompt, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    # Stream text in smaller chunks for better UX
                    text = block.text
                    chunk_size = 10
                    for i in range(0, len(text), chunk_size):
                        yield ChatCompletionChunk(
                            id=chunk_id,
                            created=created,
                            model=request.model,
                            choices=[
                                StreamChoice(
                                    delta=DeltaMessage(content=text[i : i + chunk_size])
                                )
                            ],
                        )
                        await asyncio.sleep(0.01)

                elif isinstance(block, ToolUseBlock):
                    # Stream tool call
                    yield ChatCompletionChunk(
                        id=chunk_id,
                        created=created,
                        model=request.model,
                        choices=[
                            StreamChoice(
                                delta=DeltaMessage(
                                    tool_calls=[
                                        {
                                            "index": 0,
                                            "id": f"call_{uuid.uuid4().hex[:8]}",
                                            "type": "function",
                                            "function": {
                                                "name": block.name,
                                                "arguments": json.dumps(
                                                    block.input or {}
                                                ),
                                            },
                                        }
                                    ]
                                )
                            )
                        ],
                    )

    # Send final chunk with finish_reason
    yield ChatCompletionChunk(
        id=chunk_id,
        created=created,
        model=request.model,
        choices=[StreamChoice(delta=DeltaMessage(), finish_reason="stop")],
    )
