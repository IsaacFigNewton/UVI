"""
Universal Dependencies descriptions of the words used in WordNet verb frame strings.

UD_TOKENS maps each lowercased frame token (e.g. "somebody", "%s", "infinitive")
to a UD-style token dict matching uvi.dataclasses.FrameEntity.FrameEntity.
"""
from typing import Any, Dict, Optional


def ud(upos: Optional[str], xpos: Optional[str] = None, feats: Optional[Dict[str, str]] = None,
       suffix: Optional[str] = None, lemma: Optional[str] = None, phrase: Optional[str] = None,
       **extra: Any) -> Dict[str, Any]:
    """
    One frame entity as a UD-style token: UPOS/XPOS tags, plus FEATS when given, plus extras.

    upos, xpos and phrase are always set (null if not given), since FrameEntity's
    defaults (NOUN, NN, NP) would otherwise fill them in.
    """
    token = {"lemma": lemma, "upos": upos, "xpos": xpos, "suffix": suffix, "phrase": phrase}
    if feats:
        token["feats"] = feats
    return {**token, **extra}


def _adp(word: str) -> Dict[str, Any]:
    return ud("ADP", "IN", lemma=word)


# Infinitival "to" (PART/TO); "to" before anything else is the preposition in UD_TOKENS.
INFINITIVE_TO = ud("PART", "TO", lemma="to")

# Keys are lowercased frame tokens. Argument slots carry a base_synset for what fills them
# (and a modifier_synset where the slot names more than one concept). WordNet frames say
# nothing about proto-roles, so semantic_role is left unset.
UD_TOKENS: Dict[str, Dict[str, Any]] = {
    # argument slots
    "something":      ud("NOUN", "NN", phrase="NP", base_synset="entity.n.01"),
    "somebody":       ud("NOUN", "NN", phrase="NP", base_synset="agent.n.01"),
    "(body part)":    ud("NOUN", "NN", phrase="NP", base_synset="part.n.03",
                         modifier_synset="body.n.01"),
    "noun":           ud("NOUN", "NN", phrase="NP"),
    "adjective":      ud("ADJ", "JJ", {"Degree": "Pos"}, phrase="ADJP"),
    "pp":             ud(None, phrase="PP"),
    "clause":         ud("VERB", feats={"VerbForm": "Fin"}, phrase="S"),
    # the frame's own verb (%s is filled with the lemma)
    "%s":             ud("VERB", feats={"VerbForm": "Fin"}, head=True),
    "%sing":          ud("VERB", "VBG", {"VerbForm": "Part", "Tense": "Pres", "Aspect": "Prog"},
                         suffix="ing", head=True),
    # other verb slots
    "v-ing":          ud("VERB", "VBG", {"VerbForm": "Ger"}, suffix="ing"),
    "verb-ing":       ud("VERB", "VBG", {"VerbForm": "Ger"}, suffix="ing"),
    "infinitive":     ud("VERB", "VB", {"VerbForm": "Inf"}),
    # function words
    "it":             ud("PRON", "PRP", {"Case": "Nom", "Gender": "Neut", "Number": "Sing",
                                         "Person": "3", "PronType": "Prs"}, lemma="it", expletive=True),
    "is":             ud("AUX", "VBZ", {"Mood": "Ind", "Number": "Sing", "Person": "3",
                                        "Tense": "Pres", "VerbForm": "Fin"}, lemma="be"),
    "'s":             ud("PART", "POS", lemma="'s"),
    "that":           ud("SCONJ", "IN", lemma="that"),
    "whether":        ud("SCONJ", "IN", lemma="whether"),
    "to":             _adp("to"),
    **{p: _adp(p) for p in ("on", "with", "of", "from", "into", "at", "for", "out")},
}
