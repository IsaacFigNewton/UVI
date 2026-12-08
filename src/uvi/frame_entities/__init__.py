"""Extract frame entities from VerbNet, FrameNet and PropBank and map their labels to WordNet synsets."""
from .constants import (
    CORPUS_NAMES,
    DEFAULT_PHRASE,
    DEFAULT_POLARITY,
    DEFAULT_UPOS,
    DEFAULT_XPOS,
    FRAME_ENTITY_DEFAULTS,
    LABEL_REPLACEMENTS,
    Replacement,
)
from .entities import build_frame_entities, write_frame_entities
from .extract import (
    FrameEntityRecord,
    corpus_label,
    extract_records,
    framenet_records,
    propbank_records,
    split_label,
    verbnet_records,
)
from .label_mapping import (
    LabelAnalysis,
    analyze_label,
    analyze_labels,
    label_table,
    normalize,
    thematic_roles,
)
from .wordnet_frames import wordnet_frame_entities, wordnet_ud_properties
from .tables import (
    AGENT,
    AGENTIVE_SUFFIXES,
    COMPLEMENT_POS,
    DROPPED_PREFIXES,
    LABEL_OVERRIDES,
    PATIENT,
    PREMODIFIER_POS,
    SEMANTIC_ROLES,
)

__all__ = [
    "LABEL_REPLACEMENTS", "Replacement", "CORPUS_NAMES", "FRAME_ENTITY_DEFAULTS",
    "DEFAULT_UPOS", "DEFAULT_XPOS", "DEFAULT_PHRASE", "DEFAULT_POLARITY",
    "build_frame_entities", "write_frame_entities", "wordnet_frame_entities", "wordnet_ud_properties",
    "FrameEntityRecord", "corpus_label", "split_label", "extract_records", "framenet_records", "propbank_records", "verbnet_records",
    "LabelAnalysis", "analyze_label", "analyze_labels", "label_table", "normalize", "thematic_roles",
    "AGENT", "PATIENT", "AGENTIVE_SUFFIXES", "COMPLEMENT_POS", "DROPPED_PREFIXES",
    "LABEL_OVERRIDES", "PREMODIFIER_POS", "SEMANTIC_ROLES",
]
