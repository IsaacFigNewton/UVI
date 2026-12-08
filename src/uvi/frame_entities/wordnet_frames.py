"""
Frame entities of WordNet's verb frames, in the same shape as the other corpora's.

WordNet's frames ("Somebody %s something") are standardized by uvi.wordnet.build_verb_frames,
whose open-class slots already carry their synsets (somebody -> agent.n.01, something ->
entity.n.01, (body part) -> part.n.03 + body.n.01, %s -> verb.n.02, PP ->
prepositional_phrase.n.01), so they skip label_mapping: each slot with a base or modifier
synset becomes one row, with the columns of records joined with label_table() and match
"wordnet". Closed-class words ("to", "it") have no synset and no row.

    frame  "8"                  the WordNet frame ID (slash variants share it)
    fe     "2"                  the slot's token position in the frame
    source "verb_frame"
    label  "wordnet.something"  the slot's token, lowercased ("(body part)" -> "body_part",
                                "%s" -> "frame_verb", "%sing" -> "frame_verb_ing")

Unlike the other corpora's entities, not every WordNet slot is a noun standing for an NP
(%s is a VERB, Adjective an ADJP); wordnet_ud_properties() gives each slot id's UD properties
for build_frame_entities to write into frame_entities.json.
"""
import re
from typing import Any, Dict, Iterator, Optional, Sequence

import pandas as pd
from nltk.corpus import wordnet as wn

from .constants import DEFAULT_POLARITY
from .extract import corpus_label

SOURCE = "verb_frame"
COLUMNS = ["frame", "fe", "source", "label", "polarity", "key", "match",
           "base_lemma", "base_synset", "modifier_lemma", "modifier_synset", "semantic_role"]


# Labels for the frame's own verb, whose tokens are format placeholders
VERB_SLOT_LABELS = {"%s": "frame_verb", "%sing": "frame_verb_ing"}

# FrameEntity fields describing a slot's UD properties, as opposed to its frame-specific
# deprel/head or its synsets
UD_FIELDS = ("lemma", "upos", "xpos", "suffix", "feats", "phrase", "expletive")


def slot_label(token: str) -> str:
    """'Somebody' -> 'somebody', '(body part)' -> 'body_part', '%s' -> 'frame_verb'."""
    key = token.lower()
    return VERB_SLOT_LABELS.get(key) or re.sub(r"[^a-z0-9]+", "_", key).strip("_")


def _lemma(synset: Optional[str]) -> Optional[str]:
    return wn.synset(synset).lemma_names()[0] if synset else None


def wordnet_rows(frame_strings: Optional[Sequence[Optional[str]]] = None) -> Iterator[dict]:
    # Imported here: uvi.wordnet loads the dataclasses, which import this package's constants
    from ..wordnet.verb_frames import expand_alternatives, frame_to_ud, tokenize_frame
    if frame_strings is None:
        from nltk.corpus.reader.wordnet import VERB_FRAME_STRINGS
        frame_strings = VERB_FRAME_STRINGS

    for frame_id, frame in enumerate(frame_strings):
        if frame is None:
            continue
        for variant in expand_alternatives(frame):
            for position, (token, entity) in enumerate(zip(tokenize_frame(variant), frame_to_ud(variant))):
                base, modifier = entity.get("base_synset"), entity.get("modifier_synset")
                if not (base or modifier):
                    continue
                key = slot_label(token)
                yield {"frame": str(frame_id), "fe": str(position), "source": SOURCE,
                       "label": corpus_label("wordnet", key), "polarity": DEFAULT_POLARITY,
                       "key": key, "match": "wordnet",
                       "base_lemma": _lemma(base), "base_synset": base,
                       "modifier_lemma": _lemma(modifier), "modifier_synset": modifier,
                       "semantic_role": entity.get("semantic_role")}


def wordnet_ud_properties(frame_strings: Optional[Sequence[Optional[str]]] = None) -> Dict[str, Dict[str, Any]]:
    """
    {frame entity id: its UD properties (upos, xpos, feats, phrase, ...)} for every WordNet slot
    with a synset, e.g. "verb.n.02" -> {"upos": "VERB", "xpos": None, "feats": {"VerbForm": "Fin"}, ...}.
    Raises ValueError if two slots with the same id disagree.
    """
    from ..wordnet.verb_frames import expand_alternatives, frame_to_ud
    if frame_strings is None:
        from nltk.corpus.reader.wordnet import VERB_FRAME_STRINGS
        frame_strings = VERB_FRAME_STRINGS

    properties: Dict[str, Dict[str, Any]] = {}
    for frame in frame_strings:
        if frame is None:
            continue
        for variant in expand_alternatives(frame):
            for entity in frame_to_ud(variant):
                if "id" not in entity:
                    continue
                ud = {name: entity[name] for name in UD_FIELDS if name in entity}
                if properties.setdefault(entity["id"], ud) != ud:
                    raise ValueError(f"WordNet slots with id {entity['id']!r} disagree on UD properties: "
                                     f"{properties[entity['id']]} vs {ud}")
    return properties


def wordnet_frame_entities(frame_strings: Optional[Sequence[Optional[str]]] = None) -> pd.DataFrame:
    """One row per WordNet frame slot with a synset (slash variants deduplicated)."""
    return pd.DataFrame(list(wordnet_rows(frame_strings)), columns=COLUMNS).drop_duplicates(ignore_index=True)
