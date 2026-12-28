"""Day 26 starter: the judge, the test cases and the metrics, in one place."""

import json
import os
from pathlib import Path

os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")
# Local models can be slower than DeepEval's default per-call timeouts
os.environ.setdefault("DEEPEVAL_DISABLE_TIMEOUTS", "1")

import helix  # noqa: E402,F401  (loads .env)
from deepeval.metrics import AnswerRelevancyMetric, GEval, ToolCorrectnessMetric  # noqa: E402
from deepeval.models import LocalModel  # noqa: E402
from deepeval.test_case import LLMTestCase, SingleTurnParams, ToolCall  # noqa: E402

CATCHUP = Path(__file__).resolve().parents[1] / "catchup"


def make_judge() -> LocalModel:
    """DeepEval judge on the same OpenAI-compatible endpoint. Set JUDGE_MODEL to use a stronger model."""
    # TODO Mission 1: return a LocalModel that uses JUDGE_MODEL (or LLM_MODEL when unset),
    # LLM_BASE_URL and LLM_API_KEY from the environment, with temperature=0.
    raise NotImplementedError("make_judge")


def load_cases() -> list[LLMTestCase]:
    """Turn golden.jsonl plus Vita's saved runs into DeepEval test cases."""
    golden = [json.loads(line) for line in (CATCHUP / "golden.jsonl").read_text().splitlines() if line]
    runs = json.loads((CATCHUP / "vita_runs.json").read_text())
    return [
        LLMTestCase(
            name=g["id"],
            input=g["input"],
            actual_output=runs[g["id"]]["answer"],
            expected_output=g["reference"],
            tools_called=[ToolCall(name=c["name"], input_parameters=c["args"]) for c in runs[g["id"]]["tool_calls"]],
            expected_tools=[ToolCall(name=name) for name in g["expected_tools"]],
        )
        for g in golden
    ]


def vita_quality(judge) -> GEval:
    """Custom LLM-as-a-judge rubric for Helix Medical Systems service answers."""
    return GEval(
        name="Vita Quality",
        # TODO Mission 3: write 4-6 evaluation steps. One sentence each. Cover:
        #   facts match the expected output, nothing invented, refusals stay refusals,
        #   no email or phone number, tone is not a reason to fail.
        evaluation_steps=[
            "Check that the actual output agrees with the expected output.",
        ],
        evaluation_params=[SingleTurnParams.INPUT, SingleTurnParams.ACTUAL_OUTPUT, SingleTurnParams.EXPECTED_OUTPUT],
        model=judge,
        threshold=0.6,
        async_mode=False,
    )


def all_metrics(judge) -> list:
    return [
        ToolCorrectnessMetric(threshold=1.0),
        AnswerRelevancyMetric(model=judge, threshold=0.7, async_mode=False),
        vita_quality(judge),
    ]
