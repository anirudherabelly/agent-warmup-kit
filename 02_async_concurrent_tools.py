"""
FILE 02 — Running tool calls at the same time (the big async win).

When a model asks to use several tools in one turn, you can run them all
together instead of one after another. Each call is mostly just WAITING on
the network, so doing them at once is often 3-5x faster — for free.

This file runs the same 6 fake tool calls three ways and times each:
  1. sequential — one at a time            (slow)
  2. concurrent — all at once              (fast)
  3. bounded    — all at once, but max N   (fast AND safe for rate limits)

Run it:   python3 02_async_concurrent_tools.py
Then read the printed times to feel the difference.
"""

import asyncio
import random
import time


async def call_tool(name: str) -> str:
    """A pretend tool call. The sleep stands in for waiting on the network."""
    delay = random.uniform(0.4, 1.0)
    await asyncio.sleep(delay)   # while we wait here, other tasks can run
    return f"{name} ({delay:.2f}s)"


# --- Way 1: one at a time --------------------------------------------------
# Each `await` finishes completely before the next call begins.
# Total time is roughly the SUM of all the delays.
async def run_sequential(tools: list[str]) -> list[str]:
    results = []
    for t in tools:
        results.append(await call_tool(t))
    return results


# --- Way 2: all at once ----------------------------------------------------
# gather() starts every call right away, then waits for them as a group.
# Total time is roughly the LONGEST single delay.
async def run_concurrent(tools: list[str]) -> list[str]:
    return await asyncio.gather(*(call_tool(t) for t in tools))


# --- Way 3: all at once, but capped ---------------------------------------
# A Semaphore is just a permit counter. With limit=3, only 3 calls may run
# at the same moment; the rest wait their turn. This keeps you under an
# API's rate limit while still being much faster than one-at-a-time.
async def run_bounded(tools: list[str], limit: int = 3) -> list[str]:
    sem = asyncio.Semaphore(limit)

    async def guarded(t: str) -> str:
        async with sem:                 # take a permit (wait if none free)
            return await call_tool(t)   # the permit frees up automatically

    return await asyncio.gather(*(guarded(t) for t in tools))


async def timed(label: str, coro) -> None:
    """Run something and print how long it took."""
    start = time.perf_counter()
    results = await coro
    elapsed = time.perf_counter() - start
    print(f"{label:>13}: {elapsed:5.2f}s total | {results}")


async def main() -> None:
    tools = [f"tool_{i}" for i in range(20)]
    #await timed("sequential", run_sequential(tools))
    #await timed("concurrent", run_concurrent(tools))
    #await timed("bounded(3)", run_bounded(tools, limit=5))
    await timed("first_done", run_first_done(tools))


# =====================================================================
# YOUR TURN
#   1. Change range(6) to range(20) and re-run. Sequential blows up while
#      concurrent barely moves. That gap is the whole reason to use async.
#
#   2. With 20 tools and bounded(limit=5), GUESS the total time before you
#      run it. (Hint: about (20 / 5) rounds times the average delay.)
#
#   3. Write run_first_done(tools) using asyncio.as_completed(...) so each
#      result PRINTS the instant it finishes, rather than waiting for all.
# =====================================================================
async def run_first_done(tools: list[str]) -> list[str]:
    results = []
    for fut in asyncio.as_completed(call_tool(t) for t in tools):
        result = await fut          # returns in COMPLETION order, fastest first
        print(f"  done: {result}")  # prints the instant this one finishes
        results.append(result)
    return results

if __name__ == "__main__":
    asyncio.run(main())
