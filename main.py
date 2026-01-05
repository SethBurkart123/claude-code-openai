from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from config import Config
from models import ChatCompletionRequest
from claude_backend import generate_completion, generate_stream

app = FastAPI(
    title="Claude OpenAI Bridge",
    description="OpenAI-compatible API powered by Claude Agent SDK",
    version="1.0.0",
)
config = Config()


@app.get("/v1/models")
async def list_models():
    """List available models (OpenAI-compatible endpoint)."""
    return {
        "object": "list",
        "data": [
            {
                "id": "claude-sonnet",
                "object": "model",
                "created": 1700000000,
                "owned_by": "anthropic",
            },
            {
                "id": "claude-opus",
                "object": "model",
                "created": 1700000000,
                "owned_by": "anthropic",
            },
            {
                "id": "claude-haiku",
                "object": "model",
                "created": 1700000000,
                "owned_by": "anthropic",
            },
        ],
    }


@app.post("/v1/chat/completions")
async def chat_completions(request: ChatCompletionRequest):
    """OpenAI-compatible chat completions endpoint."""
    try:
        if request.stream:

            async def stream_generator():
                async for chunk in generate_stream(request):
                    yield f"data: {chunk.model_dump_json()}\n\n"
                yield "data: [DONE]\n\n"

            return StreamingResponse(
                stream_generator(),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                },
            )
        else:
            response = await generate_completion(request)
            return response

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


def run():
    """Entry point for the CLI command."""
    import uvicorn

    print(f"Starting Claude OpenAI Bridge on http://{config.HOST}:{config.PORT}")
    print(f"API docs: http://{config.HOST}:{config.PORT}/docs")
    uvicorn.run(app, host=config.HOST, port=config.PORT)


if __name__ == "__main__":
    run()
