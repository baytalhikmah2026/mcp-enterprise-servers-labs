# Lab 4 Stretch Challenge: solution

Goal: `uv run python -m larkspur.llm --model <name> "question"` asks a different model for one run,
without changing any settings file.

Replace `main()` in `src/larkspur/llm.py` with:

```python
def main() -> None:
    parser = argparse.ArgumentParser(description="Ask the data room's local model one question")
    parser.add_argument("question")
    parser.add_argument("--model", help="model to ask instead of LARKSPUR_CHAT_MODEL")
    args = parser.parse_args()
    settings = Settings()
    if args.model:
        settings = settings.model_copy(update={"chat_model": args.model})
    answer, speed = asyncio.run(ask(args.question, settings))
    print(answer)
    print(f"[{settings.chat_model}, {speed:.1f} tokens/s]")
```

Try it with the model you already have, then with a name you don't have:

```bash
uv run python -m larkspur.llm --model llama3.2:3b "Say hello in French."
uv run python -m larkspur.llm --model qwen3:4b "Say hello in French."
```

The first answers; the second fails with `model 'qwen3:4b' not found (status code: 404)` until you
pull it (`docker compose -f infra/compose/compose.yaml exec ollama ollama pull qwen3:4b`, 2.5 GB).

Why it works: `model_copy(update=...)` makes a new `Settings` object with one field changed, so
the rest (host, other models) still comes from your files. `ask()` already takes a `Settings`, so it
needs no change.
