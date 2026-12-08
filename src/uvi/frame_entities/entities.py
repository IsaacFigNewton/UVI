"""
Collapse mapped frame entity records into unique FrameEntity entries.

Most frame entities are argument slots: a common noun standing for an NP, which are the
FrameEntity defaults (upos NOUN, xpos NN, phrase NP), so none of these are written, and no
morphological features are set, since no corpus label states any. Entities whose UD
properties are known from elsewhere (WordNet's frame slots: %s is a VERB, Adjective an ADJP;
see wordnet_frames.wordnet_ud_properties) get them through ud_properties.
Entries are told apart by their id, base_synset + "+" + modifier_synset; corpus_labels lists
every "<corpus>.<label>" that maps to them. Records that share an id but disagree on
semantic_role or polarity are merged, and the disagreeing field is dropped:

    {"id": "agent.n.01+experience.v.01", "base_synset": "agent.n.01", "modifier_synset": "experience.v.01",
     "semantic_role": "affected_role.n.01",
     "corpus_labels": ["framenet.Experiencer", "propbank.Experiencer", "verbnet.Experiencer"]}

polarity is only written when "-" (the FrameEntity default is "+").

build_frame_entities() takes the records joined with label_table() (the notebook's fe_synsets);
write_frame_entities() saves them as corpora/frame_entities.json.
"""
import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple, Union

import pandas as pd

# The module, not the class: dataclasses.FrameEntity imports this package's constants, so
# this module can be loaded while FrameEntity is still being defined.
from ..dataclasses import FrameEntity as frame_entity
from .constants import FRAME_ENTITY_DEFAULTS

KEY_FIELDS = ("base_synset", "modifier_synset")


def _value(x) -> Optional[str]:
    return None if pd.isna(x) else x


def _agreed(values: set, default):
    """The one value all records share, else the default (a disagreement is dropped)."""
    return next(iter(values)) if len(values) == 1 else default


def build_frame_entities(fe_synsets: pd.DataFrame,
                         ud_properties: Optional[Mapping[str, Mapping[str, Any]]] = None
                         ) -> List["frame_entity.FrameEntity"]:
    """
    One FrameEntity per id, i.e. per distinct (base_synset, modifier_synset), among the records
    with at least a base or modifier synset, with the sorted labels behind it. semantic_role and
    polarity are kept only when every record of the id agrees on them (a missing role counts as
    a value); otherwise they fall back to the defaults (no role, "+"). Sorted by id.

    ud_properties: {id: FrameEntity UD fields (upos, xpos, feats, phrase, ...)} for entities that
    are not the default NOUN/NN/NP, e.g. wordnet_frames.wordnet_ud_properties().
    """
    ud_properties = ud_properties or {}
    rows = fe_synsets[fe_synsets["base_synset"].notna() | fe_synsets["modifier_synset"].notna()]
    groups: Dict[Tuple, Dict[str, set]] = {}
    for row in rows[list(KEY_FIELDS) + ["semantic_role", "polarity", "label"]].itertuples(index=False):
        base, modifier, role, polarity, label = (_value(x) for x in row)
        group = groups.setdefault((base, modifier), {"roles": set(), "polarities": set(), "labels": set()})
        group["roles"].add(role)
        group["polarities"].add(polarity)
        group["labels"].add(label)

    entities = []
    for (base, modifier), group in groups.items():
        entity_id = frame_entity.FrameEntity.make_id(base, modifier)
        entities.append(frame_entity.FrameEntity(
            **ud_properties.get(entity_id, {}),
            id=entity_id,
            base_synset=base, modifier_synset=modifier,
            semantic_role=_agreed(group["roles"], FRAME_ENTITY_DEFAULTS["semantic_role"]),
            polarity=_agreed(group["polarities"], FRAME_ENTITY_DEFAULTS["polarity"]),
            corpus_labels=sorted(group["labels"])))
    return sorted(entities, key=lambda e: e.id)


def write_frame_entities(path: Union[str, Path], entities: Iterable["frame_entity.FrameEntity"]) -> None:
    """Write entities to a JSON list, each in FrameEntity.to_dict() form."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump([entity.to_dict() for entity in entities], f, indent=2)
