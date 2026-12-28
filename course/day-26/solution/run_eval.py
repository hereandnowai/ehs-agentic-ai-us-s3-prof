"""Day 26 solution: score Vita's saved runs with three DeepEval metrics.

    uv run day-26/solution/run_eval.py             # all 10 cases
    uv run day-26/solution/run_eval.py G04 G09     # only some cases
"""

import sys

from deepeval import evaluate
from deepeval.evaluate.configs import AsyncConfig, DisplayConfig
from rich.console import Console
from rich.table import Table

from vita_eval import all_metrics, load_cases, make_judge

if __name__ == "__main__":
    wanted = set(sys.argv[1:])
    cases = [c for c in load_cases() if not wanted or c.name in wanted]
    result = evaluate(
        test_cases=cases,
        metrics=all_metrics(make_judge()),
        async_config=AsyncConfig(run_async=False),
        display_config=DisplayConfig(print_results=False, show_indicator=True),
    )

    table = Table(title="Robot Inspector: verdicts")
    table.add_column("Case")
    names = [m.name for m in result.test_results[0].metrics_data]
    for name in names:
        table.add_column(name)
    for test in result.test_results:
        cells = [f"{'✅' if m.success else '❌'} {m.score:.2f}" for m in test.metrics_data]
        table.add_row(test.name, *cells)
    Console().print(table)

    for test in result.test_results:
        for m in test.metrics_data:
            if not m.success:
                print(f"\n{test.name} failed {m.name}: {m.reason}")
