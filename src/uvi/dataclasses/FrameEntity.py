"""
One token of a frame, described with Universal Dependencies properties and WordNet synsets.

    {"lemma": null, "upos": "NOUN", "xpos": "NN", "feats": {"Number": "Sing"},
     "suffix": null, "deprel": "nsubj", "phrase": "NP", "base_synset": "agent.n.01"}

lemma, upos, xpos, feats and suffix must always be present (they may be null);
the other fields are optional and only written when set.

Construct entities with FrameEntity.from_dict(); it raises ValueError or TypeError
if the data does not match this structure.
"""
import re
from dataclasses import dataclass, fields
from typing import Any, Dict, Optional

from ._validation import check_keys, check_type, required

# Universal POS tags (https://universaldependencies.org/u/pos/)
UPOS_TAGS = frozenset({
    "ADJ", "ADP", "ADV", "AUX", "CCONJ", "DET", "INTJ", "NOUN", "NUM",
    "PART", "PRON", "PROPN", "PUNCT", "SCONJ", "SYM", "VERB", "X",
})

# Penn Treebank tags, as used for XPOS in UD English
XPOS_TAGS = frozenset({
    "CC", "CD", "DT", "EX", "FW", "IN", "JJ", "JJR", "JJS", "LS", "MD", "NN",
    "NNS", "NNP", "NNPS", "PDT", "POS", "PRP", "PRP$", "RB", "RBR", "RBS",
    "RP", "SYM", "TO", "UH", "VB", "VBD", "VBG", "VBN", "VBP", "VBZ", "WDT",
    "WP", "WP$", "WRB",
})

# Universal features allowed in "feats", with their allowed values
# (https://universaldependencies.org/u/feat/). Extend when new features are needed.
UD_FEATURES: Dict[str, frozenset] = {
    "Aspect":   frozenset({"Hab", "Imp", "Iter", "Perf", "Prog", "Prosp"}),
    "Case":     frozenset({"Acc", "Dat", "Gen", "Nom"}),
    "Degree":   frozenset({"Cmp", "Pos", "Sup"}),
    "Gender":   frozenset({"Fem", "Masc", "Neut"}),
    "Mood":     frozenset({"Imp", "Ind", "Sub"}),
    "Number":   frozenset({"Plur", "Sing"}),
    "Person":   frozenset({"1", "2", "3"}),
    "Poss":     frozenset({"Yes"}),
    "PronType": frozenset({"Art", "Dem", "Ind", "Int", "Neg", "Prs", "Rcp", "Rel", "Tot"}),
    "Reflex":   frozenset({"Yes"}),
    "Tense":    frozenset({"Fut", "Past", "Pres"}),
    "VerbForm": frozenset({"Fin", "Ger", "Inf", "Part"}),
}

# Universal dependency relations (https://universaldependencies.org/u/dep/).
# A deprel may add a lowercase subtype after a colon, e.g. "obl:arg" or "nsubj:xsubj".
UD_DEPRELS = frozenset({
    "acl", "advcl", "advmod", "amod", "appos", "aux", "case", "cc", "ccomp", "clf",
    "compound", "conj", "cop", "csubj", "dep", "det", "discourse", "dislocated", "expl",
    "fixed", "flat", "goeswith", "iobj", "list", "mark", "nmod", "nsubj", "nummod", "obj",
    "obl", "orphan", "parataxis", "punct", "reparandum", "root", "vocative", "xcomp",
})
DEPREL = re.compile(r"^([a-z]+)(?::[a-z]+)?$")

# Proto-roles a slot can carry: WordNet's thematic-role synsets for agent and patient
# (patient.n.01 is "a person who requires medical care")
SEMANTIC_ROLES = frozenset({"agentive_role.n.01", "affected_role.n.01"})

# Phrase-level categories a token can stand for
PHRASE_TYPES = frozenset({"ADJP", "NP", "PP", "S"})

SYNSET_NAME = re.compile(r"^.+\.[nvasr]\.\d{2}$")


@dataclass(frozen=True)
class FrameEntity:
    """One token of a frame, described with Universal Dependencies properties."""
    lemma:  Optional[str] = required()             # null for open slots (something, %s, ...)
    upos:   Optional[str] = required()             # UD universal POS; null for phrase slots (PP)
    xpos:   Optional[str] = required()             # Penn Treebank tag, null when the frame leaves it open
    feats:  Dict[str, str] = required()            # UD morphological features
    suffix: Optional[str] = required()             # inflectional suffix, e.g. "ing"
    deprel: Optional[str] = None                   # UD relation to its head ("nsubj", "obj"); "root" for the frame's verb
    phrase: Optional[str] = None                   # phrase category the slot stands for
    base_synset: Optional[str] = None              # WordNet noun synset for what kind of thing fills the slot
    modifier_synset: Optional[str] = None          # WordNet synset (any POS) further restricting the base
    semantic_role: Optional[str] = None            # proto-role: agentive_role.n.01 or affected_role.n.01
    head:   bool = False                           # the frame's own verb
    expletive: bool = False                        # dummy pronoun ("It is raining")

    def __post_init__(self):
        owner = "frame entity"
        for name in ("lemma", "upos", "xpos", "suffix", "deprel", "phrase",
                     "base_synset", "modifier_synset", "semantic_role"):
            check_type(owner, name, getattr(self, name), str, optional=True)
        check_type(owner, "feats", self.feats, dict)
        check_type(owner, "head", self.head, bool)
        check_type(owner, "expletive", self.expletive, bool)

        if self.upos is not None and self.upos not in UPOS_TAGS:
            raise ValueError(f"{owner}.upos: unknown UPOS tag {self.upos!r}")
        if self.xpos is not None and self.xpos not in XPOS_TAGS:
            raise ValueError(f"{owner}.xpos: unknown Penn Treebank tag {self.xpos!r}")
        if self.upos is None and self.phrase is None:
            raise ValueError(f"{owner}: needs a upos or a phrase")
        if self.phrase is not None and self.phrase not in PHRASE_TYPES:
            raise ValueError(f"{owner}.phrase: unknown phrase type {self.phrase!r}")
        for name in ("base_synset", "modifier_synset"):
            value = getattr(self, name)
            if value is not None and not SYNSET_NAME.match(value):
                raise ValueError(f"{owner}.{name}: {value!r} is not a synset name like 'entity.n.01'")
        if self.base_synset is not None and ".n." not in self.base_synset:
            raise ValueError(f"{owner}.base_synset: must be a noun synset, got {self.base_synset!r}")
        if self.semantic_role is not None and self.semantic_role not in SEMANTIC_ROLES:
            raise ValueError(f"{owner}.semantic_role: must be one of {sorted(SEMANTIC_ROLES)}, "
                             f"got {self.semantic_role!r}")
        if self.deprel is not None:
            match = DEPREL.match(self.deprel)
            if not match or match.group(1) not in UD_DEPRELS:
                raise ValueError(f"{owner}.deprel: unknown UD relation {self.deprel!r}")
            if (match.group(1) == "root") != self.head:
                raise ValueError(f"{owner}.deprel: 'root' is for the frame's head verb and only for it, "
                                 f"got {self.deprel!r} with head={self.head}")

        for feat, value in self.feats.items():
            if feat not in UD_FEATURES:
                raise ValueError(f"{owner}.feats: unknown UD feature {feat!r}")
            if not isinstance(value, str) or value not in UD_FEATURES[feat]:
                raise ValueError(f"{owner}.feats: invalid value {value!r} for {feat}")

        if self.head and self.upos != "VERB":
            raise ValueError(f"{owner}: the head must have upos VERB, got {self.upos!r}")
        if self.expletive and self.upos != "PRON":
            raise ValueError(f"{owner}: an expletive must have upos PRON, got {self.upos!r}")

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FrameEntity":
        check_keys("frame entity", data, cls)
        return cls(**data)

    def to_dict(self) -> Dict[str, Any]:
        """Required fields always; optional fields only when set, matching the JSON file."""
        out = {f.name: getattr(self, f.name) for f in fields(self) if f.metadata.get("required")}
        for f in fields(self):
            if not f.metadata.get("required") and getattr(self, f.name) != f.default:
                out[f.name] = getattr(self, f.name)
        return out
