"""
Structure of entries in corpora/wordnet_verb_frames.json.

Each entry is one WordNet verb frame (e.g. "Somebody %s something") written as a
sequence of Universal Dependencies-style tokens:

    {
      "corpus_keys": {"wordnet": "8"},
      "frame": [
        {"lemma": null, "upos": "NOUN", "xpos": "NN", "feats": {"Number": "Sing"},
         "suffix": null, "deprel": "nsubj", "phrase": "NP", "base_synset": "agent.n.01"},
        {"lemma": null, "upos": "VERB", "xpos": null, "feats": {"VerbForm": "Fin"},
         "suffix": null, "deprel": "root", "head": true},
        ...
      ]
    }

Frames whose WordNet string contains a slash ("Adjective/Noun") are split into
several entries that share the same corpus_keys.wordnet index.

corpus_keys says where a frame comes from in each corpus. Every key is a string;
subclasses and frame indices are appended with "." rather than stored in extra fields:

    wordnet    "8"                  verb frame number in nltk's VERB_FRAME_STRINGS
    verbnet    "give-13.1-1.2"      class or subclass ID, then "." and the frame's index in it
    propbank   "give.01.0"          roleset ID, then "." and an index within it
    framenet   "Giving.3"           frame name, then "." and an index within it

Each token is a FrameEntity (see FrameEntity.py). Construct entries with
WordNetVerbFrame.from_dict(); it raises ValueError or TypeError if the data
does not match this structure.
"""
import re
from dataclasses import dataclass, fields
from typing import Any, Dict, List, Optional

from ._validation import check_keys, check_type, required
from .FrameEntity import FrameEntity


# A key is one or more "."-separated parts with no whitespace and no empty parts
CORPUS_KEY = re.compile(r"^[^\s.]+(\.[^\s.]+)*$")
WORDNET_KEY = re.compile(r"^[1-9]\d*$")


@dataclass(frozen=True)
class CorpusKeys:
    """Where the frame comes from in each source corpus. At least one key must be set."""
    wordnet:  Optional[str] = None   # verb frame number in VERB_FRAME_STRINGS (1-based), e.g. "8"
    verbnet:  Optional[str] = None   # class/subclass ID + "." + frame index, e.g. "give-13.1-1.2"
    propbank: Optional[str] = None   # roleset ID + "." + index, e.g. "give.01.0"
    framenet: Optional[str] = None   # frame name + "." + index, e.g. "Giving.3"

    def __post_init__(self):
        values = {f.name: getattr(self, f.name) for f in fields(self)}
        for name, value in values.items():
            check_type("corpus_keys", name, value, str, optional=True)
            if value is not None and not CORPUS_KEY.match(value):
                raise ValueError(f"corpus_keys.{name}: {value!r} must be non-empty \".\"-separated parts "
                                 f"without whitespace")
        if self.wordnet is not None and not WORDNET_KEY.match(self.wordnet):
            raise ValueError(f"corpus_keys.wordnet: must be a frame number >= 1, got {self.wordnet!r}")
        if all(value is None for value in values.values()):
            raise ValueError("corpus_keys: at least one corpus key is required")

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CorpusKeys":
        check_keys("corpus_keys", data, cls)
        return cls(**data)

    def to_dict(self) -> Dict[str, str]:
        """Only the keys that are set."""
        return {f.name: getattr(self, f.name) for f in fields(self) if getattr(self, f.name) is not None}


@dataclass(frozen=True)
class WordNetVerbFrame:
    """One entry of corpora/wordnet_verb_frames.json."""
    corpus_keys: CorpusKeys = required()
    frame:       List[FrameEntity] = required()

    def __post_init__(self):
        check_type("entry", "corpus_keys", self.corpus_keys, CorpusKeys)
        check_type("entry", "frame", self.frame, list)
        if not self.frame:
            raise ValueError("entry.frame: must not be empty")
        for entity in self.frame:
            check_type("entry", "frame[]", entity, FrameEntity)
        heads = sum(entity.head for entity in self.frame)
        if heads != 1:
            raise ValueError(f"entry.frame: must have exactly one head verb, found {heads}")

    @property
    def head_index(self) -> int:
        return next(i for i, entity in enumerate(self.frame) if entity.head)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WordNetVerbFrame":
        check_keys("entry", data, cls)
        frame = data["frame"]
        check_type("entry", "frame", frame, list)
        entities = []
        for i, entity in enumerate(frame):
            try:
                entities.append(FrameEntity.from_dict(entity))
            except (TypeError, ValueError) as exc:
                raise type(exc)(f"frame[{i}]: {exc}") from exc
        return cls(corpus_keys=CorpusKeys.from_dict(data["corpus_keys"]), frame=entities)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "corpus_keys": self.corpus_keys.to_dict(),
            "frame": [entity.to_dict() for entity in self.frame],
        }
