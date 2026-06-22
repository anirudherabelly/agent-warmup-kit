"""
FILE 01 — Two Python building blocks you'll use in every agent.

This file shows two things, each by running real code:

  PART A — How to turn a model's reply into a SAFE, typed object.
           (A Pydantic model is a strict template the data must match.)

  PART B — How a normal Python function becomes a "tool" the model can
           call. (The function's type hints ARE the tool's description.)

Run it:   python3 01_pydantic_and_tools.py
"""

import inspect
import json
from typing import get_type_hints

from pydantic import BaseModel, Field, ValidationError


# =====================================================================
# PART A — Turn raw model text into a checked, typed object
# =====================================================================
# A model replies with plain text. You don't want to trust it blindly.
# A Pydantic model describes the exact shape you expect. If the reply
# doesn't fit, you get a clear error now instead of a weird bug later.

class PIIFinding(BaseModel):
    # Each line is one field and the type it must be.
    text: str                                  # the text that was found
    category: str = Field(                      # what kind of PII it is
        description="e.g. EMAIL, SSN, NAME"
    )
    confidence: float = Field(ge=0.0, le=1.0)   # must be between 0 and 1


def demo_structured_output() -> None:
    # Pretend this JSON string is what the model gave back.
    good = '{"text": "ada@example.com", "category": "EMAIL", "confidence": 0.97}'

    # model_validate_json() does three things in one step:
    #   parse the JSON  ->  check every rule above  ->  return a PIIFinding.
    # (It comes from BaseModel, which PIIFinding inherits from.)
    finding = PIIFinding.model_validate_json(good)
    print("parsed:", finding)

    # This reply breaks a rule: confidence is 5, but we required 0 to 1.
    # Validation refuses it, so bad data can't slip through unnoticed.
    bad = '{"text": "x", "category": "EMAIL", "confidence": 5}'
    try:
        PIIFinding.model_validate_json(bad)
    except ValidationError as e:
        print("rejected bad output ->", e.errors()[0]["msg"])


# =====================================================================
# PART B — Turn a function into a "tool" the model can call
# =====================================================================
# Before a model can use a tool, it needs a description of that tool:
# its name, what it does, and what arguments it takes. We can build that
# description straight from the function — no writing it out by hand.

# Translates a Python type into the type name a tool schema expects.
PY_TO_JSON = {str: "string", int: "integer", float: "number", bool: "boolean"}


def tool_schema(fn) -> dict:
    """Read a function's type hints + docstring, return its tool description."""
    hints = get_type_hints(fn)     # e.g. {"text": str, "replacement": str}
    sig = inspect.signature(fn)    # lets us inspect each parameter
    properties, required = {}, []

    for name, param in sig.parameters.items():
        py_type = hints.get(name, str)  # if no hint given, assume str
        properties[name] = {"type": PY_TO_JSON.get(py_type, "string")}

        # A parameter with NO default value is one the caller must supply.
        if param.default is inspect.Parameter.empty:
            required.append(name)

    return {
        "name": fn.__name__,                        # the function's name
        "description": (fn.__doc__ or "").strip(),  # the docstring describes it
        "parameters": {
            "type": "object",
            "properties": properties,
            "required": required,
        },
    }


def redact(text: str, replacement: str = "[REDACTED]") -> str:
    """Replace detected PII in the given text with a placeholder."""
    # What this does inside doesn't matter here. We only care that
    # tool_schema() can read its signature: "text" is required (no default),
    # "replacement" is optional (it has a default).
    return text.replace("secret", replacement)


def demo_tool_schema() -> None:
    # Print the auto-built description. Look for "text" in "required"
    # and "replacement" missing from it — because only it has a default.
    print(json.dumps(tool_schema(redact), indent=2))


# =====================================================================
# YOUR TURN — fill in your_turn() below, then run the file again
# =====================================================================
#   1. Write a tool:  def lookup_user(user_id: int) -> dict: ...
#      Pass it to tool_schema() and print the result. Check that
#      "user_id" is typed "integer" and appears under "required".
#
#   2. Add a second parameter to lookup_user that HAS a default value.
#      Print the schema again; confirm that parameter is NOT required.
#
#   3. Make a Pydantic model RedactionResult with two fields:
#         original_len: int
#         findings: list[PIIFinding]
#      Build one and print it with .model_dump_json(indent=2).
def your_turn() -> None:
    # replace this line with your own code
    print("---YOUR TURN - TOOL SCHEMA---")
    print(json.dumps(tool_schema(lookup_user), indent=2))
    print("---YOUR TURN - PYDANTIC DEMO---")
    your_turn_demo_structured_output()


def lookup_user(user_id: int, name: str = "dummy user") -> dict:
    """lookup user info using the userid passed"""
    return {
        "user_id": user_id,
        "name": name,
        "birthday": "03/02/1994"
    }

class RedactionResult(BaseModel):
    original_len: int
    findings: list[PIIFinding]

def your_turn_demo_structured_output() -> None:
    # Pretend this JSON string is what the model gave back.
    good = RedactionResult(original_len=10, 
    findings=[PIIFinding(text="test text", category="test category", confidence=0.1)])

    dump = good.model_dump_json(indent=2)
    print("parsed:", dump)

    try:
        bad = RedactionResult(
            original_len=10,
            findings=[PIIFinding(text="test text", category="test category", confidence=1.2)]
        )
        dump = bad.model_dump_json(indent=2)
        print("parsed:", dump)
    except ValidationError as e:
        print("rejected bad output ->", e.errors()[0]["msg"])

if __name__ == "__main__":
    print("=== PART A: structured output ===")
    demo_structured_output()
    print("\n=== PART B: function -> tool schema ===")
    demo_tool_schema()
    print("\n=== YOUR TURN ===")
    your_turn()
