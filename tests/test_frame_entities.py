"""Validate corpora/frame_entities.json against the FrameEntity dataclass."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from dataclasses import fields  # noqa: E402

from uvi.dataclasses.FrameEntity import FrameEntity  # noqa: E402
from uvi.frame_entities.constants import FRAME_ENTITY_DEFAULTS  # noqa: E402

PATH = Path(__file__).resolve().parents[1] / "corpora" / "frame_entities.json"


@pytest.fixture(scope="module")
def entities_data():
    if not PATH.exists():
        pytest.skip(f"{PATH} not built")
    return json.loads(PATH.read_text(encoding="utf-8"))


def test_entries_match_dataclass_and_round_trip(entities_data):
    for raw in entities_data:
        assert FrameEntity.from_dict(raw).to_dict() == raw


def test_entries_unique_and_labelled(entities_data):
    ids = [e["id"] for e in entities_data]
    assert len(ids) == len(set(ids))
    assert all(e["corpus_labels"] for e in entities_data)


def test_corpus_labels_round_trip():
    entity = FrameEntity(upos="NOUN", corpus_labels=["framenet.Cognizer", "verbnet.Agent"], polarity="-")
    assert FrameEntity.from_dict(entity.to_dict()) == entity


def test_all_fields_optional_and_polarity_defaults_positive():
    entity = FrameEntity.from_dict({})
    assert entity.polarity == "+" and entity.to_dict() == {}
    assert FrameEntity.from_dict({"lemma": None, "polarity": "+"}).to_dict() == {}


def test_defaults_come_from_constants():
    assert {f.name: f.default for f in fields(FrameEntity)} == FRAME_ENTITY_DEFAULTS


@pytest.mark.parametrize("data", [
    {"base_synset": "agent.n.01"},                                         # missing id
    {"id": "agent.n.01+x", "base_synset": "agent.n.01"},                   # wrong id
    {"id": "agent.n.01", "base_synset": "agent.n.01", "modifier_synset": "body.n.01"},
    {"id": "agent.n.01"},                                                  # id without synsets
], ids=["missing", "wrong", "missing-modifier", "no-synsets"])
def test_bad_ids_rejected(data):
    with pytest.raises(ValueError):
        FrameEntity.from_dict(data)


def test_ids():
    assert FrameEntity.make_id("part.n.03", "body.n.01") == "part.n.03+body.n.01"
    assert FrameEntity.make_id("agent.n.01", None) == "agent.n.01"
    assert FrameEntity.make_id(None, "pointed.a.01") == "+pointed.a.01"
    assert FrameEntity.make_id(None, None) is None


# A frame's head verb as WordNetVerbFrame.resolve gives it: its frame_entities.json entry
# plus the frame's deprel and head
HEAD_VERB = {"id": "verb.n.02", "upos": "VERB", "xpos": None, "feats": {"VerbForm": "Fin"}, "phrase": None,
             "base_synset": "verb.n.02", "deprel": "root", "head": True}


def test_head_verb_accepted_and_round_trips():
    assert FrameEntity.from_dict(HEAD_VERB).to_dict() == HEAD_VERB


@pytest.mark.parametrize("corrupt", [
    lambda e: e.update(upos="NOUNX"),
    lambda e: e.update(xpos="XX"),
    lambda e: e["feats"].update(Foo="Bar"),
    lambda e: e["feats"].update(Number="Dual"),
    lambda e: e.update(base_synset="not a synset"),
    lambda e: e.update(id="red.a.01", base_synset="red.a.01"),
    lambda e: e.update(id="verb.n.02+x", modifier_synset="x"),
    lambda e: e.update(semantic_role="patient.n.01"),
    lambda e: e.update(synset="entity.n.01"),
    lambda e: e.update(corpus_labels=["Agent"]),
    lambda e: e.update(corpus_labels=["ontonotes.Agent"]),
    lambda e: e.update(corpus_labels=["verbnet.Agent", "verbnet.Agent"]),
    lambda e: e.update(corpus_labels=[]),
    lambda e: e.update(corpus_labels="verbnet.Agent"),
    lambda e: e.update(polarity="positive"),
    lambda e: e.update(polarity=None),
    lambda e: e.update(phrase="XP"),
    lambda e: e.update(deprel="subj"),
    lambda e: e.update(deprel="nsubj:Pass"),
    lambda e: e.update(head=False),
    lambda e: e.update(deprel="nsubj"),
    lambda e: e.update(upos="NOUN"),
    lambda e: e.update(expletive=True),
], ids=[
    "bad-upos", "bad-xpos", "unknown-feature", "bad-feature-value", "bad-synset", "non-noun-base",
    "bad-modifier", "bad-role", "old-synset-key", "unprefixed-label", "unknown-label-corpus", "duplicate-labels",
    "empty-labels", "labels-not-list", "bad-polarity", "null-polarity", "bad-phrase", "bad-deprel",
    "bad-deprel-subtype", "root-not-head", "head-not-root", "non-verb-head", "non-pronoun-expletive",
])
def test_invalid_entities_rejected(corrupt):
    entity = json.loads(json.dumps(HEAD_VERB))
    corrupt(entity)
    with pytest.raises((TypeError, ValueError)):
        FrameEntity.from_dict(entity)
