from enum import Enum

class CorpusEnum(Enum):
    FN= "FRAMENET"
    PB= "PROPBANK"
    WN= "WORDNET"
    VN= "VERBNET"

class PartOfSpeech(Enum):
    NN= "noun"
    VB= "verb"