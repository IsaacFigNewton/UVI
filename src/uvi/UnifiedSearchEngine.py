"""
Unified Search Engine.

Provides search capabilities using the unified index instead of individual
corpus data. Enables corpus-agnostic semantic search across frames and synsets.
"""

from typing import Dict, List, Optional, Any, Set, Tuple
from .UnifiedIndexLoader import UnifiedIndexLoader, Frame, Reference


class UnifiedSearchEngine:
    """
    Search engine for unified index.

    Provides semantic search across frames without depending on individual
    corpus data structures. Searches by synsets, frame patterns, and
    cross-corpus alignments.
    """

    def __init__(self, unified_loader: UnifiedIndexLoader):
        """
        Initialize UnifiedSearchEngine.

        Args:
            unified_loader: UnifiedIndexLoader instance
        """
        self.unified_loader = unified_loader

    def search_frames_by_synset(
        self,
        synset: str,
        corpus_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Search for frames containing a specific synset.

        Args:
            synset: Synset name (e.g., 'agent.n.01')
            corpus_filter: Optional corpus filter

        Returns:
            Search results with matching frames
        """
        if not self.unified_loader.is_loaded():
            return {'error': 'Unified index not loaded'}

        # Get frames by synset
        frames = self.unified_loader.get_frames_by_synset(synset)

        # Apply corpus filter if specified
        if corpus_filter:
            frames = {
                fid: frame for fid, frame in frames.items()
                if frame.has_corpus(corpus_filter)
            }

        # Build detailed results
        results = []
        for frame_id, frame in frames.items():
            # Find which sequences use this synset
            matching_sequences = []
            for seq in frame.valid_fe_sequences:
                if synset in seq:
                    matching_sequences.append(seq)

            results.append({
                'frame_id': frame_id,
                'sources': [src.to_dict() for src in frame.sources],
                'matching_sequences': matching_sequences,
                'total_sequences': len(frame.valid_fe_sequences)
            })

        return {
            'query_type': 'synset_search',
            'synset': synset,
            'corpus_filter': corpus_filter,
            'total_matches': len(results),
            'results': results
        }

    def search_frames_by_sequence_pattern(
        self,
        pattern: List[Optional[str]],
        corpus_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Search for frames with FE sequences matching a pattern.

        Args:
            pattern: Pattern to match (None = wildcard). E.g., ['agent.n.01', 'X', None]
            corpus_filter: Optional corpus filter

        Returns:
            Search results with matching frames
        """
        if not self.unified_loader.is_loaded():
            return {'error': 'Unified index not loaded'}

        # Search by pattern
        frames = self.unified_loader.search_frames_by_sequence_pattern(pattern)

        # Apply corpus filter
        if corpus_filter:
            frames = {
                fid: frame for fid, frame in frames.items()
                if frame.has_corpus(corpus_filter)
            }

        # Build results
        results = []
        for frame_id, frame in frames.items():
            matching_sequences = [
                seq for seq in frame.valid_fe_sequences
                if self._matches_pattern(seq, pattern)
            ]

            results.append({
                'frame_id': frame_id,
                'sources': [src.to_dict() for src in frame.sources],
                'matching_sequences': matching_sequences
            })

        return {
            'query_type': 'pattern_search',
            'pattern': pattern,
            'corpus_filter': corpus_filter,
            'total_matches': len(results),
            'results': results
        }

    def search_frames_by_corpus_id(
        self,
        corpus: str,
        corpus_id: str
    ) -> Dict[str, Any]:
        """
        Search for frames by corpus-specific ID.

        Args:
            corpus: Corpus name (e.g., 'VERBNET')
            corpus_id: Corpus-specific ID (e.g., 'absorb-39.8')

        Returns:
            Search results with matching frames
        """
        if not self.unified_loader.is_loaded():
            return {'error': 'Unified index not loaded'}

        # Search by corpus ID
        frames = self.unified_loader.search_frames_by_corpus_id(corpus, corpus_id)

        # Build results
        results = []
        for frame in frames:
            # Find the frame_id
            frame_id = None
            for fid, f in self.unified_loader.frames.items():
                if f == frame:
                    frame_id = fid
                    break

            if frame_id:
                results.append({
                    'frame_id': frame_id,
                    'sources': [src.to_dict() for src in frame.sources],
                    'sequences': frame.valid_fe_sequences,
                    'sequence_count': len(frame.valid_fe_sequences)
                })

        return {
            'query_type': 'corpus_id_search',
            'corpus': corpus,
            'corpus_id': corpus_id,
            'total_matches': len(results),
            'results': results
        }

    def search_aligned_frames(
        self,
        required_corpora: Optional[List[str]] = None,
        min_sources: int = 2
    ) -> Dict[str, Any]:
        """
        Search for frames aligned across multiple corpora.

        Args:
            required_corpora: List of corpora that must be present (None = any)
            min_sources: Minimum number of sources required

        Returns:
            Search results with aligned frames
        """
        if not self.unified_loader.is_loaded():
            return {'error': 'Unified index not loaded'}

        aligned = self.unified_loader.find_aligned_frames()

        # Filter by required corpora and minimum sources
        filtered_results = {}
        for frame_id, corpora in aligned.items():
            if len(corpora) < min_sources:
                continue

            if required_corpora:
                if not all(rc in corpora for rc in required_corpora):
                    continue

            filtered_results[frame_id] = corpora

        # Build detailed results
        results = []
        for frame_id, corpora in filtered_results.items():
            frame = self.unified_loader.get_frame(frame_id)
            if frame:
                results.append({
                    'frame_id': frame_id,
                    'corpora': corpora,
                    'sources': [src.to_dict() for src in frame.sources],
                    'sequence_count': len(frame.valid_fe_sequences)
                })

        return {
            'query_type': 'aligned_frames_search',
            'required_corpora': required_corpora,
            'min_sources': min_sources,
            'total_matches': len(results),
            'results': results
        }

    def search_synsets_by_frame_coverage(
        self,
        min_frames: int = 2,
        corpus_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Find synsets used in multiple frames (high-coverage synsets).

        Args:
            min_frames: Minimum number of frames that must use the synset
            corpus_filter: Optional corpus filter

        Returns:
            Search results with high-coverage synsets
        """
        if not self.unified_loader.is_loaded():
            return {'error': 'Unified index not loaded'}

        # Build synset -> frames mapping
        synset_frames: Dict[str, Set[str]] = {}

        for frame_id, frame in self.unified_loader.frames.items():
            # Apply corpus filter
            if corpus_filter and not frame.has_corpus(corpus_filter):
                continue

            # Extract synsets from sequences
            for sequence in frame.valid_fe_sequences:
                for element in sequence:
                    if '.' in element and element != 'X':
                        if element not in synset_frames:
                            synset_frames[element] = set()
                        synset_frames[element].add(frame_id)

        # Filter by minimum frames
        high_coverage = {
            synset: frame_ids
            for synset, frame_ids in synset_frames.items()
            if len(frame_ids) >= min_frames
        }

        # Build results sorted by coverage
        results = []
        for synset, frame_ids in sorted(high_coverage.items(), key=lambda x: len(x[1]), reverse=True):
            results.append({
                'synset': synset,
                'frame_count': len(frame_ids),
                'frame_ids': list(frame_ids)[:10]  # Limit to first 10 for readability
            })

        return {
            'query_type': 'synset_coverage_search',
            'min_frames': min_frames,
            'corpus_filter': corpus_filter,
            'total_synsets': len(results),
            'results': results[:20]  # Return top 20
        }

    def search_frames_by_sequence_length(
        self,
        min_length: Optional[int] = None,
        max_length: Optional[int] = None,
        corpus_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Search for frames by FE sequence length.

        Args:
            min_length: Minimum sequence length
            max_length: Maximum sequence length
            corpus_filter: Optional corpus filter

        Returns:
            Search results with matching frames
        """
        if not self.unified_loader.is_loaded():
            return {'error': 'Unified index not loaded'}

        results = []

        for frame_id, frame in self.unified_loader.frames.items():
            # Apply corpus filter
            if corpus_filter and not frame.has_corpus(corpus_filter):
                continue

            # Find matching sequences
            matching_sequences = []
            for sequence in frame.valid_fe_sequences:
                seq_len = len(sequence)
                if min_length is not None and seq_len < min_length:
                    continue
                if max_length is not None and seq_len > max_length:
                    continue
                matching_sequences.append(sequence)

            if matching_sequences:
                results.append({
                    'frame_id': frame_id,
                    'sources': [src.to_dict() for src in frame.sources],
                    'matching_sequences': matching_sequences,
                    'sequence_lengths': [len(seq) for seq in matching_sequences]
                })

        return {
            'query_type': 'sequence_length_search',
            'min_length': min_length,
            'max_length': max_length,
            'corpus_filter': corpus_filter,
            'total_matches': len(results),
            'results': results
        }

    def get_corpus_coverage_report(self) -> Dict[str, Any]:
        """
        Generate comprehensive coverage report.

        Returns:
            Coverage statistics across all corpora
        """
        if not self.unified_loader.is_loaded():
            return {'error': 'Unified index not loaded'}

        coverage = self.unified_loader.get_corpus_coverage()
        aligned = self.unified_loader.find_aligned_frames()

        # Count multi-corpus frames
        multi_corpus_count = len(aligned)

        # Count sequences per corpus
        sequences_by_corpus: Dict[str, int] = {}
        for frame in self.unified_loader.frames.values():
            for source in frame.sources:
                corpus = source.corpus
                if corpus not in sequences_by_corpus:
                    sequences_by_corpus[corpus] = 0
                sequences_by_corpus[corpus] += len(frame.valid_fe_sequences)

        return {
            'report_type': 'coverage_report',
            'corpus_coverage': coverage,
            'multi_corpus_frames': multi_corpus_count,
            'sequences_by_corpus': sequences_by_corpus,
            'total_frames': len(self.unified_loader.frames),
            'total_synsets': len(self.unified_loader.get_all_synsets_in_frames())
        }

    def _matches_pattern(self, sequence: List[str], pattern: List[Optional[str]]) -> bool:
        """Check if sequence matches pattern (None = wildcard)."""
        if len(sequence) != len(pattern):
            return False

        for seq_elem, pat_elem in zip(sequence, pattern):
            if pat_elem is not None and seq_elem != pat_elem:
                return False

        return True

    def __repr__(self) -> str:
        """String representation."""
        status = "loaded" if self.unified_loader.is_loaded() else "not loaded"
        return f"UnifiedSearchEngine(unified_index={status})"
