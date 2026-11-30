"""
UnifiedIndexLoader - Centralized access to unified corpus index.

This module provides a unified interface for accessing frame and synset data
from the unified_index.json file, eliminating the need for direct access to
individual corpus data files (except WordNet for synset details).
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass
from .enums.IndexEnums import CorpusEnum


@dataclass
class Reference:
    """Reference to a corpus source for a frame."""
    corpus: str
    id: str

    @classmethod
    def from_dict(cls, data: Dict[str, str]) -> 'Reference':
        """Create Reference from dictionary."""
        return cls(corpus=data['corpus'], id=data['id'])

    def to_dict(self) -> Dict[str, str]:
        """Convert to dictionary."""
        return {'corpus': self.corpus, 'id': self.id}


@dataclass
class Frame:
    """Frame structure following CorpusIndices.py."""
    sources: List[Reference]
    valid_fe_sequences: List[List[str]]

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Frame':
        """Create Frame from dictionary."""
        sources = [Reference.from_dict(s) for s in data.get('sources', [])]
        sequences = data.get('valid_fe_sequences', [])
        return cls(sources=sources, valid_fe_sequences=sequences)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'sources': [s.to_dict() for s in self.sources],
            'valid_fe_sequences': self.valid_fe_sequences
        }

    def has_corpus(self, corpus: str) -> bool:
        """Check if frame has a source from the given corpus."""
        return any(src.corpus == corpus for src in self.sources)

    def get_corpus_ids(self, corpus: str) -> List[str]:
        """Get all IDs for a specific corpus."""
        return [src.id for src in self.sources if src.corpus == corpus]


class UnifiedIndexLoader:
    """
    Centralized loader for unified corpus index.

    Provides efficient access to frame and synset data from unified_index.json,
    eliminating need for direct corpus data access except WordNet synsets.
    """

    def __init__(self, corpora_path: str):
        """
        Initialize UnifiedIndexLoader.

        Args:
            corpora_path: Path to corpora directory containing unified_index.json
        """
        self.corpora_path = Path(corpora_path)
        self.unified_index_path = self.corpora_path / 'unified_index.json'

        self.frames: Dict[str, Frame] = {}
        self.metadata: Dict[str, Any] = {}
        self.statistics: Dict[str, Any] = {}
        self.word_to_synset: Dict[str, List[str]] = {}

        # Reverse indexes for fast lookup
        self._corpus_to_frames: Dict[str, Set[str]] = {}
        self._synset_to_frames: Dict[str, Set[str]] = {}

        self._loaded = False

    def load(self) -> bool:
        """
        Load unified index from file.

        Returns:
            bool: True if loaded successfully, False otherwise
        """
        if self._loaded:
            return True

        if not self.unified_index_path.exists():
            return False

        try:
            with open(self.unified_index_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Load frames
            frames_data = data.get('frames', {})
            for frame_id, frame_dict in frames_data.items():
                self.frames[frame_id] = Frame.from_dict(frame_dict)

            # Load metadata and statistics
            self.metadata = data.get('metadata', {})
            self.statistics = data.get('statistics', {})

            # Build reverse indexes
            self._build_reverse_indexes()

            self._loaded = True
            return True

        except Exception as e:
            print(f"Error loading unified index: {e}")
            return False

    def _build_reverse_indexes(self):
        """Build reverse indexes for efficient lookup."""
        for frame_id, frame in self.frames.items():
            # Index by corpus
            for source in frame.sources:
                corpus = source.corpus
                if corpus not in self._corpus_to_frames:
                    self._corpus_to_frames[corpus] = set()
                self._corpus_to_frames[corpus].add(frame_id)

            # Index by synset
            for sequence in frame.valid_fe_sequences:
                for element in sequence:
                    # Check if element is a synset (contains dots and not 'X')
                    if '.' in element and element != 'X':
                        if element not in self._synset_to_frames:
                            self._synset_to_frames[element] = set()
                        self._synset_to_frames[element].add(frame_id)

    def is_loaded(self) -> bool:
        """Check if unified index is loaded."""
        return self._loaded

    def get_frame(self, frame_id: str) -> Optional[Frame]:
        """
        Get frame by ID.

        Args:
            frame_id: Frame identifier

        Returns:
            Frame object or None if not found
        """
        return self.frames.get(frame_id)

    def get_frames_by_corpus(self, corpus: str) -> Dict[str, Frame]:
        """
        Get all frames from a specific corpus.

        Args:
            corpus: Corpus name (e.g., 'VERBNET', 'FRAMENET', 'PROPBANK')

        Returns:
            Dictionary of frame_id -> Frame
        """
        frame_ids = self._corpus_to_frames.get(corpus, set())
        return {fid: self.frames[fid] for fid in frame_ids if fid in self.frames}

    def get_frames_by_synset(self, synset: str) -> Dict[str, Frame]:
        """
        Get all frames that use a specific synset.

        Args:
            synset: Synset name (e.g., 'agent.n.01')

        Returns:
            Dictionary of frame_id -> Frame
        """
        frame_ids = self._synset_to_frames.get(synset, set())
        return {fid: self.frames[fid] for fid in frame_ids if fid in self.frames}

    def search_frames_by_corpus_id(self, corpus: str, corpus_id: str) -> List[Frame]:
        """
        Search for frames by corpus and corpus-specific ID.

        Args:
            corpus: Corpus name
            corpus_id: Corpus-specific identifier

        Returns:
            List of matching frames
        """
        matches = []
        for frame in self.frames.values():
            for source in frame.sources:
                if source.corpus == corpus and source.id == corpus_id:
                    matches.append(frame)
                    break
        return matches

    def search_frames_by_sequence_pattern(self, pattern: List[str]) -> Dict[str, Frame]:
        """
        Search for frames with FE sequences matching a pattern.

        Args:
            pattern: Pattern to match (can include wildcards as None)

        Returns:
            Dictionary of matching frame_id -> Frame
        """
        matches = {}
        pattern_len = len(pattern)

        for frame_id, frame in self.frames.items():
            for sequence in frame.valid_fe_sequences:
                if len(sequence) == pattern_len:
                    if self._sequence_matches_pattern(sequence, pattern):
                        matches[frame_id] = frame
                        break

        return matches

    def _sequence_matches_pattern(self, sequence: List[str], pattern: List[str]) -> bool:
        """Check if a sequence matches a pattern (with None as wildcard)."""
        if len(sequence) != len(pattern):
            return False

        for seq_elem, pat_elem in zip(sequence, pattern):
            if pat_elem is not None and seq_elem != pat_elem:
                return False

        return True

    def get_all_synsets_in_frames(self) -> Set[str]:
        """
        Get all unique synsets used in frame sequences.

        Returns:
            Set of synset names
        """
        return set(self._synset_to_frames.keys())

    def get_corpus_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about the unified index.

        Returns:
            Dictionary with statistics
        """
        stats = {
            'total_frames': len(self.frames),
            'frames_by_corpus': {},
            'unique_synsets': len(self._synset_to_frames),
            'total_sequences': sum(len(f.valid_fe_sequences) for f in self.frames.values()),
        }

        # Count frames by corpus
        for corpus, frame_ids in self._corpus_to_frames.items():
            stats['frames_by_corpus'][corpus] = len(frame_ids)

        # Add loaded statistics if available
        if self.statistics:
            stats['loaded_statistics'] = self.statistics

        return stats

    def get_metadata(self) -> Dict[str, Any]:
        """Get metadata about the unified index."""
        return self.metadata.copy()

    def get_all_frames(self) -> Dict[str, Frame]:
        """Get all frames."""
        return self.frames.copy()

    def get_frame_ids(self) -> List[str]:
        """Get list of all frame IDs."""
        return list(self.frames.keys())

    def get_corpus_coverage(self) -> Dict[str, Any]:
        """
        Get coverage information about which corpora are represented.

        Returns:
            Dictionary with corpus coverage info
        """
        coverage = {}

        for corpus in [CorpusEnum.VN.value, CorpusEnum.FN.value, CorpusEnum.PB.value]:
            frames = self.get_frames_by_corpus(corpus)
            coverage[corpus] = {
                'frame_count': len(frames),
                'has_coverage': len(frames) > 0,
                'unique_ids': len(set(
                    source.id for frame in frames.values() for source in frame.sources
                    if source.corpus == corpus
                ))
            }

        return coverage

    def find_aligned_frames(self) -> Dict[str, List[str]]:
        """
        Find frames that have multiple corpus sources (aligned frames).

        Returns:
            Dictionary mapping frame_id to list of corpus names
        """
        aligned = {}

        for frame_id, frame in self.frames.items():
            if len(frame.sources) > 1:
                aligned[frame_id] = [src.corpus for src in frame.sources]

        return aligned

    def __repr__(self) -> str:
        """String representation."""
        status = "loaded" if self._loaded else "not loaded"
        frame_count = len(self.frames) if self._loaded else 0
        return f"UnifiedIndexLoader(status={status}, frames={frame_count})"
