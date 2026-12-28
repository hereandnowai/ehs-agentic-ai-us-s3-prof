"""Day 26 starter: the same checks as a pytest suite.

    uv run pytest day-26/starter/test_vita.py -k "G04 or G09"
"""

import pytest
from deepeval import assert_test

from vita_eval import load_cases, make_judge, vita_quality

CASES = load_cases()
JUDGE = make_judge()


@pytest.mark.parametrize("case", CASES, ids=[c.name for c in CASES])
def test_vita_quality(case):
    # TODO Boss level: call assert_test with the case and a fresh vita_quality(JUDGE) metric
    raise NotImplementedError
