"""
One token of a frame, described with Universal Dependencies properties and WordNet synsets.

    {"id": "agent.n.01", "deprel": "nsubj", "base_synset": "agent.n.01"}   # a NOUN/NN slot for an NP
    {"lemma": "to", "upos": "ADP", "xpos": "IN", "phrase": null, "deprel": "case"}

Entities collected from other corpora also list the labels they come from and whether
those labels describe what the entity is ("+") or is not ("-"):

    {..., "base_synset": "agent.n.01", "corpus_labels": ["framenet.Cognizer", "verbnet.Agent"]}
    {..., "base_synset": "living_thing.n.01", "corpus_labels": ["verbnet.animate"], "polarity": "-"}

Every field is optional and only written when it differs from its default. The defaults
describe a typical argument slot: upos "NOUN", xpos "NN", phrase "NP" and polarity "+";
every other field defaults to null (or false). A token that is not such a slot writes
its own values, null included (e.g. "phrase": null for a single word). feats holds only features the source
states (e.g. the pronoun "it"), never assumed defaults.

Construct entities with FrameEntity.from_dict(); it raises ValueError or TypeError
if the data does not match this structure.
"""
import re
from dataclasses import dataclass, fields
from typing import Any, Dict, List, Optional

from ..frame_entities.constants import CORPUS_NAMES, ID_DELIMITER, FRAME_ENTITY_DEFAULTS as DEFAULTS
from ._validation import check_keys, check_type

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

# Label format: "<corpus>.<label>", e.g. "verbnet.Agent" (CORPUS_NAMES: frame_entities.constants)
CORPUS_LABEL = re.compile(rf"^(?:{'|'.join(CORPUS_NAMES)})\.[^\s.]+$")

# "+": the labels say what the entity is; "-": what it is not (negated VerbNet restrictions)
POLARITIES = frozenset({"+", "-"})


@dataclass(frozen=True)
class FrameEntity:
    """
    One token of a frame, described with Universal Dependencies properties.

    Defaults come from frame_entities.constants.FRAME_ENTITY_DEFAULTS.

    id is required exactly when the entity has a base or modifier synset, and must be
    make_id(base_synset, modifier_synset): "agent.n.01", "part.n.03+body.n.01".
    """
    id:     Optional[str] = DEFAULTS["id"]                  # base_synset + "+" + modifier_synset
    lemma:  Optional[str] = DEFAULTS["lemma"]               # unset for open slots (something, %s, ...)
    upos:   Optional[str] = DEFAULTS["upos"]                # UD universal POS; null for phrase slots (PP)
    xpos:   Optional[str] = DEFAULTS["xpos"]                # Penn Treebank tag; null when the frame leaves it open
    suffix: Optional[str] = DEFAULTS["suffix"]              # inflectional suffix, e.g. "ing"
    feats:  Optional[Dict[str, str]] = DEFAULTS["feats"]    # UD morphological features, only those the source states
    deprel: Optional[str] = DEFAULTS["deprel"]              # UD relation to its head ("nsubj", "obj"); "root" for the frame's verb
    phrase: Optional[str] = DEFAULTS["phrase"]              # phrase category the slot stands for; null for single words
    base_synset: Optional[str] = DEFAULTS["base_synset"]    # WordNet noun synset for what kind of thing fills the slot
    modifier_synset: Optional[str] = DEFAULTS["modifier_synset"]  # WordNet synset (any POS) further restricting the base
    semantic_role: Optional[str] = DEFAULTS["semantic_role"]      # proto-role: agentive_role.n.01 or affected_role.n.01
    corpus_labels: Optional[List[str]] = DEFAULTS["corpus_labels"]  # source labels, "<corpus>.<label>" ("framenet.Cognizer")
    polarity: str = DEFAULTS["polarity"]                    # "+" or "-": whether corpus_labels say what it is or is not
    head:   bool = DEFAULTS["head"]                         # the frame's own verb
    expletive: bool = DEFAULTS["expletive"]                 # dummy pronoun ("It is raining")

    def __post_init__(self):
        owner = "frame entity"
        for name in ("id", "lemma", "upos", "xpos", "suffix", "deprel", "phrase",
                     "base_synset", "modifier_synset", "semantic_role"):
            check_type(owner, name, getattr(self, name), str, optional=True)
        check_type(owner, "polarity", self.polarity, str)
        check_type(owner, "corpus_labels", self.corpus_labels, list, optional=True)
        check_type(owner, "feats", self.feats, dict, optional=True)
        check_type(owner, "head", self.head, bool)
        check_type(owner, "expletive", self.expletive, bool)

        if self.upos is not None and self.upos not in UPOS_TAGS:
            raise ValueError(f"{owner}.upos: unknown UPOS tag {self.upos!r}")
        if self.xpos is not None and self.xpos not in XPOS_TAGS:
            raise ValueError(f"{owner}.xpos: unknown Penn Treebank tag {self.xpos!r}")
        if self.phrase is not None and self.phrase not in PHRASE_TYPES:
            raise ValueError(f"{owner}.phrase: unknown phrase type {self.phrase!r}")
        for name in ("base_synset", "modifier_synset"):
            value = getattr(self, name)
            if value is not None and not SYNSET_NAME.match(value):
                raise ValueError(f"{owner}.{name}: {value!r} is not a synset name like 'entity.n.01'")
        expected_id = self.make_id(self.base_synset, self.modifier_synset)
        if self.id != expected_id:
            if expected_id is None:
                raise ValueError(f"{owner}.id: only entities with a base or modifier synset have an id, "
                                 f"got {self.id!r}")
            raise ValueError(f"{owner}.id: must be {expected_id!r} (base_synset{ID_DELIMITER}modifier_synset), "
                             f"got {self.id!r}")
        if self.base_synset is not None and ".n." not in self.base_synset:
            raise ValueError(f"{owner}.base_synset: must be a noun synset, got {self.base_synset!r}")
        if self.semantic_role is not None and self.semantic_role not in SEMANTIC_ROLES:
            raise ValueError(f"{owner}.semantic_role: must be one of {sorted(SEMANTIC_ROLES)}, "
                             f"got {self.semantic_role!r}")
        if self.polarity not in POLARITIES:
            raise ValueError(f"{owner}.polarity: must be '+' or '-', got {self.polarity!r}")
        if self.corpus_labels is not None:
            if not self.corpus_labels:
                raise ValueError(f"{owner}.corpus_labels: must not be empty")
            for label in self.corpus_labels:
                if not isinstance(label, str) or not CORPUS_LABEL.match(label):
                    raise ValueError(f"{owner}.corpus_labels: {label!r} is not a corpus label "
                                     f"like 'verbnet.Agent' (corpora: {', '.join(CORPUS_NAMES)})")
            if len(set(self.corpus_labels)) != len(self.corpus_labels):
                raise ValueError(f"{owner}.corpus_labels: duplicate labels")
        if self.deprel is not None:
            match = DEPREL.match(self.deprel)
            if not match or match.group(1) not in UD_DEPRELS:
                raise ValueError(f"{owner}.deprel: unknown UD relation {self.deprel!r}")
            if (match.group(1) == "root") != self.head:
                raise ValueError(f"{owner}.deprel: 'root' is for the frame's head verb and only for it, "
                                 f"got {self.deprel!r} with head={self.head}")

        for feat, value in (self.feats or {}).items():
            if feat not in UD_FEATURES:
                raise ValueError(f"{owner}.feats: unknown UD feature {feat!r}")
            if not isinstance(value, str) or value not in UD_FEATURES[feat]:
                raise ValueError(f"{owner}.feats: invalid value {value!r} for {feat}")

        if self.head and self.upos != "VERB":
            raise ValueError(f"{owner}: the head must have upos VERB, got {self.upos!r}")
        if self.expletive and self.upos != "PRON":
            raise ValueError(f"{owner}: an expletive must have upos PRON, got {self.upos!r}")

    @staticmethod
    def make_id(base_synset: Optional[str], modifier_synset: Optional[str]) -> Optional[str]:
        """'agent.n.01', 'part.n.03+body.n.01', '+pointed.a.01' (modifier only); None without synsets."""
        if modifier_synset is None:
            return base_synset
        return f"{base_synset or ''}{ID_DELIMITER}{modifier_synset}"

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FrameEntity":
        check_keys("frame entity", data, cls)
        return cls(**data)

    def to_dict(self) -> Dict[str, Any]:
        """Only the fields that differ from their defaults, matching the JSON file."""
        return {f.name: getattr(self, f.name) for f in fields(self) if getattr(self, f.name) != f.default}
