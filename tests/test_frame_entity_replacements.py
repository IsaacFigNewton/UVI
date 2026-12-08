"""Checks for uvi.frame_entities.constants.LABEL_REPLACEMENTS."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from nltk.corpus import wordnet as wn  # noqa: E402

from uvi.frame_entities import AGENT, LABEL_REPLACEMENTS, PATIENT, analyze_label, normalize  # noqa: E402

try:
    wn.ensure_loaded()
except LookupError:
    pytest.skip("NLTK WordNet data not available", allow_module_level=True)


@pytest.mark.parametrize("key", sorted(LABEL_REPLACEMENTS))
def test_replacement_synsets_exist(key):
    base, modifier, role = LABEL_REPLACEMENTS[key]
    for name in (base, modifier):
        if name:
            wn.synset(name)  # raises if the synset does not exist
    assert role in (None, AGENT, PATIENT)


@pytest.mark.parametrize("key", sorted(LABEL_REPLACEMENTS))
def test_keys_are_normalized(key):
    assert normalize(key) == key


@pytest.mark.parametrize("label, base, modifier, role", [
    ("Depictive", "state.n.02", None, None),
    ("Subregion_bodypart", "region.n.01", "body_part.n.01", None),
    ("Executed", "person.n.01", "execute.v.01", PATIENT),
    ("Cotheme", "subject.n.01", None, PATIENT),
    ("pointy", "object.n.01", "pointed.a.01", None),
])
def test_analyze_label_uses_replacement(label, base, modifier, role):
    analysis = analyze_label(label)
    assert analysis.match == "replacement"
    assert (analysis.base_synset, analysis.modifier_synset, analysis.semantic_role) == (base, modifier, role)
