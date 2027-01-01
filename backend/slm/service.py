"""Reusable local code generation service."""

import time
from threading import Lock

from backend.config import settings
from backend.logger import logger
from backend.slm.client import OllamaClient, SLMError
from backend.slm.prompts import code_generation_prompt
from backend.slm.response_parser import (
    parse_response,
    InvalidModelResponse,
)

generation_lock = Lock()

class SLMService:

    def __init__(self):
        self.client = OllamaClient()

    def generate_code(
        self,
        task,
        model=None,
        temperature=None,
        num_ctx=None,
        num_predict=None,
    ):
        model = model or settings.model_name

        if model not in self.client.list_models():
            raise SLMError("Requested model is not installed")

        temperature = (
            settings.model_temperature
            if temperature is None else temperature
        )
        num_ctx = (
            settings.model_context
            if num_ctx is None else num_ctx
        )
        num_predict = (
            settings.model_max_output
            if num_predict is None else num_predict
        )

        if not task.strip() or len(task) > 12000:
            raise SLMError("Invalid task length")

        if not 0 <= temperature <= 1:
            raise SLMError("Invalid temperature")

        if not 1024 <= num_ctx <= 8192:
            raise SLMError("Invalid context limit")

        if not 64 <= num_predict <= min(2048, num_ctx // 2):
            raise SLMError("Invalid output limit")

        if not generation_lock.acquire(blocking=False):
            raise SLMError("Model is busy")

        started = time.perf_counter()

        try:
            prompt = code_generation_prompt(task)
            total_input = 0
            total_output = 0
            total_attempts = 0
            last_error = None

            for response_attempt in range(1, 3):
                result = self.client.generate(
                    prompt,
                    model,
                    temperature,
                    num_ctx,
                    num_predict,
                )

                input_tokens = result.get("prompt_eval_count")
                output_tokens = result.get("eval_count")

                if total_input is not None:
                    total_input = (
                        total_input + input_tokens
                        if isinstance(input_tokens, int) else None
                    )

                if total_output is not None:
                    total_output = (
                        total_output + output_tokens
                        if isinstance(output_tokens, int) else None
                    )

                total_attempts += result["attempts"]

                try:
                    if result.get("done") is not True:
                        raise InvalidModelResponse(
                            "Incomplete inference"
                        )

                    if result.get("done_reason") == "length":
                        raise InvalidModelResponse(
                            "Output truncated"
                        )

                    parsed = parse_response(
                        result.get("response", "")
                    )

                except InvalidModelResponse as exc:
                    last_error = exc
                    prompt = code_generation_prompt(task) + (
                        " Ensure complete, valid JSON and valid Python."
                    )
                    continue

                duration = result.get("eval_duration", 0)
                tokens = result.get("eval_count")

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
                    "tokens_per_second": (
                        round(tokens / (duration / 1e9), 2)
                        if duration > 0
                        and isinstance(tokens, int)
                        else None
                    ),
                    "request_attempts": total_attempts,
                    "response_attempts": response_attempt,
                }

                logger.info(
                    "SLM generation completed: model=%s metrics=%s",
                    model, metrics,
                )

                return {
                    "model": model,
                    **parsed,
                    "metrics": metrics,
                    "code_executed": False,
                }

            raise SLMError(
                "Model response validation failed after retry"
            ) from last_error

        finally:
            generation_lock.release()
