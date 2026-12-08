"""
UD dependency relations for the tokens of a WordNet verb frame.

WordNet's verb frames are short templates, so relations follow from token order:

    Somebody  %s    somebody  something        nsubj root iobj obj
    Somebody  %s    something to   somebody    nsubj root obj  case obl
    Somebody  's    (body part) %s             nmod:poss case nsubj root
    It        %s    that CLAUSE                expl  root mark csubj
    Somebody  %s    somebody into V-ing something
                                               nsubj root obj  mark advcl obj

Rules, following UD English conventions:
- Before the verb: "It" is expl, "is" is aux, "'s" is case and makes the noun before it
  nmod:poss; the remaining argument is nsubj.
- After the verb: bare arguments are obj, or iobj + obj when there are two. A preposition is
  case and its noun obl; a second preposition ("out of") is fixed. A preposition before a
  gerund ("into V-ing") is mark and the gerund advcl, whose following argument is its obj.
- "to"/"that"/"whether" before a verb or clause are mark. An infinitive or gerund complement
  is xcomp ("try to leave", "start running"); a clause after "that" or "whether" is ccomp,
  or csubj when the subject is expletive "It" (extraposition: "It seems that ...").
- Predicative Adjective/Noun slots are xcomp; PP slots are obl.
"""
from typing import List, Optional, Sequence

ARGUMENTS = frozenset({"something", "somebody", "(body part)"})
PREDICATIVES = frozenset({"adjective", "noun"})
PREPOSITIONS = frozenset({"to", "on", "with", "of", "from", "into", "at", "for", "out"})
VERB_COMPLEMENTS = frozenset({"infinitive", "v-ing", "verb-ing"})
GERUNDS = frozenset({"v-ing", "verb-ing"})
COMPLEMENTIZERS = frozenset({"that", "whether"})
FRAME_VERBS = frozenset({"%s", "%sing"})


def assign_deprels(tokens: Sequence[str]) -> List[str]:
    """Dependency relation for each frame token (case-insensitive), e.g. ['nsubj', 'root', 'obj']."""
    keys = [token.lower() for token in tokens]
    n = len(keys)
    head = next(i for i, key in enumerate(keys) if key in FRAME_VERBS)
    rels: List[Optional[str]] = [None] * n
    rels[head] = "root"

    # Before the verb
    expletive_subject = False
    for i in range(head):
        key = keys[i]
        if key == "it":
            rels[i] = "expl"
            expletive_subject = True
        elif key == "is":
            rels[i] = "aux"
        elif key == "'s":
            rels[i] = "case"
            rels[i - 1] = "nmod:poss"
        elif key in ARGUMENTS:
            rels[i] = "nsubj"

    # After the verb. Bare arguments are collected per verb: the frame's verb,
    # then a gerund introduced by a preposition ("into V-ing something").
    bare_args: List[int] = []
    gerund_args: List[int] = []
    in_gerund = False
    i = head + 1
    while i < n:
        key = keys[i]
        nxt = keys[i + 1] if i + 1 < n else None
        if key == "to" and nxt == "infinitive":
            rels[i], rels[i + 1] = "mark", "xcomp"
            i += 2
        elif key in COMPLEMENTIZERS:
            rels[i] = "mark"
            if nxt is not None:
                rels[i + 1] = "csubj" if expletive_subject else "ccomp"
            i += 2
        elif key in PREPOSITIONS:
            start = i
            rels[i] = "case"
            i += 1
            while i < n and keys[i] in PREPOSITIONS:
                rels[i] = "fixed"
                i += 1
            if i < n and keys[i] in GERUNDS:
                rels[start], rels[i] = "mark", "advcl"
                in_gerund = True
            elif i < n:
                rels[i] = "obl"
            i += 1
        elif key == "pp":
            rels[i] = "obl"
            i += 1
        elif key in PREDICATIVES or key in VERB_COMPLEMENTS:
            rels[i] = "xcomp"
            i += 1
        elif key in ARGUMENTS:
            (gerund_args if in_gerund else bare_args).append(i)
            i += 1
        else:
            raise ValueError(f"no dependency rule for token {tokens[i]!r} in {list(tokens)}")

    if len(bare_args) == 2:
        rels[bare_args[0]], rels[bare_args[1]] = "iobj", "obj"
    elif len(bare_args) == 1:
        rels[bare_args[0]] = "obj"
    elif len(bare_args) > 2:
        raise ValueError(f"more than two bare objects in {list(tokens)}")
    for index in gerund_args:
        rels[index] = "obj"

    missing = [tokens[i] for i, rel in enumerate(rels) if rel is None]
    if missing:
        raise ValueError(f"no dependency relation for {missing} in {list(tokens)}")
    return rels
