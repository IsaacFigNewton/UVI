from typing import List, Optional
from ..enums.IndexEnums import *

class Reference:
    corpus:       CorpusEnum
    """
    building id for frame corpora:
        concatenate frame class with frame subclass
            frame class:
                name of file in PropBank
                VNCLASS ID in VerbNet
                frame name in FrameNet
            frame subclass:    
                predicate lemma in PropBank
                VNSUBCLASS ID in VerbNet
                none in FrameNet
    for wordnet:
        just use synset name
    """
    id:     str


class FE_Sequence:
    """
    A list of lists of WordNet synset names associated with the syntax of valid frame productions 
    
    For example, take corpora\\verbnet\\withdraw-82.xml, subclass "withdraw-82-1", frame 1
    Note that the frame's DESCRIPTION lists "NP V" as the primary syntax with values:
        <NP value="Agent">
        <SYNRESTRS/>
        </NP>
        <VERB/>
    Further noting that frame predicates are always verbs,
        we would write the initial FE sequence as ["Agent", "X"]
        and after getting the first Wordnet synset for "Agent",
        this simplifies to ["agent.n.01", "X"]
    Similarly, frame 2 has FE sequence ["agent.n.01", "X", "of", "source.n.01"]
        (we leave "of" as-is, since prepositions, determiners, and other closed-class words
        don't have synsets in WordNet)
    """
    valid_fe_sequences: List[List[str]]


class Frame:
    # multiple corpora can have an entry for the same frame/predicate
    # for an example, see corpora\propbank\frames\absorb.xml and corpora\verbnet\absorb-39.8.xml
    sources:            List[Reference]
    # refers to list of lists of WordNet synset names associated with frame entities
    #   the frame's predicate is also indicated using an X
    valid_fe_sequences: List[FE_Sequence]