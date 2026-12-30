"""Prompts live in plain-text files (app/prompts/) so anyone can edit them without touching code.

Placeholders like {question} are filled in by name in a single pass. Other braces (e.g. JSON examples)
are left as they are, so prompt files can contain normal JSON.
"""
import os
import re
from pathlib import Path

PROMPTS_DIR = Path(os.getenv("PROMPTS_DIR") or Path(__file__).resolve().parent.parent / "prompts")
COMPANY_NAME = os.getenv("COMPANY_NAME") or "our company"


def render(name: str, **values) -> str:
    text = (PROMPTS_DIR / f"{name}.txt").read_text().rstrip("\n")
    return re.sub(r"\{(\w+)\}", lambda m: str(values[m[1]]) if m[1] in values else m[0], text)
