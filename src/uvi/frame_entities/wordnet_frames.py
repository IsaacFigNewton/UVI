"""
Frame entities of WordNet's verb frames, in the same shape as the other corpora's.

WordNet's frames ("Somebody %s something") are standardized by uvi.wordnet.build_verb_frames,
whose argument slots already carry their synsets (somebody -> agent.n.01, something ->
entity.n.01, (body part) -> part.n.03 + body.n.01), so they skip label_mapping: each slot
with a base or modifier synset becomes one row, with the columns of records joined with
label_table() and match "wordnet".

    frame  "8"                  the WordNet frame ID (slash variants share it)
    fe     "2"                  the slot's token position in the frame
    source "verb_frame"
    label  "wordnet.something"  the slot's token, lowercased ("(body part)" -> "body_part")
"""
import re
from typing import Iterator, Optional, Sequence

import pandas as pd
from nltk.corpus import wordnet as wn

from .constants import DEFAULT_POLARITY
from .extract import corpus_label

SOURCE = "verb_frame"
COLUMNS = ["frame", "fe", "source", "label", "polarity", "key", "match",
           "base_lemma", "base_synset", "modifier_lemma", "modifier_synset", "semantic_role"]


def slot_label(token: str) -> str:
    """'Somebody' -> 'somebody', '(body part)' -> 'body_part'."""
    return re.sub(r"[^a-z0-9]+", "_", token.lower()).strip("_")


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


def wordnet_frame_entities(frame_strings: Optional[Sequence[Optional[str]]] = None) -> pd.DataFrame:
    """One row per WordNet frame slot with a synset (slash variants deduplicated)."""
    return pd.DataFrame(list(wordnet_rows(frame_strings)), columns=COLUMNS).drop_duplicates(ignore_index=True)
