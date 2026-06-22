# Agent warm-up kit — Python + asyncio for agents

A hands-on warm-up before Phase 0 of the agent roadmap. No API keys needed —
the model and tools are mocked with `asyncio.sleep`, so everything runs
instantly and offline. Read the comment at the top of each file, run it,
then do the `EXERCISE` block at the bottom (that's the part that builds the
muscle memory — don't skip it).

## Setup

```bash
# uv is the modern, fast Python tool (replaces pip + venv juggling)
# install once:  curl -LsSf https://astral.sh/uv/install.sh | sh
uv venv
source .venv/bin/activate
uv pip install pydantic

# or plain pip if you prefer:
# python3 -m venv .venv && source .venv/bin/activate && pip install pydantic
```

## Run order

| File | Run | What to notice |
|------|-----|----------------|
| `01_pydantic_and_tools.py` | `python3 01_pydantic_and_tools.py` | A typed function signature generates a tool schema; Pydantic rejects malformed model output. |
| `02_async_concurrent_tools.py` | `python3 02_async_concurrent_tools.py` | Sequential ≈ sum of delays; concurrent ≈ longest delay; bounded sits between. The core win. |
| `03_streaming_and_blocking.py` | `python3 03_streaming_and_blocking.py` | Streaming = async generator + `async for`. The blocking call kills all the heartbeat ticks until `to_thread` fixes it. |
| `04_mini_agent_loop.py` | `python3 04_mini_agent_loop.py` | plan → run tools concurrently (bounded) → stream answer. This is the agent loop skeleton. |

## The Python features worth skimming (you already know the language)

Roughly in order of how much agent code leans on them:

1. **Type hints + Pydantic** — typed signatures become tool schemas; Pydantic
   models define and validate structured output. (File 01.)
2. **`async` / `await` and the event loop** — one thread, concurrent waits.
   (Files 02-04.)
3. **`asyncio.gather`** — run many awaitables at once. (File 02.)
4. **`asyncio.Semaphore`** — cap concurrency so you don't blow API rate
   limits. (Files 02, 04.)
5. **Async generators + `async for`** — streaming responses. (File 03.)
6. **`asyncio.to_thread`** — push a blocking/sync call off the event loop.
   (File 03.)
7. **Decorators** — frameworks use `@tool`-style decorators everywhere;
   skim how they wrap functions so the magic disappears.
8. **Context managers (`with` / `async with`)** — client sessions, tracing
   spans, the semaphore in file 02.
9. **Everyday idioms** — comprehensions, f-strings, `dataclasses`, `pathlib`.

## What carries straight into Phase 0

The loop in `04_mini_agent_loop.py` IS Phase 0. To make it real you replace
`fake_llm_plan` / `fake_llm_answer` with actual Claude or OpenAI calls — the
planning, the bounded concurrent tool execution, and the streaming stay
exactly as they are. The mocks exist only so you can master the *shape* of
the loop before adding a real model (and a bill) to the mix.
