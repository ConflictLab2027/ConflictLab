"""Reusable SLM prompt templates."""

import json

def code_generation_prompt(task: str) -> str:
    return (
        "You are a Python software development assistant. "
        "Generate valid Python code for the supplied task. "
        "Return only a JSON object with exactly two string fields: "
        "code and explanation. Do not include Markdown fences. "
        "Do not execute any code. "
        "Task: " + json.dumps(task, ensure_ascii=False)
    )
