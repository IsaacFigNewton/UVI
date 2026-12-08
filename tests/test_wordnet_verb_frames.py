"""
Validate corpora/wordnet_verb_frames.json against uvi.dataclasses.WordNetVerbFrame.

Usage:
    python -m pytest tests/test_wordnet_verb_frames.py
    python tests/test_wordnet_verb_frames.py [path/to/wordnet_verb_frames.json]

Checks every entry's structure via WordNetVerbFrame.from_dict, then, if NLTK's
WordNet data is available, checks the entries against WordNet itself:
  - every frame index 1..N in VERB_FRAME_STRINGS has at least one entry
  - every synset named in a frame exists
Also reports entries that are exact duplicates of each other.

Exits with status 1 if any check fails.
"""
import argparse
import copy
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from uvi.dataclasses.WordNetVerbFrame import WordNetVerbFrame  # noqa: E402

DEFAULT_PATH = REPO_ROOT / "corpora" / "wordnet_verb_frames.json"


def validate_entries(data):
    """Return (parsed entries, list of error strings) for the loaded JSON data."""
    if not isinstance(data, list):
        return [], [f"top level: expected a list of entries, got {type(data).__name__}"]

    entries, errors = [], []
    for i, raw in enumerate(data):
        try:
            entries.append(WordNetVerbFrame.from_dict(raw))
        except (TypeError, ValueError) as exc:
            errors.append(f"entry {i}: {exc}")

    seen = {}
    for i, raw in enumerate(data):
        key = json.dumps(raw, sort_keys=True)
        if key in seen:
            errors.append(f"entry {i}: duplicate of entry {seen[key]}")
        else:
            seen[key] = i
    return entries, errors


def validate_against_wordnet(entries):
    """Cross-check entries with NLTK's WordNet. Returns error strings, or None if unavailable."""
    try:
        from nltk.corpus import wordnet as wn
        from nltk.corpus.reader.wordnet import VERB_FRAME_STRINGS
        wn.ensure_loaded()
    except (ImportError, LookupError):
        return None

    errors = []
    expected_ids = set(range(1, len(VERB_FRAME_STRINGS)))
    found_ids = {int(entry.corpus_keys.wordnet) for entry in entries if entry.corpus_keys.wordnet}
    for frame_id in sorted(expected_ids - found_ids):
        errors.append(f"wordnet frame {frame_id} ({VERB_FRAME_STRINGS[frame_id]!r}) has no entry")
    for frame_id in sorted(found_ids - expected_ids):
        errors.append(f"corpus_keys.wordnet {frame_id} is not a WordNet verb frame index")

    named = {name for entry in entries for el in entry.frame
             for name in (el.base_synset, el.modifier_synset, el.semantic_role) if name}
    for synset in sorted(named):
        try:
            wn.synset(synset)
        except Exception:
            errors.append(f"synset {synset!r} does not exist in WordNet")
    return errors


@pytest.fixture(scope="module")
def frames_data():
    with open(DEFAULT_PATH, encoding="utf-8") as f:
        return json.load(f)


def test_entries_match_dataclass(frames_data):
    entries, errors = validate_entries(frames_data)
    assert not errors, "\n".join(errors)
    assert len(entries) == len(frames_data)


def test_entries_match_wordnet(frames_data):
    entries, _ = validate_entries(frames_data)
    errors = validate_against_wordnet(entries)
    if errors is None:
        pytest.skip("NLTK WordNet data not available")
    assert not errors, "\n".join(errors)


def test_round_trip(frames_data):
    for raw in frames_data:
        assert WordNetVerbFrame.from_dict(raw).to_dict() == raw


@pytest.mark.parametrize("corrupt", [
    lambda e: e["frame"][0].update(upos="NOUNX"),
    lambda e: e["frame"][0].update(xpos="XX"),
    lambda e: e["frame"][0].setdefault("feats", {}).update(Foo="Bar"),
    lambda e: e["frame"][0].setdefault("feats", {}).update(Number="Dual"),
    lambda e: e["frame"][0].update(base_synset="not a synset"),
    lambda e: e["frame"][0].update(base_synset="red.a.01"),
    lambda e: e["frame"][0].update(modifier_synset="not a synset"),
    lambda e: e["frame"][0].update(semantic_role="patient.n.01"),
    lambda e: e["frame"][0].update(synset="entity.n.01"),
    lambda e: e["frame"][0].update(corpus_labels=["Agent"]),
    lambda e: e["frame"][0].update(corpus_labels=["ontonotes.Agent"]),
    lambda e: e["frame"][0].update(corpus_labels=["verbnet.Agent", "verbnet.Agent"]),
    lambda e: e["frame"][0].update(corpus_labels=[]),
    lambda e: e["frame"][0].update(corpus_labels="verbnet.Agent"),
    lambda e: e["frame"][0].update(polarity="positive"),
    lambda e: e["frame"][0].update(polarity=None),
    lambda e: e["frame"][0].update(phrase="XP"),
    lambda e: e["frame"][0].update(deprel="subj"),
    lambda e: e["frame"][0].update(deprel="nsubj:Pass"),
    lambda e: e["frame"][0].update(deprel="root"),
    lambda e: next(el for el in e["frame"] if el.get("head")).update(deprel="nsubj"),
    lambda e: e.pop("frame"),
    lambda e: e["frame"][0].update(extra=1),
    lambda e: e.update(extra=1),
    lambda e: e["corpus_keys"].update(wordnet=True),
    lambda e: e["corpus_keys"].update(wordnet=0),
    lambda e: e["corpus_keys"].update(wordnet="0"),
    lambda e: e["corpus_keys"].update(wordnet="8.1"),
    lambda e: e["corpus_keys"].update(verbnet="give-13.1..2"),
    lambda e: e["corpus_keys"].update(propbank="give 01"),
    lambda e: e["corpus_keys"].update(framenet=""),
    lambda e: e["corpus_keys"].update(wordnet=None),
    lambda e: e["corpus_keys"].update(ontonotes="give-v.1"),
    lambda e: e["frame"].clear(),
    lambda e: [el.pop("head", None) for el in e["frame"]],
    lambda e: e["frame"].append(dict(next(el for el in e["frame"] if el.get("head")))),
], ids=[
    "bad-upos", "bad-xpos", "unknown-feature", "bad-feature-value", "bad-synset", "non-noun-base",
    "bad-modifier", "bad-role", "old-synset-key", "unprefixed-label", "unknown-label-corpus", "duplicate-labels",
    "empty-labels", "labels-not-list", "bad-polarity", "null-polarity",
    "bad-phrase", "bad-deprel", "bad-deprel-subtype", "root-not-head", "head-not-root", "missing-key", "unknown-element-key", "unknown-entry-key",
    "bool-index", "int-index", "zero-index", "dotted-wordnet",
    "empty-part", "whitespace", "empty-key", "no-keys", "unknown-corpus", "empty-frame", "no-head", "two-heads",
])
def test_invalid_entries_rejected(frames_data, corrupt):
    entry = copy.deepcopy(frames_data[0])
    corrupt(entry)
    with pytest.raises((TypeError, ValueError)):
        WordNetVerbFrame.from_dict(entry)



def test_deprel_accepted_and_round_trips(frames_data):
    entry = copy.deepcopy(frames_data[0])
    entry["frame"][0]["deprel"] = "nsubj"
    next(el for el in entry["frame"] if el.get("head"))["deprel"] = "root"
    assert WordNetVerbFrame.from_dict(entry).to_dict() == entry


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("path", nargs="?", type=Path, default=DEFAULT_PATH)
    args = parser.parse_args(argv)

    with open(args.path, encoding="utf-8") as f:
        data = json.load(f)

    entries, errors = validate_entries(data)
    wordnet_errors = validate_against_wordnet(entries)
    if wordnet_errors is None:
        print("note: NLTK WordNet data not available; skipped WordNet cross-checks")
    else:
        errors.extend(wordnet_errors)

    for error in errors:
        print(f"ERROR {error}")
    total = len(data) if isinstance(data, list) else 0
    print(f"{len(entries)}/{total} entries valid, {len(errors)} error(s) in {args.path}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
