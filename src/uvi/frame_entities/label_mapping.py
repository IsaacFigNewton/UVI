"""
Map frame entity labels (VerbNet roles, FrameNet frame elements, PropBank function tags,
selectional restrictions, semantic types) to WordNet.

Each label is split into three parts:

    base_synset      the head noun: what kind of thing the entity is
    modifier_synset  a word before the head, or the complement after "_of_"
    semantic_role    proto-role: AGENT or PATIENT

    >>> analyze_label("Body_location")      # base location.n.01, modifier body.n.01
    >>> analyze_label("Time_of_creation")   # base time.n.01, modifier creation.n.01
    >>> analyze_label("Experiencer")        # base agent.n.01, modifier experience.v.01, role PATIENT

How each part is found:

- All three: a hand-picked entry in constants.LABEL_REPLACEMENTS, if the label has one.
- Base: an override from LABEL_OVERRIDES, else the whole label if WordNet has it as a noun,
  else the longest noun at the end of the part before "_of_". A thematic-role sense is
  preferred when the noun has one (Patient -> affected_role.n.01). Agent nouns WordNet lacks
  get the base from AGENTIVE_SUFFIXES, and the verb they derive from becomes the modifier.
- Modifier: words before the head are looked up in PREMODIFIER_POS order, an "_of_" complement
  in COMPLEMENT_POS order; the whole phrase first, then the word nearest the head. Labels with
  no noun at all keep only a modifier.
- Semantic role: SEMANTIC_ROLES, else the default role of the agent-noun suffix.
"""
import re
from dataclasses import asdict, dataclass, fields
from functools import lru_cache
from typing import Dict, FrozenSet, Iterable, Optional, Sequence, Tuple

import pandas as pd
from nltk.corpus import wordnet as wn

from . import constants, tables
from .extract import split_label

SYNSET_NAME = re.compile(r".+\.[nvasr]\.\d{2}")


@dataclass(frozen=True)
class LabelAnalysis:
    """How one frame entity label maps to WordNet."""
    key: str                               # normalized label
    match: str                             # how it was found: replacement, override, exact, head, agentive, unmapped
    base_lemma: Optional[str] = None
    base_synset: Optional[str] = None
    modifier_lemma: Optional[str] = None
    modifier_synset: Optional[str] = None
    semantic_role: Optional[str] = None


@lru_cache(maxsize=None)
def thematic_roles() -> FrozenSet:
    """WordNet's thematic-role synsets: the hyponyms of semantic_role.n.01."""
    return frozenset(wn.synset("semantic_role.n.01").closure(lambda s: s.hyponyms()))


def normalize(label: str) -> str:
    """Lowercase, underscores for spaces and hyphens, trailing number and dropped prefixes removed."""
    key = re.sub(r"[\s\-]+", "_", label.strip()).lower()
    key = re.sub(r"_?\d+$", "", key)
    for prefix in tables.DROPPED_PREFIXES:
        if key.startswith(prefix + "_"):
            key = key[len(prefix) + 1:]
    return key


def base_from(synsets: Sequence):
    """Prefer a thematic-role sense, else the most frequent sense."""
    roles = thematic_roles()
    return next((s for s in synsets if s in roles), synsets[0] if synsets else None)


def resolve_target(target: str):
    """An override value: an exact synset name, or a lemma resolved with base_from."""
    if SYNSET_NAME.fullmatch(target):
        return wn.synset(target)
    return base_from(wn.synsets(target, pos=wn.NOUN))


def noun_base(lemma: str):
    """Base synset for a head noun; single-word overrides apply inside compounds too."""
    target = tables.LABEL_OVERRIDES.get(lemma)
    return resolve_target(target) if target else base_from(wn.synsets(lemma, pos=wn.NOUN))


def lookup(phrase: str, pos_order: Iterable[str]) -> Tuple[Optional[str], Optional[object]]:
    """Whole phrase first, then the word nearest the head; first POS with a synset wins."""
    words = phrase.split("_")
    for lemma in dict.fromkeys(["_".join(words), words[-1], words[0]]):
        for pos in pos_order:
            synsets = wn.synsets(lemma, pos=pos)
            if synsets:
                return lemma, synsets[0]
    return None, None


def verb_stem(word: str) -> Tuple[Optional[str], Optional[object]]:
    """experiencer -> experience, cognizer -> cognize, expressor -> express, evaluee -> evaluate."""
    for stem in (word[:-1], word[:-2], word[:-2] + "e", word[:-3], word[:-2] + "ate"):
        if len(stem) > 2:
            synsets = wn.synsets(stem, pos=wn.VERB)
            if synsets:
                return stem, synsets[0]
    return None, None


def analyze_label(label: str) -> LabelAnalysis:
    """
    Split a frame entity label into base synset, modifier synset and semantic role.

    label may carry a corpus prefix ("framenet.Body_location"); it is ignored here,
    so the same label maps the same way in every corpus.
    """
    key = normalize(split_label(label)[1])
    out = {"key": key, "match": "unmapped", "semantic_role": tables.SEMANTIC_ROLES.get(key)}

    def set_base(lemma, synset, how):
        out.update(base_lemma=lemma, base_synset=synset.name() if synset else None, match=how)

    if key in constants.LABEL_REPLACEMENTS:
        base, modifier, role = constants.LABEL_REPLACEMENTS[key]
        base_synset = wn.synset(base) if base else None
        modifier_synset = wn.synset(modifier) if modifier else None
        return LabelAnalysis(
            key=key, match="replacement",
            base_lemma=base_synset.lemma_names()[0] if base_synset else None,
            base_synset=base,
            modifier_lemma=modifier_synset.lemma_names()[0] if modifier_synset else None,
            modifier_synset=modifier,
            semantic_role=role or out["semantic_role"],
        )

    if key in tables.LABEL_OVERRIDES:
        target = tables.LABEL_OVERRIDES[key]
        if target is None:
            out["match"] = "override"
        else:
            set_base(target, resolve_target(target), "override")
        return LabelAnalysis(**out)

    if noun_base(key):
        set_base(key, noun_base(key), "exact")
        return LabelAnalysis(**out)

    head_part, _, complement = key.partition("_of_")
    words = head_part.split("_")
    premodifiers = None
    for i in range(1, len(words)):
        candidate = "_".join(words[i:])
        if noun_base(candidate):
            set_base(candidate, noun_base(candidate), "head")
            premodifiers = "_".join(words[:i])
            break
    if out.get("base_synset") is None and complement and noun_base(head_part):
        set_base(head_part, noun_base(head_part), "head")

    if out.get("base_synset") is None:
        head = words[-1]
        if head.endswith("s") and not head.endswith("ss"):
            head = head[:-1]  # Cognizers -> cognizer
        suffix = next((s for s in tables.AGENTIVE_SUFFIXES if head.endswith(s)), None)
        stem, verb = verb_stem(head) if suffix else (None, None)
        if verb:
            base, role = tables.AGENTIVE_SUFFIXES[suffix]
            set_base(head, wn.synset(base), "agentive")
            out.update(modifier_lemma=stem, modifier_synset=verb.name())
            out["semantic_role"] = out["semantic_role"] or role
            return LabelAnalysis(**out)
        premodifiers = head_part  # no noun at all: the label is only a modifier

    if complement:
        lemma, synset = lookup(complement, tables.COMPLEMENT_POS)
    elif premodifiers:
        lemma, synset = lookup(premodifiers, tables.PREMODIFIER_POS)
    else:
        lemma, synset = None, None
    out.update(modifier_lemma=lemma, modifier_synset=synset.name() if synset else None)
    return LabelAnalysis(**out)


def analyze_labels(labels: Iterable[str]) -> Dict[str, LabelAnalysis]:
    """analyze_label for each distinct label, keyed by label in sorted order."""
    return {label: analyze_label(label) for label in sorted(set(labels))}


def label_table(labels: Iterable[str]) -> pd.DataFrame:
    """analyze_labels as a DataFrame indexed by label, one column per LabelAnalysis field."""
    analyses = analyze_labels(labels)
    return pd.DataFrame([asdict(a) for a in analyses.values()],
                        index=pd.Index(list(analyses), name="label"),
                        columns=[f.name for f in fields(LabelAnalysis)])
