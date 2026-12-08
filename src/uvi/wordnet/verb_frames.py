"""
Standardize NLTK's WordNet verb frame strings into UD-annotated frames.

    "Somebody %s something to somebody"
        -> WordNetVerbFrame(corpus_keys=CorpusKeys(wordnet="15"),
                            frame=[FrameEntityRef("agent.n.01", "nsubj"),
                                   FrameEntityRef("verb.n.02", "root", head=True),
                                   FrameEntityRef("entity.n.01", "obj"),
                                   "to",
                                   FrameEntityRef("agent.n.01", "obl")])

frame_to_ud() gives every token in full; build_verb_frames() writes open-class tokens (all
of which have a FrameEntity id) as references to corpora/frame_entities.json and
closed-class words as plain strings.

build_verb_frames() converts every frame in nltk's VERB_FRAME_STRINGS;
write_verb_frames() saves them as corpora/wordnet_verb_frames.json.
"""
import itertools
import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Union

from ..dataclasses.FrameEntity import FrameEntity
from ..dataclasses.WordNetVerbFrame import WordNetVerbFrame
from .deprels import assign_deprels
from .ud_tokens import CLOSED_CLASS_UPOS, INFINITIVE_TO, UD_TOKENS

# "(body part)" stays one token; the possessive 's splits off as in UD English.
_TOKEN = re.compile(r"\(body part\)|'s|[^\s']+")


def tokenize_frame(frame: str) -> List[str]:
    """Split a frame string into the tokens UD_TOKENS is keyed on (case kept)."""
    return _TOKEN.findall(frame)


def expand_alternatives(frame: str) -> List[str]:
    """Split slash tokens into separate frames: 'X %s A/B' -> ['X %s A', 'X %s B']."""
    options = [tok.split("/") for tok in frame.split(" ")]
    return [" ".join(combo) for combo in itertools.product(*options)]


def frame_to_ud(frame: str) -> List[Dict[str, Any]]:
    """UD token dicts, with deprel, for a frame string without slashes. Raises KeyError on unknown tokens."""
    tokens = tokenize_frame(frame)
    entities = []
    for i, (tok, deprel) in enumerate(zip(tokens, assign_deprels(tokens))):
        nxt = tokens[i + 1].lower() if i + 1 < len(tokens) else None
        if tok.lower() == "to" and nxt == "infinitive":
            entity = dict(INFINITIVE_TO)
        else:
            entity = dict(UD_TOKENS[tok.lower()])
            if "feats" in entity:
                entity["feats"] = dict(entity["feats"])
        entity["deprel"] = deprel
        entity_id = FrameEntity.make_id(entity.get("base_synset"), entity.get("modifier_synset"))
        if entity_id is not None:
            entity["id"] = entity_id
        entities.append(entity)
    return entities


def as_frame_token(token: str, entity: Dict[str, Any]) -> Union[Dict[str, Any], str]:
    """
    How a token is written in a frame: a token with an id becomes a reference (its id, its
    deprel in this frame and, for the frame's verb, head); a closed-class word becomes the
    word itself, lowercased. Raises ValueError for an open-class token without an id.
    """
    if "id" in entity:
        ref = {key: entity[key] for key in ("id", "deprel") if entity.get(key) is not None}
        if entity.get("head"):
            ref["head"] = True
        return ref
    if entity.get("upos") in CLOSED_CLASS_UPOS:
        return token.lower()
    raise ValueError(f"token {token!r} is neither closed-class nor a frame entity with a synset")


def build_verb_frames(frame_strings: Optional[Sequence[Optional[str]]] = None) -> List[WordNetVerbFrame]:
    """
    Standardize WordNet verb frames, one entry per slash alternative.

    frame_strings defaults to nltk's VERB_FRAME_STRINGS, where index 0 is None and
    the index of each string is its WordNet frame ID.
    """
    if frame_strings is None:
        from nltk.corpus.reader.wordnet import VERB_FRAME_STRINGS
        frame_strings = VERB_FRAME_STRINGS

    frames = []
    for frame_id, frame in enumerate(frame_strings):
        if frame is None:
            continue
        for variant in expand_alternatives(frame):
            frames.append(WordNetVerbFrame.from_dict(
                {"corpus_keys": {"wordnet": str(frame_id)},
                 "frame": [as_frame_token(token, entity)
                           for token, entity in zip(tokenize_frame(variant), frame_to_ud(variant))]}
            ))
    return frames


def write_verb_frames(path: Union[str, Path], frames: Optional[Iterable[WordNetVerbFrame]] = None) -> None:
    """Write frames (default: build_verb_frames()) to a JSON file."""
    if frames is None:
        frames = build_verb_frames()
    with open(path, "w", encoding="utf-8") as f:
        json.dump([frame.to_dict() for frame in frames], f, indent=2)
