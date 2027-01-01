"""Ollama HTTP client with bounded retry handling."""

import time
import httpx

from backend.config import settings

class SLMError(RuntimeError):
    pass

class OllamaClient:

    def __init__(self):
        self.base_url = settings.ollama_url.rstrip("/")

    def list_models(self):
        try:
            with httpx.Client(timeout=5, trust_env=False) as client:
                response = client.get(self.base_url + "/api/tags")
                response.raise_for_status()
                data = response.json()
                return [item["name"] for item in data["models"]]
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            raise SLMError("Ollama model discovery failed") from exc

    def generate(self, prompt, model, temperature, num_ctx, num_predict, *,
                 response_schema=None, retry_limit=None, seed=None):
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "format": response_schema or "json",
            "keep_alive": "10m",
            "options": {
                "temperature": temperature,
                "num_ctx": num_ctx,
                "num_predict": num_predict,
            },
        }

        if seed is not None:
            payload["options"]["seed"] = seed

        started = time.perf_counter()
        last_error = None

        retries = settings.model_retries if retry_limit is None else retry_limit
        for attempt in range(1, retries + 2):
            try:
                with httpx.Client(
                    timeout=settings.model_timeout,
                    trust_env=False,
                ) as client:
                    response = client.post(
                        self.base_url + "/api/generate",
                        json=payload,
                    )
                    response.raise_for_status()
                    result = response.json()

                if not isinstance(result, dict):
                    raise SLMError("Invalid Ollama response")

                result["attempts"] = attempt
                result["wall_time_seconds"] = round(
                    time.perf_counter() - started, 3
                )
                return result

            except httpx.HTTPStatusError as exc:
                last_error = exc
                if exc.response.status_code not in (
                    429, 500, 502, 503, 504
                ):
                    raise SLMError(
                        f"Ollama HTTP {exc.response.status_code}"
                    ) from exc

            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_error = exc

            except ValueError as exc:
                raise SLMError("Invalid Ollama JSON envelope") from exc

            if attempt <= retries:
                time.sleep(min(attempt, 2))

        raise SLMError(
            "Ollama request failed after retry limit"
        ) from last_error
