"""Checks for uvi.wordnet.deprels.assign_deprels."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from uvi.wordnet.deprels import assign_deprels  # noqa: E402
from uvi.wordnet.verb_frames import tokenize_frame  # noqa: E402


@pytest.mark.parametrize("frame, expected", [
    ("Something %s", "nsubj root"),
    ("It is %sing", "expl aux root"),
    ("Something is %sing PP", "nsubj aux root obl"),
    ("Something %s something Adjective", "nsubj root obj xcomp"),
    ("Somebody %s somebody something", "nsubj root iobj obj"),
    ("Somebody %s something to somebody", "nsubj root obj case obl"),
    ("Somebody's (body part) %s", "nmod:poss case nsubj root"),
    ("Somebody %s somebody to INFINITIVE", "nsubj root obj mark xcomp"),
    ("Somebody %s to INFINITIVE", "nsubj root mark xcomp"),
    ("Somebody %s that CLAUSE", "nsubj root mark ccomp"),
    ("It %s that CLAUSE", "expl root mark csubj"),
    ("Somebody %s whether INFINITIVE", "nsubj root mark ccomp"),
    ("Somebody %s somebody into V-ing something", "nsubj root obj mark advcl obj"),
    ("Somebody %s VERB-ing", "nsubj root xcomp"),
    ("Somebody %s out of somebody", "nsubj root case fixed obl"),
])
def test_assign_deprels(frame, expected):
    assert assign_deprels(tokenize_frame(frame)) == expected.split()


def test_unknown_token_raises():
    with pytest.raises(ValueError):
        assign_deprels(["Somebody", "%s", "quickly"])
