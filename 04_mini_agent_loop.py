"""
FILE 04 — A tiny agent from start to finish (uses everything in 01-03).

An agent is really just this three-step loop:

      1. PLAN   — the model decides which tools to call
      2. ACT    — you run those tools (here: all at once, capped)
      3. ANSWER — the model writes the final reply (here: streamed)

The "model" is faked, so this runs instantly with no API key and no cost.
In Phase 0 you swap the two fake_llm_* functions for real Claude/OpenAI
calls — and nothing else changes. That's the lesson of this file: get the
SHAPE of the loop right first, then drop a real model in later.

Run it:   python3 04_mini_agent_loop.py
"""

import asyncio
import random


# ---------------------------------------------------------------------
# Tools — just async functions. A real one would hit a DB, API, or file.
# ---------------------------------------------------------------------
async def search(q: str) -> str:
    await asyncio.sleep(random.uniform(0.3, 0.7))
    return f"search results for {q!r}"


async def lookup(record_id: int) -> str:
    await asyncio.sleep(random.uniform(0.3, 0.7))
    return f"record #{record_id}: {{status: active}}"

async def get_policy(name: str) -> str:
    await asyncio.sleep(random.uniform(0.3, 0.7))
    return f"get policy by #{name}: {{name: {name!r}, description: \"fake description\"}}"

async def delete(record_id: int) -> str:
    await asyncio.sleep(random.uniform(0.3, 0.7))
    return f"deleting #{record_id}: {{status: active}}"


# A name -> function table, so a plan can name the tool it wants.
TOOLS = {"search": search, "lookup": lookup, "get_policy": get_policy, "delete": delete}


# ---------------------------------------------------------------------
# The fake "model" — two jobs: decide the plan, then write the answer.
# Replace both with real model calls in Phase 0; the loop stays the same.
# ---------------------------------------------------------------------
async def fake_llm_plan(user_msg: str, results_so_far: list[str], step: int) -> list[dict]:
    """Pretend the model plans the NEXT step given what it already knows.

    A real model would read results_so_far and decide what (if anything) to
    do next. Here we fake that: gather info on step 0, follow up on step 1,
    then return an EMPTY plan to signal "I'm done" — which stops the loop.
    """
    await asyncio.sleep(0.2)
    if step == 0:
        return [
            {"tool": "search", "args": {"q": user_msg}},
            {"tool": "lookup", "args": {"record_id": 42}},
        ]
    if step == 1:
        return [
            {"tool": "get_policy", "args": {"name": "privacy_1"}},
            {"tool": "delete", "args": {"record_id": 42}},
        ]
    return []  # nothing left to do


async def fake_llm_answer(user_msg: str, tool_results: list[str]):
    """Pretend the model writes the final reply, streamed word by word."""
    await asyncio.sleep(0.2)
    text = f"Using {len(tool_results)} tool results, here is your answer."
    for word in text.split():
        await asyncio.sleep(0.05)
        yield word


# ---------------------------------------------------------------------
# Running one tool call — with the same "cap concurrency" trick as file 02.
# ---------------------------------------------------------------------
async def run_tool_call(call: dict, sem: asyncio.Semaphore) -> str:
    fn = TOOLS[call["tool"]]            # find the function by its name
    async with sem:                    # respect the concurrency cap
        return await fn(**call["args"]) # call it with the planned arguments


# ---------------------------------------------------------------------
# The agent loop itself: plan -> act -> answer.
# ---------------------------------------------------------------------
async def agent(user_msg: str) -> None:
    print(f"user: {user_msg}\n")

    sem = asyncio.Semaphore(3)
    all_results: list[str] = []  # everything gathered across every step
    step = 0

    # PLAN -> ACT, over and over, until the model returns an empty plan.
    while True:
        # 1. PLAN — ask the model what to do next, given what it knows so far.
        plan = await fake_llm_plan(user_msg, all_results, step)
        if not plan:           # empty plan == the model is satisfied
            break
        print(f"plan (step {step}):", [c["tool"] for c in plan])

        # 2. ACT — run this step's tools at once, but no more than 3 at a time.
        results = await asyncio.gather(
            *(run_tool_call_with_approval(c, sem) for c in plan)
        )
        for c, r in zip(plan, results):
            print(f"  {c['tool']} -> {r}")
        all_results.extend(results)
        step += 1

    # 3. ANSWER — once the model stops planning, stream the final reply.
    print("\nassistant: ", end="", flush=True)
    async for word in fake_llm_answer(user_msg, all_results):
        print(word, end=" ", flush=True)
    print()


# =====================================================================
# YOUR TURN
#   1. Add a third tool, get_policy(name: str), and include it in the plan.
#      Confirm all three tools still run together.
#
#   2. Add a human approval step: before running any "dangerous" tool (say,
#      anything in {"delete"}), print the call and wait for the user to
#      type 'y'.  Use:  await asyncio.to_thread(input, "approve? ")
#      (This is exactly the safety gate the Phase 3 DSAR agent will need.)
#
#   3. Make it loop: after seeing the results, let the model PLAN AGAIN,
#      and stop only when it returns an empty plan. That's a real
#      multi-step agent.
# =====================================================================\
DANGEROUS = {"delete", "delete_all", "delete_everything"}
async def run_tool_call_with_approval(call: dict, sem: asyncio.Semaphore) -> str:
    if call["tool"] in DANGEROUS:
        print(f"about to run dangerous tool: {call['tool']}({call['args']})")
        answer = await asyncio.to_thread(input, "approve? ")
        if answer.strip().lower() != "y":
            return f"SKIPPED {call['tool']} (not approved)"
    fn = TOOLS[call["tool"]]
    async with sem:
        return await fn(**call["args"])

if __name__ == "__main__":
    asyncio.run(agent("recent privacy incidents"))
