"""Pin the scoring code so that changing it is a decision about the scorer version.

Results record SCORER_VERSION, and report, compare and labels refuse results scored by
another version. When this test fails, decide whether the change alters any score:
if it does, bump SCORER_VERSION in qp/eval/results.py and rescore the baselines; either
way, update PINNED to the new fingerprint.
"""

from qp.eval.results import SCORER_VERSION, scorer_fingerprint

PINNED = "eb54565f6e8e0e8dbbd7cb9aaa24fe6caab5fb7d0e57cd25f91189190ea78a69"


def test_scoring_code_matches_the_pinned_fingerprint():
    assert scorer_fingerprint() == PINNED, (
        f"scoring code changed (SCORER_VERSION={SCORER_VERSION}): bump the version if scores "
        f"can change, then set PINNED = {scorer_fingerprint()!r}"
    )
