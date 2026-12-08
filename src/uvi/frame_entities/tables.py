"""
Curated tables that steer how frame entity labels are mapped to WordNet.

Keys are normalized labels (see label_mapping.normalize): lowercase, spaces and
hyphens as underscores, trailing numbers and the prefixes in DROPPED_PREFIXES removed.
The tables are plain dicts, so they can be edited at runtime before calling
analyze_label.
"""
from typing import Dict, Optional, Tuple

# WordNet's thematic-role synsets used as proto-roles. Not patient.n.01, which in
# WordNet 3.0 is "a person who requires medical care".
AGENT = "agentive_role.n.01"
PATIENT = "affected_role.n.01"

# Base noun for labels that are abbreviations or whose usual sense is wrong.
# A value is a lemma to look up ("agent"), an exact synset ("state.n.02"),
# or None for labels with nothing to map.
LABEL_OVERRIDES: Dict[str, Optional[str]] = {
    # PropBank function tags
    "pag": "agent", "ppt": "patient", "gol": "goal", "dir": "direction", "loc": "locative",
    "tmp": "temporal", "mnr": "manner", "ext": "extent", "cau": "cause", "prp": "purpose",
    "prd": "predicate", "com": "companion", "vsp": None, "adj": None, "adv": None, "rec": None,
    # VerbNet selectional restrictions
    "animate": "animate_thing", "src": "source", "dest": "destination", "dest_dir": "destination",
    "dest_conf": "destination", "src_conf": "source", "int_control": None, "refl": None,
    "concrete": "physical_entity.n.01",   # not the building material
    "state": "state.n.02",                # a condition, not a political state
    # VerbNet roles
    "causer": "causal_agent",
    # FrameNet semantic types
    "sentient": "being", "locative_relation": "location", "human_act": "human_action",
}

# Proto-role of a label
SEMANTIC_ROLES: Dict[str, str] = {
    "agent": AGENT, "pag": AGENT, "causer": AGENT, "actor": AGENT,
    "patient": PATIENT, "ppt": PATIENT, "theme": PATIENT, "experiencer": PATIENT,
}

# Agent-noun suffixes: base synset and default role for agent nouns WordNet lacks
# (Experiencer, Cognizer, Evaluee)
AGENTIVE_SUFFIXES: Dict[str, Tuple[str, str]] = {
    "er": ("agent.n.01", AGENT),
    "or": ("agent.n.01", AGENT),
    "ee": ("agent.n.01", PATIENT),
}

# Prefixes dropped before analysis (Co-Agent -> agent, Re-encoding -> encoding)
DROPPED_PREFIXES: Tuple[str, ...] = ("co", "re")

# WordNet parts of speech tried, in order, for modifiers before the head and for _of_ complements
PREMODIFIER_POS: Tuple[str, ...] = ("a", "n", "v")
COMPLEMENT_POS: Tuple[str, ...] = ("n", "v", "a")
