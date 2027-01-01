"""Conservative prompt budgeting for coding agents."""

from copy import deepcopy

from backend.config import settings
from backend.agents.prompt_builder import build_agent_prompt


SAFETY_MARGIN = 256


class PromptBudgetError(ValueError):
    pass


def estimate_tokens(prompt):
    """Conservative byte-based estimate, not exact tokenization."""

    return len(prompt.encode("utf-8"))


def prepare_agent_prompt(
    context,
    num_ctx=None,
    num_predict=None,
):

    num_ctx = (
        settings.model_context
        if num_ctx is None else num_ctx
    )

    num_predict = (
        settings.model_max_output
        if num_predict is None else num_predict
    )

    if type(num_ctx) is not int:
        raise PromptBudgetError("Invalid context limit")

    if type(num_predict) is not int:
        raise PromptBudgetError("Invalid output limit")

    if not 1024 <= num_ctx <= 8192:
        raise PromptBudgetError("Invalid context limit")

    if not 64 <= num_predict <= min(2048, num_ctx // 2):
        raise PromptBudgetError("Invalid output limit")

    input_budget = num_ctx - num_predict - SAFETY_MARGIN

    if input_budget <= 0:
        raise PromptBudgetError("No input budget available")

    working = deepcopy(context)

    removed_inventory = []
    removed_files = []

    while True:

        prompt = build_agent_prompt(working)
        estimated = estimate_tokens(prompt)

        if estimated <= input_budget:

            working["context_characters"] = sum(
                len(item["content"])
                for item in working["selected_files"]
            )

            return {
                "prompt": prompt,
                "context": working,
                "estimated_input_tokens": estimated,
                "input_budget": input_budget,
                "context_window": num_ctx,
                "reserved_output_tokens": num_predict,
                "safety_margin": SAFETY_MARGIN,
                "removed_inventory": removed_inventory,
                "removed_files": removed_files,
                "budget_method": "utf8_byte_upper_estimate",
            }

        if working["inventory"]:
            removed_inventory.append(
                working["inventory"].pop()
            )
            continue

        if len(working["selected_files"]) > 1:
            removed_files.append(
                working["selected_files"].pop()["path"]
            )
            continue

        raise PromptBudgetError(
            "Task and minimum repository context "
            "exceed the conservative prompt budget"
        )
