"""
Structure of entries in corpora/wordnet_verb_frames.json.

Each entry is one WordNet verb frame (e.g. "Somebody %s something") written as a
sequence of Universal Dependencies-style tokens:

    {
      "corpus_keys": {"wordnet": 8},
      "frame": [
        {"lemma": null, "upos": "NOUN", "xpos": "NN", "feats": {"Number": "Sing"},
         "suffix": null, "phrase": "NP", "synset": "agent.n.01"},
        {"lemma": null, "upos": "VERB", "xpos": null, "feats": {"VerbForm": "Fin"},
         "suffix": null, "head": true},
        ...
      ]
    }

Frames whose WordNet string contains a slash ("Adjective/Noun") are split into
several entries that share the same corpus_keys.wordnet index.

Construct entries with WordNetVerbFrame.from_dict(); it raises ValueError or
TypeError if the data does not match this structure.
"""
import re
from dataclasses import dataclass, field, fields
from typing import Any, Dict, List, Optional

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
    "PronType": frozenset({"Art", "Dem", "Ind", "Int", "Neg", "Prs", "Rel", "Tot"}),
    "Tense":    frozenset({"Fut", "Past", "Pres"}),
    "VerbForm": frozenset({"Fin", "Ger", "Inf", "Part"}),
}

# Phrase-level categories a token can stand for
PHRASE_TYPES = frozenset({"ADJP", "NP", "PP", "S"})

SYNSET_NAME = re.compile(r"^.+\.[nvasr]\.\d{2}$")


def _check_type(owner: str, name: str, value: Any, expected: type, optional: bool = False) -> None:
    if value is None and optional:
        return
    # bool is a subclass of int; don't let True pass as an index
    if not isinstance(value, expected) or (expected is int and isinstance(value, bool)):
        raise TypeError(f"{owner}.{name}: expected {expected.__name__}"
                        f"{' or null' if optional else ''}, got {value!r}")


def _check_keys(owner: str, data: Any, cls: type) -> None:
    if not isinstance(data, dict):
        raise TypeError(f"{owner}: expected an object, got {data!r}")
    allowed = {f.name for f in fields(cls)}
    unknown = set(data) - allowed
    if unknown:
        raise ValueError(f"{owner}: unknown keys {sorted(unknown)}")
    missing = {f.name for f in fields(cls) if f.metadata.get("required")} - set(data)
    if missing:
        raise ValueError(f"{owner}: missing keys {sorted(missing)}")


def _required(**kwargs):
    return field(metadata={"required": True}, **kwargs)


@dataclass(frozen=True)
class CorpusKeys:
    """Where the frame comes from in each source corpus."""
    wordnet: int = _required()  # index into nltk's VERB_FRAME_STRINGS (1-based)

    def __post_init__(self):
        _check_type("corpus_keys", "wordnet", self.wordnet, int)
        if self.wordnet < 1:
            raise ValueError(f"corpus_keys.wordnet: must be >= 1, got {self.wordnet}")

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CorpusKeys":
        _check_keys("corpus_keys", data, cls)
        return cls(**data)


@dataclass(frozen=True)
class FrameElement:
    """One token of a verb frame, described with Universal Dependencies properties."""
    lemma:  Optional[str] = _required()            # null for open slots (something, %s, ...)
    upos:   Optional[str] = _required()            # UD universal POS; null for phrase slots (PP)
    xpos:   Optional[str] = _required()            # Penn Treebank tag, null when the frame leaves it open
    feats:  Dict[str, str] = _required()           # UD morphological features
    suffix: Optional[str] = _required()            # inflectional suffix, e.g. "ing"
    phrase: Optional[str] = None                   # phrase category the slot stands for
    synset: Optional[str] = None                   # WordNet synset restricting an argument slot
    head:   bool = False                           # the frame's own verb
    expletive: bool = False                        # dummy pronoun ("It is raining")

    def __post_init__(self):
        owner = "frame element"
        for name in ("lemma", "upos", "xpos", "suffix", "phrase", "synset"):
            _check_type(owner, name, getattr(self, name), str, optional=True)
        _check_type(owner, "feats", self.feats, dict)
        _check_type(owner, "head", self.head, bool)
        _check_type(owner, "expletive", self.expletive, bool)

        if self.upos is not None and self.upos not in UPOS_TAGS:
            raise ValueError(f"{owner}.upos: unknown UPOS tag {self.upos!r}")
        if self.xpos is not None and self.xpos not in XPOS_TAGS:
            raise ValueError(f"{owner}.xpos: unknown Penn Treebank tag {self.xpos!r}")
        if self.upos is None and self.phrase is None:
            raise ValueError(f"{owner}: needs a upos or a phrase")
        if self.phrase is not None and self.phrase not in PHRASE_TYPES:
            raise ValueError(f"{owner}.phrase: unknown phrase type {self.phrase!r}")
        if self.synset is not None and not SYNSET_NAME.match(self.synset):
            raise ValueError(f"{owner}.synset: {self.synset!r} is not a synset name like 'entity.n.01'")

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
    def from_dict(cls, data: Dict[str, Any]) -> "FrameElement":
        _check_keys("frame element", data, cls)
        return cls(**data)


@dataclass(frozen=True)
class WordNetVerbFrame:
    """One entry of corpora/wordnet_verb_frames.json."""
    corpus_keys: CorpusKeys = _required()
    frame:       List[FrameElement] = _required()

    def __post_init__(self):
        _check_type("entry", "corpus_keys", self.corpus_keys, CorpusKeys)
        _check_type("entry", "frame", self.frame, list)
        if not self.frame:
            raise ValueError("entry.frame: must not be empty")
        for element in self.frame:
            _check_type("entry", "frame[]", element, FrameElement)
        heads = sum(element.head for element in self.frame)
        if heads != 1:
            raise ValueError(f"entry.frame: must have exactly one head verb, found {heads}")

    @property
    def head_index(self) -> int:
        return next(i for i, element in enumerate(self.frame) if element.head)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WordNetVerbFrame":
        _check_keys("entry", data, cls)
        frame = data["frame"]
        _check_type("entry", "frame", frame, list)
        elements = []
        for i, element in enumerate(frame):
            try:
                elements.append(FrameElement.from_dict(element))
            except (TypeError, ValueError) as exc:
                raise type(exc)(f"frame[{i}]: {exc}") from exc
        return cls(corpus_keys=CorpusKeys.from_dict(data["corpus_keys"]), frame=elements)

    def to_dict(self) -> Dict[str, Any]:
        def element_dict(element: FrameElement) -> Dict[str, Any]:
            out = {f.name: getattr(element, f.name) for f in fields(element)
                   if f.metadata.get("required")}
            # optional keys are only written when set, matching the JSON file
            for f in fields(element):
                if not f.metadata.get("required") and getattr(element, f.name) != f.default:
                    out[f.name] = getattr(element, f.name)
            return out
        return {
            "corpus_keys": {"wordnet": self.corpus_keys.wordnet},
            "frame": [element_dict(element) for element in self.frame],
        }
