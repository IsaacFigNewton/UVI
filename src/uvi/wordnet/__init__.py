"""Standardization of WordNet verb frames into UD-annotated frames."""
from .ud_tokens import CLOSED_CLASS_UPOS, INFINITIVE_TO, UD_TOKENS, ud
from .verb_frames import (
    as_frame_token,
    build_verb_frames,
    expand_alternatives,
    frame_to_ud,
    tokenize_frame,
    write_verb_frames,
)

__all__ = [
    "CLOSED_CLASS_UPOS", "INFINITIVE_TO", "UD_TOKENS", "ud",
    "as_frame_token", "build_verb_frames", "expand_alternatives", "frame_to_ud", "tokenize_frame", "write_verb_frames",
]
