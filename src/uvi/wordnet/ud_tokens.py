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


# Closed-class UPOS tags (https://universaldependencies.org/u/pos/): tokens with these are
# function words, written in frames as strings rather than frame entity references.
CLOSED_CLASS_UPOS = frozenset({"ADP", "AUX", "CCONJ", "DET", "NUM", "PART", "PRON", "SCONJ"})

# Infinitival "to" (PART/TO); "to" before anything else is the preposition in UD_TOKENS.
INFINITIVE_TO = ud("PART", "TO", lemma="to")

# Keys are lowercased frame tokens. Every open-class slot carries a base_synset for what fills
# it (and a modifier_synset where the slot names more than one concept), which makes it a
# frame entity with an id in corpora/frame_entities.json. Slots that stand for a kind of word
# or phrase use WordNet's grammatical synsets (verb.n.02, clause.n.01, ...). WordNet frames say
# nothing about proto-roles, so semantic_role is left unset.
#
# Function words (closed-class: ADP, AUX, PART, PRON, SCONJ, ...) have no synset; frames
# write them as plain strings.
UD_TOKENS: Dict[str, Dict[str, Any]] = {
    # argument slots
    "something":      ud("NOUN", "NN", phrase="NP", base_synset="entity.n.01"),
    "somebody":       ud("NOUN", "NN", phrase="NP", base_synset="agent.n.01"),
    "(body part)":    ud("NOUN", "NN", phrase="NP", base_synset="part.n.03",
                         modifier_synset="body.n.01"),
    "noun":           ud("NOUN", "NN", phrase="NP", base_synset="noun.n.01"),
    "adjective":      ud("ADJ", "JJ", {"Degree": "Pos"}, phrase="ADJP", base_synset="adjective.n.01"),
    "pp":             ud(None, phrase="PP", base_synset="prepositional_phrase.n.01"),
    "clause":         ud("VERB", feats={"VerbForm": "Fin"}, phrase="S", base_synset="clause.n.01"),
    # the frame's own verb (%s is filled with the lemma)
    "%s":             ud("VERB", feats={"VerbForm": "Fin"}, base_synset="verb.n.02", head=True),
    "%sing":          ud("VERB", "VBG", {"VerbForm": "Part", "Tense": "Pres", "Aspect": "Prog"},
                         suffix="ing", base_synset="present_participle.n.01", head=True),
    # other verb slots
    "v-ing":          ud("VERB", "VBG", {"VerbForm": "Ger"}, suffix="ing", base_synset="gerund.n.01"),
    "verb-ing":       ud("VERB", "VBG", {"VerbForm": "Ger"}, suffix="ing", base_synset="gerund.n.01"),
    "infinitive":     ud("VERB", "VB", {"VerbForm": "Inf"}, base_synset="infinitive.n.01"),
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
