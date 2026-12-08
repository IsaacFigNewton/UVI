"""
Extract frame entities and their labels from the VerbNet, FrameNet and PropBank corpora.

Each extractor yields one FrameEntityRecord per (frame, frame entity, label). The label is
prefixed with its corpus name, in the same "."-delimited form as corpus keys
("verbnet.Agent", "framenet.Cognizer", "propbank.pag"); split_label separates them again.

| Corpus   | frame               | fe                      | source: label                                        |
|----------|---------------------|-------------------------|------------------------------------------------------|
| VerbNet  | class / subclass ID | thematic role           | role: role name; selrestr: selectional restriction   |
| FrameNet | frame name          | frame element           | fe_name: FE name; semtype: FE semantic type          |
| PropBank | roleset ID          | numbered arg ("ARG0")   | function_tag: f attribute; vnrole: linked VN role    |

polarity is "-" for negated VerbNet restrictions (-animate), which say what the entity is not.
"""
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterator, Optional, Tuple, Union

import pandas as pd

from .constants import CORPUS_NAMES, DEFAULT_POLARITY

PathLike = Union[str, Path]

FN_NS = {"fn": "http://framenet.icsi.berkeley.edu"}


CORPORA = CORPUS_NAMES


@dataclass(frozen=True)
class FrameEntityRecord:
    frame: str
    fe: str
    source: str
    label: str          # "<corpus>.<label>", e.g. "verbnet.Agent"
    polarity: str = DEFAULT_POLARITY


def corpus_label(corpus: str, label: str) -> str:
    """'verbnet', 'Agent' -> 'verbnet.Agent'."""
    return f"{corpus}.{label or ''}"


def split_label(label: str) -> Tuple[Optional[str], str]:
    """'verbnet.Agent' -> ('verbnet', 'Agent'); a label without a corpus prefix -> (None, label)."""
    corpus, sep, rest = label.partition(".")
    if sep and corpus in CORPORA:
        return corpus, rest
    return None, label


def _record(corpus, frame, fe, source, label, polarity=DEFAULT_POLARITY) -> FrameEntityRecord:
    return FrameEntityRecord(frame, fe, source, corpus_label(corpus, label), polarity or DEFAULT_POLARITY)


def verbnet_records(verbnet_dir: PathLike) -> Iterator[FrameEntityRecord]:
    """Roles and selectional restrictions from VerbNet class files (e.g. corpora/verbnet)."""
    # Subclasses are walked separately so each role is attributed to the (sub)class that declares it.
    def walk(cls):
        class_id = cls.get("ID")
        for role in cls.findall("THEMROLES/THEMROLE"):
            name = role.get("type")
            yield _record("verbnet", class_id, name, "role", name)
            for restr in role.iter("SELRESTR"):
                yield _record("verbnet", class_id, name, "selrestr", restr.get("type"), restr.get("Value"))
        for np in cls.findall("FRAMES/FRAME/SYNTAX/NP"):
            for restr in np.iter("SELRESTR"):
                yield _record("verbnet", class_id, np.get("value"), "selrestr",
                              restr.get("type"), restr.get("Value"))
        for sub in cls.findall("SUBCLASSES/VNSUBCLASS"):
            yield from walk(sub)

    for path in sorted(Path(verbnet_dir).glob("*.xml")):
        yield from walk(ET.parse(path).getroot())


def framenet_records(framenet_frame_dir: PathLike) -> Iterator[FrameEntityRecord]:
    """Frame elements and their semantic types from FrameNet frame files (e.g. corpora/framenet/frame)."""
    for path in sorted(Path(framenet_frame_dir).glob("*.xml")):
        frame = ET.parse(path).getroot()
        for fe in frame.findall("fn:FE", FN_NS):
            name = fe.get("name")
            yield _record("framenet", frame.get("name"), name, "fe_name", name)
            for sem_type in fe.findall("fn:semType", FN_NS):
                yield _record("framenet", frame.get("name"), name, "semtype", sem_type.get("name"))


def propbank_records(propbank_frames_dir: PathLike) -> Iterator[FrameEntityRecord]:
    """Function tags and linked VerbNet roles from PropBank frame files (e.g. corpora/propbank/frames)."""
    for path in sorted(Path(propbank_frames_dir).glob("*.xml")):
        for roleset in ET.parse(path).getroot().iter("roleset"):
            for role in roleset.findall("roles/role"):
                arg = "ARG" + role.get("n", "").upper()
                if role.get("f"):
                    yield _record("propbank", roleset.get("id"), arg, "function_tag", role.get("f").lower())
                for vnrole in role.findall("vnrole"):
                    yield _record("propbank", roleset.get("id"), arg, "vnrole", vnrole.get("vntheta"))


def extract_records(corpora_dir: PathLike) -> pd.DataFrame:
    """All frame entity records from corpora_dir/{verbnet, framenet/frame, propbank/frames}."""
    corpora_dir = Path(corpora_dir)
    records = [
        *verbnet_records(corpora_dir / "verbnet"),
        *framenet_records(corpora_dir / "framenet" / "frame"),
        *propbank_records(corpora_dir / "propbank" / "frames"),
    ]
    columns = list(FrameEntityRecord.__dataclass_fields__)
    return pd.DataFrame([asdict(r) for r in records], columns=columns)
