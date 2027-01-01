"""SLM-powered structured edit generation for coding agents."""

import time

from backend.config import settings
from backend.slm.client import OllamaClient, SLMError
from backend.slm.service import generation_lock

from backend.agents.prompt_budget import prepare_agent_prompt

from backend.agents.edit_parser import (
    parse_agent_response,
    InvalidAgentResponse,
    NoEditsProposed,
)


MAX_RESPONSE_ATTEMPTS = 2


class AgentGenerationService:

    def __init__(self):
        self.client = OllamaClient()

    def generate_edits(
        self,
        context,
        model=None,
        temperature=None,
        num_ctx=None,
        num_predict=None,
    ):

        model = model or settings.model_name

        temperature = (
            settings.model_temperature
            if temperature is None else temperature
        )

        if (
            type(temperature) not in (int, float)
            or not 0 <= temperature <= 1
        ):
            raise SLMError("Invalid temperature")

        prepared = prepare_agent_prompt(
            context,
            num_ctx=num_ctx,
            num_predict=num_predict,
        )

        if model not in self.client.list_models():
            raise SLMError("Requested model is not installed")

        if not generation_lock.acquire(blocking=False):
            raise SLMError("Model is busy")

        started = time.perf_counter()

        total_input = 0
        total_output = 0
        total_attempts = 0
        last_error = None

        try:

            for attempt in range(
                1, MAX_RESPONSE_ATTEMPTS + 1
            ):

                result = self.client.generate(
                    prepared["prompt"],
                    model,
                    temperature,
                    prepared["context_window"],
                    prepared["reserved_output_tokens"],
                )

                input_tokens = result.get(
                    "prompt_eval_count"
                )

                output_tokens = result.get(
                    "eval_count"
                )

                if total_input is not None:
                    total_input = (
                        total_input + input_tokens
                        if type(input_tokens) is int
                        else None
                    )

                if total_output is not None:
                    total_output = (
                        total_output + output_tokens
                        if type(output_tokens) is int
                        else None
                    )

                total_attempts += result["attempts"]

                try:

                    if result.get("done") is not True:
                        raise InvalidAgentResponse(
                            "Incomplete inference"
                        )

                    if result.get("done_reason") == "length":
                        raise InvalidAgentResponse(
                            "Model output truncated"
                        )

                    parsed = parse_agent_response(
                        result.get("response", "")
                    )

                    selected_paths = {
                        item["path"]
                        for item in prepared[
                            "context"
                        ]["selected_files"]
                    }

                    for edit in parsed.edits:

                        if (
                            edit.operation.value
                            in ("modify", "delete")
                            and edit.path not in selected_paths
                        ):
                            raise InvalidAgentResponse(
                                "Edit targets a file not "
                                "supplied in model context"
                            )

                except NoEditsProposed:
                    raise

                except InvalidAgentResponse as error:
                    last_error = error
                    continue

                metrics = {
                    "wall_time_seconds": round(
                        time.perf_counter() - started, 3
                    ),
                    "input_tokens": total_input,
                    "output_tokens": total_output,
                    "total_tokens": (
                        total_input + total_output
                        if total_input is not None
                        and total_output is not None
                        else None
                    ),
                    "request_attempts": total_attempts,
                    "response_attempts": attempt,
                }

                return {
                    "agent_name": context["agent_name"],
                    "workspace_id": context["workspace_id"],
                    "model": model,
                    "response": parsed.model_dump(
                        mode="json"
                    ),
                    "metrics": metrics,
                    "prompt": prepared["prompt"],
                    "effective_context": prepared["context"],
                    "budget": {
                        "estimated_input_tokens":
                            prepared["estimated_input_tokens"],
                        "input_budget":
                            prepared["input_budget"],
                        "removed_inventory":
                            prepared["removed_inventory"],
                        "removed_files":
                            prepared["removed_files"],
                    },
                    "edits_applied": False,
                    "code_executed": False,
                }

            raise SLMError(
                "Agent response validation failed after retry"
            ) from last_error

        finally:
            generation_lock.release()
