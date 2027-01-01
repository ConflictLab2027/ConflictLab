"""Validate structured model output."""

import ast
import json

class InvalidModelResponse(ValueError):
    pass

def parse_response(raw: str) -> dict:
    try:
        data = json.loads(raw)

        if not isinstance(data, dict):
            raise ValueError("Expected JSON object")

        if set(data) != {"code", "explanation"}:
            raise ValueError("Unexpected response fields")

        code = data["code"]
        explanation = data["explanation"]

        if not isinstance(code, str) or not code.strip():
            raise ValueError("Missing Python code")

        if not isinstance(explanation, str):
            raise ValueError("Invalid explanation")

        ast.parse(code)

        return {
            "code": code,
            "explanation": explanation,
            "syntax_valid": True,
        }

    except (ValueError, TypeError, SyntaxError, RecursionError) as exc:
        raise InvalidModelResponse(str(exc)) from exc
