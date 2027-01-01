"""Background execution of read-only agent generation tasks."""

import logging

from concurrent.futures import ThreadPoolExecutor
from threading import BoundedSemaphore, Lock

from backend.config import settings
from backend.agents.context_builder import collect_context
from backend.agents.generation_service import AgentGenerationService
from backend.agents.result_database import save_generation_result

from backend.agents.task_lifecycle import (
    TERMINAL_STATES,
    TaskLifecycleError,
    TaskCancellationRequested,
    require_task,
    check_cancellation,
    transition_task,
    acknowledge_cancellation,
    fail_task,
)

from backend.agents.edit_parser import NoEditsProposed
from backend.agents.prompt_budget import PromptBudgetError
from backend.slm.client import SLMError


logger = logging.getLogger(__name__)

MAX_OUTSTANDING_TASKS = 8

# Context preparation and persistence may overlap. Serialize agent calls
# before entering the SLM service, which also protects the playground.
_agent_inference = Lock()


class WorkerCapacityError(RuntimeError):
    pass


def run_generation_task(task_id):
    """Generate and persist proposals without writing source files."""

    task = require_task(task_id)

    if task["status"] in TERMINAL_STATES:
        return task

    if task["status"] != "pending":
        raise TaskLifecycleError(
            "Worker requires a pending task."
        )

    try:

        task = transition_task(task_id, "preparing")

        context = collect_context(
            task["workspace_id"],
            task["agent_name"],
            task["instruction"],
        )

        check_cancellation(task_id)

        while not _agent_inference.acquire(timeout=0.25):
            check_cancellation(task_id)
        try:
            transition_task(task_id, "generating")
            check_cancellation(task_id)
            result = AgentGenerationService().generate_edits(context)
        finally:
            _agent_inference.release()

        check_cancellation(task_id)

        transition_task(task_id, "validating")

        check_cancellation(task_id)

        save_generation_result(task_id, result)

        return require_task(task_id)

    except TaskCancellationRequested:

        return acknowledge_cancellation(task_id)

    except Exception as error:

        current = require_task(task_id)

        if current["status"] in TERMINAL_STATES:
            return current

        if current["cancellation_requested"]:
            return acknowledge_cancellation(task_id)

        logger.exception(
            "Agent generation task failed: %s",
            task_id,
        )

        if isinstance(error, NoEditsProposed):
            message = "Model proposed no file edits."

        elif isinstance(error, PromptBudgetError):
            message = "Task exceeds the available prompt budget."

        elif isinstance(error, SLMError):
            message = "Model generation failed. Check SLM health and logs."

        else:
            message = "Agent generation failed. Check backend logs."

        try:

            return fail_task(task_id, message)

        except TaskLifecycleError:

            current = require_task(task_id)

            if current["status"] in TERMINAL_STATES:
                return current

            raise


class AgentTaskWorker:

    def __init__(self):

        self.parallelism = 2 if settings.concurrent_agents else 1
        self._executor = ThreadPoolExecutor(
            max_workers=self.parallelism,
            thread_name_prefix="conflictlab-agent",
        )

        self._capacity = BoundedSemaphore(
            MAX_OUTSTANDING_TASKS
        )

        self._lock = Lock()
        self._scheduled = set()
        self._closed = False

    def submit(self, task_id):

        with self._lock:

            if self._closed:
                raise RuntimeError(
                    "Agent worker is closed."
                )

            if task_id in self._scheduled:
                raise TaskLifecycleError(
                    "Task is already scheduled."
                )

            task = require_task(task_id)

            if task["status"] != "pending":
                raise TaskLifecycleError(
                    "Only pending tasks can be scheduled."
                )

            if not self._capacity.acquire(blocking=False):
                raise WorkerCapacityError(
                    "Agent task queue is full."
                )

            self._scheduled.add(task_id)

            try:

                future = self._executor.submit(
                    run_generation_task,
                    task_id,
                )

            except Exception:

                self._scheduled.discard(task_id)
                self._capacity.release()
                raise

        future.add_done_callback(
            lambda completed: self._finished(
                task_id, completed
            )
        )

        return future

    def _finished(self, task_id, future):

        try:

            if not future.cancelled():

                error = future.exception()

                if error is not None:
                    logger.error(
                        "Unexpected worker failure for task %s",
                        task_id,
                        exc_info=(
                            type(error),
                            error,
                            error.__traceback__,
                        ),
                    )

        finally:

            with self._lock:

                self._scheduled.discard(task_id)
                self._capacity.release()

    def shutdown(self, wait=True):

        with self._lock:
            self._closed = True

        self._executor.shutdown(wait=wait)
