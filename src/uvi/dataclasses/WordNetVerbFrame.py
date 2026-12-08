"""
Structure of entries in corpora/wordnet_verb_frames.json.

Each entry is one WordNet verb frame (e.g. "Somebody %s something to somebody") written as a
sequence of tokens, each either a frame entity reference or a closed-class word:

    {
      "corpus_keys": {"wordnet": "15"},
      "frame": [
        {"id": "agent.n.01", "deprel": "nsubj"},
        {"id": "verb.n.02", "deprel": "root", "head": true},
        {"id": "entity.n.01", "deprel": "obj"},
        "to",
        {"id": "agent.n.01", "deprel": "obl"}
      ]
    }

Open-class tokens (argument slots like somebody or (body part), the frame's verb, and
slots for a kind of word or phrase like Adjective, PP or CLAUSE) are FrameEntityRefs: the
id of their entry in corpora/frame_entities.json, which holds their UD properties, plus
the deprel they have in this frame and, for the frame's own verb, "head": true.
Closed-class words (prepositions, determiners, auxiliaries, pronouns like expletive "it",
complementizers) are plain strings: the word itself, e.g. "to", "it", "is", "'s".
resolve() turns references back into entities.

Frames whose WordNet string contains a slash ("Adjective/Noun") are split into
several entries that share the same corpus_keys.wordnet index.

corpus_keys says where a frame comes from in each corpus. Every key is a string;
subclasses and frame indices are appended with "." rather than stored in extra fields:

    wordnet    "8"                  verb frame number in nltk's VERB_FRAME_STRINGS
    verbnet    "give-13.1-1.2"      class or subclass ID, then "." and the frame's index in it
    propbank   "give.01.0"          roleset ID, then "." and an index within it
    framenet   "Giving.3"           frame name, then "." and an index within it

Construct entries with WordNetVerbFrame.from_dict(); it raises ValueError or TypeError if the
data does not match this structure, or, when given the ids in frame_entities.json, if a
reference names an id that is not there.
"""
import re
from dataclasses import dataclass, fields, replace
from typing import Any, Collection, Dict, List, Mapping, Optional, Union

from ._validation import check_keys, check_type, required
from .FrameEntity import DEPREL, UD_DEPRELS, FrameEntity


# A key is one or more "."-separated parts with no whitespace and no empty parts
CORPUS_KEY = re.compile(r"^[^\s.]+(\.[^\s.]+)*$")
WORDNET_KEY = re.compile(r"^[1-9]\d*$")
WHITESPACE = re.compile(r"\s")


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
class FrameEntityRef:
    """An open-class token: the id of its entry in frame_entities.json and its role in this frame."""
    id:     str = required()           # FrameEntity id, e.g. "agent.n.01", "verb.n.02", "part.n.03+body.n.01"
    deprel: Optional[str] = None       # UD relation to the verb in this frame ("nsubj", "obj"; "root" for the head)
    head:   bool = False               # the frame's own verb

    def __post_init__(self):
        owner = "frame entity reference"
        check_type(owner, "id", self.id, str)
        check_type(owner, "deprel", self.deprel, str, optional=True)
        check_type(owner, "head", self.head, bool)
        if not self.id:
            raise ValueError(f"{owner}.id: must not be empty")
        if self.deprel is not None:
            match = DEPREL.match(self.deprel)
            if not match or match.group(1) not in UD_DEPRELS:
                raise ValueError(f"{owner}.deprel: unknown UD relation {self.deprel!r}")
            if (match.group(1) == "root") != self.head:
                raise ValueError(f"{owner}.deprel: 'root' is for the frame's head verb and only for it, "
                                 f"got {self.deprel!r} with head={self.head}")

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FrameEntityRef":
        check_keys("frame entity reference", data, cls)
        return cls(**data)

    def to_dict(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {"id": self.id}
        if self.deprel is not None:
            out["deprel"] = self.deprel
        if self.head:
            out["head"] = True
        return out


# A closed-class word ("to", "it", "the") is written as itself.
FrameToken = Union[FrameEntityRef, str]


def check_word(word: str) -> str:
    """A closed-class word must be one non-empty token without whitespace."""
    if not word or WHITESPACE.search(word):
        raise ValueError(f"closed-class word: must be one non-empty word without whitespace, got {word!r}")
    return word


def token_from_dict(data: Any, entity_ids: Optional[Collection[str]] = None) -> FrameToken:
    """A string is a closed-class word; anything else must be a reference to frame_entities.json."""
    if isinstance(data, str):
        return check_word(data)
    ref = FrameEntityRef.from_dict(data)
    if entity_ids is not None and ref.id not in entity_ids:
        raise ValueError(f"frame entity reference.id: {ref.id!r} is not in frame_entities.json")
    return ref


@dataclass(frozen=True)
class WordNetVerbFrame:
    """One entry of corpora/wordnet_verb_frames.json."""
    corpus_keys: CorpusKeys = required()
    frame:       List[FrameToken] = required()

    def __post_init__(self):
        check_type("entry", "corpus_keys", self.corpus_keys, CorpusKeys)
        check_type("entry", "frame", self.frame, list)
        if not self.frame:
            raise ValueError("entry.frame: must not be empty")
        for token in self.frame:
            if isinstance(token, str):
                check_word(token)
            elif not isinstance(token, FrameEntityRef):
                raise TypeError(f"entry.frame[]: expected a FrameEntityRef or a closed-class word, "
                                f"got {token!r}")
        heads = sum(isinstance(token, FrameEntityRef) and token.head for token in self.frame)
        if heads != 1:
            raise ValueError(f"entry.frame: must have exactly one head verb, found {heads}")

    @property
    def head_index(self) -> int:
        return next(i for i, token in enumerate(self.frame) if isinstance(token, FrameEntityRef) and token.head)

    @property
    def entity_ids(self) -> List[str]:
        """The frame_entities.json ids this frame refers to, in frame order."""
        return [token.id for token in self.frame if isinstance(token, FrameEntityRef)]

    @property
    def words(self) -> List[str]:
        """The closed-class words of the frame, in frame order."""
        return [token for token in self.frame if isinstance(token, str)]

    def resolve(self, entities: Mapping[str, FrameEntity]) -> List[Union[FrameEntity, str]]:
        """
        The frame with every reference replaced by its entity, carrying this frame's deprel
        and head; closed-class words stay strings.
        """
        return [replace(entities[token.id], deprel=token.deprel, head=token.head)
                if isinstance(token, FrameEntityRef) else token
                for token in self.frame]

    @classmethod
    def from_dict(cls, data: Dict[str, Any],
                  entity_ids: Optional[Collection[str]] = None) -> "WordNetVerbFrame":
        """entity_ids: if given (the ids in frame_entities.json), every reference must name one of them."""
        check_keys("entry", data, cls)
        frame = data["frame"]
        check_type("entry", "frame", frame, list)
        tokens = []
        for i, token in enumerate(frame):
            try:
                tokens.append(token_from_dict(token, entity_ids))
            except (TypeError, ValueError) as exc:
                raise type(exc)(f"frame[{i}]: {exc}") from exc
        return cls(corpus_keys=CorpusKeys.from_dict(data["corpus_keys"]), frame=tokens)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "corpus_keys": self.corpus_keys.to_dict(),
            "frame": [token if isinstance(token, str) else token.to_dict() for token in self.frame],
        }
