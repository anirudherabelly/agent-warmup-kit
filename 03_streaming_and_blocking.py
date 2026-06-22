"""
FILE 03 — Streaming output, and the most common async mistake.

Two things every real agent runs into:

  PART A — Streaming: showing a reply word by word as it arrives, instead
           of waiting for the whole thing. Done with an "async generator"
           (a function that `yield`s, read with `async for`).

  PART B — The blocking trap: calling a normal (non-async) function that
           takes a while FREEZES everything else. You'll watch a repeating
           "tick" stop dead, then keep going once we fix it.

Run it:   python3 03_streaming_and_blocking.py
"""

import asyncio
import time


# =====================================================================
# PART A — Streaming with an async generator
# =====================================================================
async def stream_response(text: str):
    """Give back one word at a time, pausing between each.

    This imitates how a model streams its answer. `yield` is what makes
    this a generator; the short sleep just makes the streaming visible."""
    for word in text.split():
        await asyncio.sleep(0.08)
        yield word


async def demo_streaming() -> None:
    print("streamed: ", end="", flush=True)
    # `async for` grabs each word the moment the generator yields it.
    async for word in stream_response("tokens arrive one piece at a time"):
        print(word, end=" ", flush=True)
    print()


# =====================================================================
# PART B — The blocking trap (and the one-line fix)
# =====================================================================
def blocking_work(n: int) -> int:
    """A normal, non-async function that takes time.

    time.sleep() blocks the whole thread. Treat this as a stand-in for any
    slow synchronous code: an old library, file crunching, heavy math."""
    time.sleep(2)
    return n * n


async def heartbeat(stop: asyncio.Event) -> None:
    """Prints "tick" twice a second. It's our proof the program is still
    responsive. If the ticks stop, something is blocking everything."""
    while not stop.is_set():
        print("  tick")
        await asyncio.sleep(0.5)


async def demo_bad() -> None:
    print("BAD — calling blocking_work directly (ticks freeze for 2s):")
    stop = asyncio.Event()
    hb = asyncio.create_task(heartbeat(stop))   # start the heartbeat
    await asyncio.sleep(0.1)

    blocking_work(4)   # THE BUG: this hogs everything, so ticks pause

    stop.set()
    await hb


async def demo_good() -> None:
    print("GOOD — handing blocking_work to a side thread (ticks continue):")
    stop = asyncio.Event()
    hb = asyncio.create_task(heartbeat(stop))
    await asyncio.sleep(0.1)

    # to_thread runs the slow function somewhere else, so the main program
    # stays free to keep ticking. This is the fix for any blocking call.
    result = await asyncio.to_thread(blocking_work, 4)
    print("  result:", result)

    stop.set()
    await hb


async def main() -> None:
    await demo_streaming()
    print()
    await demo_bad()
    print()
    await demo_good()
    print()
    await demo_streaming_stop()


# =====================================================================
# YOUR TURN
#   1. Count the "tick"s in demo_bad versus demo_good. The missing ticks
#      ARE the bug — now you can recognise this problem by feel.
#
#   2. Make stream_response stop early when it reaches the word "STOP".
#      (Put "STOP" in the text, then `break` out of the `async for`.)
# =====================================================================
async def demo_streaming_stop() -> None:
    print("streamed: ", end="", flush=True)
    # `async for` grabs each word the moment the generator yields it.
    async for word in stream_response("tokens arrive one piece stop at a time"):
        if word == "stop":
            break
        print(word, end=" ", flush=True)
    print()

if __name__ == "__main__":
    asyncio.run(main())
