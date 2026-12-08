"""
Validate corpora/wordnet_verb_frames.json against uvi.dataclasses.WordNetVerbFrame.

Usage:
    python -m pytest tests/test_wordnet_verb_frames.py
    python tests/test_wordnet_verb_frames.py [path/to/wordnet_verb_frames.json]

Checks every entry's structure via WordNetVerbFrame.from_dict, then, if NLTK's
WordNet data is available, checks the entries against WordNet itself:
  - every frame index 1..N in VERB_FRAME_STRINGS has at least one entry
  - every synset named in a frame entity reference's id exists
and, if corpora/frame_entities.json exists, that every frame entity reference names
one of its ids.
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

from uvi.dataclasses.FrameEntity import FrameEntity  # noqa: E402
from uvi.dataclasses.WordNetVerbFrame import FrameEntityRef, WordNetVerbFrame  # noqa: E402
from uvi.frame_entities.constants import ID_DELIMITER  # noqa: E402
from uvi.wordnet import CLOSED_CLASS_UPOS, UD_TOKENS, as_frame_token  # noqa: E402

DEFAULT_PATH = REPO_ROOT / "corpora" / "wordnet_verb_frames.json"
ENTITIES_PATH = REPO_ROOT / "corpora" / "frame_entities.json"


def load_entity_ids(path=ENTITIES_PATH):
    """The ids in frame_entities.json, or None if it hasn't been built."""
    if not Path(path).exists():
        return None
    with open(path, encoding="utf-8") as f:
        return {entity["id"] for entity in json.load(f)}


def validate_entries(data, entity_ids=None):
    """Return (parsed entries, list of error strings) for the loaded JSON data."""
    if not isinstance(data, list):
        return [], [f"top level: expected a list of entries, got {type(data).__name__}"]

    entries, errors = [], []
    for i, raw in enumerate(data):
        try:
            entries.append(WordNetVerbFrame.from_dict(raw, entity_ids))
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

    named = {name for entry in entries for entity_id in entry.entity_ids
             for name in entity_id.split(ID_DELIMITER) if name}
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


def word_entry(frames_data):
    """An entry that starts with a closed-class word ("It is ----ing")."""
    return copy.deepcopy(next(e for e in frames_data if isinstance(e["frame"][0], str)))


def head_ref(entry):
    return next(t for t in entry["frame"] if isinstance(t, dict) and t.get("head"))


def test_entries_match_dataclass(frames_data):
    entries, errors = validate_entries(frames_data, load_entity_ids())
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


def test_tokens_are_references_or_closed_class_words(frames_data):
    for raw in frames_data:
        frame = WordNetVerbFrame.from_dict(raw)
        for token in frame.frame:
            if isinstance(token, str):
                assert UD_TOKENS[token]["upos"] in CLOSED_CLASS_UPOS, token
            else:
                assert isinstance(token, FrameEntityRef)
        assert frame.words == [t for t in raw["frame"] if isinstance(t, str)]
        assert frame.frame[frame.head_index].head


def test_open_class_token_without_id_rejected():
    with pytest.raises(ValueError):
        as_frame_token("Adjective", {"upos": "ADJ", "phrase": "ADJP", "deprel": "xcomp"})
    assert as_frame_token("It", {"upos": "PRON", "deprel": "expl"}) == "it"


@pytest.mark.parametrize("corrupt", [
    lambda e: e.pop("frame"),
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
    lambda e: e["frame"].remove(head_ref(e)),
    lambda e: e["frame"].append(dict(head_ref(e))),
    lambda e: e["frame"].__setitem__(0, ""),
    lambda e: e["frame"].__setitem__(0, "out of"),
    lambda e: e["frame"].__setitem__(0, 1),
    lambda e: e["frame"].__setitem__(0, None),
    lambda e: e["frame"].__setitem__(0, {"lemma": "it", "upos": "PRON", "deprel": "expl", "expletive": True}),
], ids=[
    "missing-key", "unknown-entry-key", "bool-index", "int-index", "zero-index", "dotted-wordnet",
    "empty-part", "whitespace", "empty-key", "no-keys", "unknown-corpus", "empty-frame", "no-head", "two-heads",
    "empty-word", "multiword", "int-token", "null-token", "inline-entity",
])
def test_invalid_entries_rejected(frames_data, corrupt):
    entry = word_entry(frames_data)
    corrupt(entry)
    with pytest.raises((TypeError, ValueError)):
        WordNetVerbFrame.from_dict(entry)


@pytest.mark.parametrize("corrupt", [
    lambda e: e["frame"][0].update(upos="NOUN"),                      # entity fields belong in frame_entities.json
    lambda e: e["frame"][0].update(deprel="root"),                    # root without head
    lambda e: e["frame"][0].update(head=True),                        # head without root
    lambda e: e["frame"][0].update(head="yes"),
    lambda e: head_ref(e).pop("head"),
    lambda e: head_ref(e).update(deprel="nsubj"),
    lambda e: e["frame"][0].update(deprel="subj"),
    lambda e: e["frame"][0].update(deprel="nsubj:Pass"),
    lambda e: e["frame"][0].update(id=""),
    lambda e: e["frame"][0].update(id=1),
    lambda e: e["frame"][0].update(id="no_such.n.01"),
    lambda e: e["frame"][0].pop("id"),
    lambda e: e["frame"].__setitem__(0, {"id": "agent.n.01", "base_synset": "agent.n.01"}),
], ids=["entity-field", "root-not-head", "head-not-root", "non-bool-head", "head-dropped", "head-wrong-deprel",
        "bad-deprel", "bad-deprel-subtype", "empty-id", "int-id", "unknown-id", "no-id", "inline-entity"])
def test_invalid_references_rejected(frames_data, corrupt):
    entry = copy.deepcopy(frames_data[0])
    assert isinstance(entry["frame"][0], dict) and not entry["frame"][0].get("head")
    corrupt(entry)
    with pytest.raises((TypeError, ValueError)):
        WordNetVerbFrame.from_dict(entry, entity_ids={"agent.n.01", "entity.n.01", "verb.n.02"})


def test_references_resolve(frames_data):
    if not ENTITIES_PATH.exists():
        pytest.skip(f"{ENTITIES_PATH} not built")
    with open(ENTITIES_PATH, encoding="utf-8") as f:
        entities = {e["id"]: FrameEntity.from_dict(e) for e in json.load(f)}
    for raw in frames_data:
        frame = WordNetVerbFrame.from_dict(raw, entities)
        resolved = frame.resolve(entities)
        assert sum(isinstance(t, FrameEntity) and t.head for t in resolved) == 1
        for token, entity in zip(frame.frame, resolved):
            if isinstance(token, FrameEntityRef):
                assert (entity.id, entity.deprel, entity.head) == (token.id, token.deprel, token.head)
            else:
                assert entity is token


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("path", nargs="?", type=Path, default=DEFAULT_PATH)
    args = parser.parse_args(argv)

    with open(args.path, encoding="utf-8") as f:
        data = json.load(f)

    entries, errors = validate_entries(data, load_entity_ids())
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
