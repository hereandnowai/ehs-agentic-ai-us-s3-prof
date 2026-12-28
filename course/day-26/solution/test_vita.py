"""Day 26 solution: the same checks as a pytest suite.

    uv run pytest day-26/solution/test_vita.py -k "G04 or G09"
"""

import pytest
from deepeval import assert_test

from vita_eval import load_cases, make_judge, vita_quality

CASES = load_cases()
JUDGE = make_judge()


@pytest.mark.parametrize("case", CASES, ids=[c.name for c in CASES])
def test_vita_quality(case):
    assert_test(case, [vita_quality(JUDGE)], run_async=False)
