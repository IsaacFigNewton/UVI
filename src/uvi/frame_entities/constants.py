"""
Hand-picked analyses for frame entity labels the rules in label_mapping cannot resolve.

These are the labels that came out "unmapped" (no base synset, no override): mostly
FrameNet frame element names WordNet has no noun for (Depictive, Subregion, Cotheme),
past participles (Attacked, Executed), and VerbNet shape restrictions (pointy, elongated).
Each sense was chosen from the FrameNet FE definition or the VerbNet restriction it names.

Keys are normalized labels (see label_mapping.normalize). Values give exact synsets;
analyze_label uses them as-is, with match "replacement".

Conventions, kept consistent with the rest of the mapping:
- semantic_role is PATIENT for entities causally affected by the event (attacked, executed,
  burned, consumed) and AGENT for those causing it; None when neither fits.
- Past participles get a generic base (entity.n.01, or person.n.01 for sentient FEs)
  and the verb as modifier, as agent nouns do with agent.n.01.
- Cotheme mirrors Theme (subject.n.01, PATIENT), which is how Co-Theme already maps.

Also holds the values FrameEntity assumes when a field is absent (FRAME_ENTITY_DEFAULTS)
and the corpora a "<corpus>.<label>" key can name (CORPUS_NAMES).
"""
from typing import Any, Dict, NamedTuple, Optional

from .tables import AGENT, PATIENT


class Replacement(NamedTuple):
    base_synset: Optional[str]
    modifier_synset: Optional[str] = None
    semantic_role: Optional[str] = None


LABEL_REPLACEMENTS: Dict[str, Replacement] = {
    # --- FrameNet: no WordNet noun for the label ---
    # "describes the Agent during the event": a secondary predicate naming a state
    "depictive":                Replacement("state.n.02"),
    "depictive_of_represented": Replacement("state.n.02", "typify.v.02"),
    # "the place on the Asset covered by the Armor"
    "subregion":                Replacement("region.n.01"),
    "subregion_bodypart":       Replacement("region.n.01", "body_part.n.01"),
    "bodypart_of_agent":        Replacement("body_part.n.01", "agent.n.01"),
    # concessive clause ("although ...")
    "concessive":               Replacement("clause.n.01", "concessive.a.01"),
    # "the second moving object"; same as Theme / Co-Theme
    "cotheme":                  Replacement("subject.n.01", None, PATIENT),
    # "entity whose location is established by examining the Profiled_region"
    "trajector":                Replacement("entity.n.01", "located.s.01"),
    # "object that burns as a result of the Cause"
    "flammables":               Replacement("fuel.n.01", "flammable.s.01", PATIENT),
    # "entities being consumed by the Ingestor"
    "ingestibles":              Replacement("food.n.01", None, PATIENT),
    # "substance or behavior to which the Addict is dependent"
    "addictant":                Replacement("entity.n.01", "addictive.a.01"),
    # "causes a change in the Material"
    "alterant":                 Replacement("causal_agent.n.01", "change.v.01", AGENT),
    # "the period within which an Emergency has occurred"
    "timespan":                 Replacement("time_period.n.01"),
    # subevents of a process
    "subevent":                 Replacement("event.n.01"),
    "initial_subevent":         Replacement("event.n.01", "initial.s.01"),
    "next_subevent":            Replacement("event.n.01", "following.s.02"),
    "final_subevent":           Replacement("event.n.01", "concluding.s.01"),
    # set and type relations
    "subtype":                  Replacement("type.n.01"),
    "superset":                 Replacement("set.n.01"),
    "ordinality":               Replacement("ordinal_number.n.01"),
    # "an individual negatively affected by the death of the Protagonist"
    "maleficiary":              Replacement("victim.n.01", None, PATIENT),
    # "the person who fills the role named by the Kinship term"
    "alter":                    Replacement("relative.n.01"),
    # "a good given or a service rendered ... in return"
    "countertransfer":          Replacement("recompense.n.01"),
    # "a physical entity whose color is similar to the designated color"
    "comparand":                Replacement("physical_entity.n.01", "compare.v.03"),
    # "performs some action in order to have a perceptual experience"
    "perceiver_agentive":       Replacement("perceiver.n.01", None, AGENT),
    # "the entity located in an indirectly accessible location relative to the Agent"
    "targeted":                 Replacement("target.n.01"),

    # --- FrameNet: adjectives and past participles ---
    "new":                      Replacement("entity.n.01", "new.a.01"),
    "other":                    Replacement("person.n.01", "other.a.01"),           # semType Sentient
    "desirable":                Replacement("activity.n.01", "desirable.a.01"),     # "event or activity"
    "required":                 Replacement("situation.n.01", "compulsory.s.01"),   # state of affairs the Law requires
    "forbidden":                Replacement("situation.n.01", "forbidden.s.01"),    # state of affairs the Law disallows
    "affected":                 Replacement("entity.n.01", "affect.v.01", PATIENT),
    "attacked":                 Replacement("entity.n.01", "attack.v.01", PATIENT),
    "executed":                 Replacement("person.n.01", "execute.v.01", PATIENT),  # semType Sentient
    "eclipsed":                 Replacement("object.n.01", "eclipse.v.02"),         # "blocked from view"
    "supported":                Replacement("entity.n.01", "hold.v.10"),            # physical support
    "represented":              Replacement("entity.n.01", "typify.v.02"),
    "indicated":                Replacement("phenomenon.n.01", "bespeak.v.01"),     # "phenomenon signified"

    # --- VerbNet selectional restrictions ---
    "eventive":                 Replacement("event.n.01"),
    "biotic":                   Replacement("living_thing.n.01", "biotic.a.01"),
    "elongated":                Replacement("object.n.01", "elongate.s.02"),        # long and slender
    "nonrigid":                 Replacement("object.n.01", "flexible.a.02"),        # able to bend
    "pointy":                   Replacement("object.n.01", "pointed.a.01"),
}


# Corpora a corpus label can name: labels are "<corpus>.<label>", e.g. "verbnet.Agent"
CORPUS_NAMES = ("verbnet", "framenet", "propbank", "wordnet")

# What a frame entity is assumed to be when the source says nothing more: a common noun
# (UPOS NOUN, Penn NN) standing for a noun phrase, described positively by its labels.
DEFAULT_UPOS = "NOUN"
DEFAULT_XPOS = "NN"
DEFAULT_PHRASE = "NP"
DEFAULT_POLARITY = "+"

# Joins base_synset and modifier_synset in a frame entity's id: "part.n.03+body.n.01"
ID_DELIMITER = "+"

# Every FrameEntity field's default. FrameEntity.to_dict() writes a field only when its
# value differs from this, and from_dict() fills in absent fields from it.
FRAME_ENTITY_DEFAULTS: Dict[str, Any] = {
    "id": None,                # derived from the synsets; see FrameEntity.make_id
    "lemma": None,
    "upos": DEFAULT_UPOS,
    "xpos": DEFAULT_XPOS,
    "suffix": None,
    "feats": None,             # only features the source states; never assumed
    "deprel": None,
    "phrase": DEFAULT_PHRASE,
    "base_synset": None,
    "modifier_synset": None,
    "semantic_role": None,
    "corpus_labels": None,
    "polarity": DEFAULT_POLARITY,
    "head": False,
    "expletive": False,
}
