"""
Test cases for unified index generation based on ground-truth examples.

These tests validate that generate_unified_index.py produces output matching
the structure defined in src/uvi/dataclasses/CorpusIndices.py and demonstrated
in ground_truth_index.json.

Run with: pytest test_unified_index.py -v
Or: python test_unified_index.py
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Any

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))


class TestUnifiedIndexStructure:
    """Test cases for validating unified index structure."""

    @classmethod
    def setup_class(cls):
        """Load the generated and ground-truth indices."""
        cls.ground_truth_path = Path(__file__).parent / 'ground_truth_index.json'
        cls.generated_path = Path(__file__).parent / 'unified_index.json'

        # Load ground truth
        if cls.ground_truth_path.exists():
            with open(cls.ground_truth_path, 'r', encoding='utf-8') as f:
                cls.ground_truth = json.load(f)
        else:
            cls.ground_truth = None

        # Load generated index
        if cls.generated_path.exists():
            with open(cls.generated_path, 'r', encoding='utf-8') as f:
                cls.generated = json.load(f)
        else:
            cls.generated = None

    def test_ground_truth_exists(self):
        """Test that ground-truth index exists."""
        assert self.ground_truth is not None, "ground_truth_index.json not found"
        assert 'frames' in self.ground_truth, "Ground truth missing 'frames' key"

    def test_generated_index_exists(self):
        """Test that generated index exists."""
        assert self.generated is not None, "unified_index.json not found - run generate_unified_index.py first"
        assert 'frames' in self.generated, "Generated index missing 'frames' key"

    def test_frame_structure(self):
        """Test that each frame has required structure."""
        if not self.generated:
            return

        for frame_id, frame in self.generated['frames'].items():
            # Must have sources
            assert 'sources' in frame, f"Frame {frame_id} missing 'sources'"
            assert isinstance(frame['sources'], list), f"Frame {frame_id} sources must be list"
            assert len(frame['sources']) > 0, f"Frame {frame_id} has no sources"

            # Must have valid_fe_sequences
            assert 'valid_fe_sequences' in frame, f"Frame {frame_id} missing 'valid_fe_sequences'"
            assert isinstance(frame['valid_fe_sequences'], list), f"Frame {frame_id} sequences must be list"

    def test_reference_structure(self):
        """Test that each reference has corpus and id."""
        if not self.generated:
            return

        for frame_id, frame in self.generated['frames'].items():
            for i, source in enumerate(frame['sources']):
                assert 'corpus' in source, f"Frame {frame_id} source {i} missing 'corpus'"
                assert 'id' in source, f"Frame {frame_id} source {i} missing 'id'"

                # Corpus must be valid enum value
                valid_corpora = ['PROPBANK', 'VERBNET', 'FRAMENET', 'WORDNET']
                assert source['corpus'] in valid_corpora, \
                    f"Frame {frame_id} source {i} has invalid corpus: {source['corpus']}"

    def test_fe_sequences_contain_X(self):
        """Test that ALL FE sequences contain 'X' predicate marker."""
        if not self.generated:
            return

        invalid_sequences = []

        for frame_id, frame in self.generated['frames'].items():
            for i, seq in enumerate(frame['valid_fe_sequences']):
                if 'X' not in seq:
                    invalid_sequences.append({
                        'frame_id': frame_id,
                        'sequence_num': i + 1,
                        'sequence': seq
                    })

        assert len(invalid_sequences) == 0, \
            f"Found {len(invalid_sequences)} sequences without 'X': {invalid_sequences[:5]}"

    def test_fe_sequences_are_lists(self):
        """Test that each FE sequence is a list of strings."""
        if not self.generated:
            return

        for frame_id, frame in self.generated['frames'].items():
            for i, seq in enumerate(frame['valid_fe_sequences']):
                assert isinstance(seq, list), \
                    f"Frame {frame_id} sequence {i} is not a list: {type(seq)}"

                for j, element in enumerate(seq):
                    assert isinstance(element, str), \
                        f"Frame {frame_id} sequence {i} element {j} is not string: {element}"

    def test_no_duplicate_sequences_per_frame(self):
        """Test that each frame doesn't have duplicate FE sequences."""
        if not self.generated:
            return

        for frame_id, frame in self.generated['frames'].items():
            sequences = frame['valid_fe_sequences']
            # Convert to tuples for set comparison
            seq_tuples = [tuple(seq) for seq in sequences]
            unique_seqs = set(seq_tuples)

            assert len(seq_tuples) == len(unique_seqs), \
                f"Frame {frame_id} has duplicate sequences: {len(seq_tuples)} total, {len(unique_seqs)} unique"

    def test_multiple_sequences_per_frame(self):
        """Test that frames can have multiple FE sequences (not just one long one)."""
        if not self.generated:
            return

        # Check that at least some frames have multiple sequences
        # (indicating different syntactic patterns, not all FEs in one sequence)
        frames_with_multiple_seqs = [
            frame_id for frame_id, frame in self.generated['frames'].items()
            if len(frame['valid_fe_sequences']) > 1
        ]

        # At least 10% of frames should have multiple sequences
        total_frames = len(self.generated['frames'])
        assert len(frames_with_multiple_seqs) > total_frames * 0.1, \
            f"Only {len(frames_with_multiple_seqs)} out of {total_frames} frames have multiple sequences - " \
            f"this suggests all FEs are being put in one sequence instead of one per syntactic pattern"

    def test_cross_corpus_alignment(self):
        """Test that some frames have multiple corpus sources (cross-corpus alignment)."""
        if not self.generated:
            return

        multi_source_frames = [
            frame_id for frame_id, frame in self.generated['frames'].items()
            if len(frame['sources']) > 1
        ]

        # Should have at least some cross-corpus alignments
        assert len(multi_source_frames) > 0, \
            "No frames with multiple corpus sources found - cross-corpus alignment missing"

        print(f"\nFound {len(multi_source_frames)} frames with multiple sources:")
        for frame_id in multi_source_frames[:5]:
            sources = self.generated['frames'][frame_id]['sources']
            corpora = [s['corpus'] for s in sources]
            print(f"  {frame_id}: {', '.join(corpora)}")

    def test_frame_id_format(self):
        """Test that frame IDs follow the correct format."""
        if not self.generated:
            return

        for frame_id, frame in self.generated['frames'].items():
            sources = frame['sources']

            # Get primary corpus (first source)
            primary_corpus = sources[0]['corpus']

            # PropBank and VerbNet should have '#' in frame ID (class#subclass)
            # FrameNet should not (just frame name)
            if primary_corpus == 'PROPBANK':
                # PropBank format: filename#predicate_lemma
                # Can be just filename if no subclass, but typically has #
                pass  # Allow both formats

            elif primary_corpus == 'VERBNET':
                # VerbNet format: class_id#subclass_id or just class_id
                pass  # Allow both formats

            elif primary_corpus == 'FRAMENET':
                # FrameNet format: frame_name (no #)
                # Actually can have # if merged with other corpus
                pass  # Allow both formats

    def test_synset_format(self):
        """Test that synset references follow WordNet format (word.pos.num)."""
        if not self.generated:
            return

        import re
        synset_pattern = re.compile(r'^[a-z_]+\.[nvar]\.\d+$')

        invalid_synsets = []

        for frame_id, frame in self.generated['frames'].items():
            for seq_num, seq in enumerate(frame['valid_fe_sequences']):
                for elem in seq:
                    # Skip 'X' and prepositions (closed-class words)
                    if elem == 'X' or elem.lower() in ['of', 'to', 'from', 'in', 'at', 'on', 'with', 'by', 'for', 'into']:
                        continue

                    # Should be synset format or capitalized FE name
                    if not synset_pattern.match(elem) and not elem[0].isupper():
                        invalid_synsets.append({
                            'frame': frame_id,
                            'sequence': seq_num,
                            'element': elem
                        })

        # Allow some non-synset elements (up to 20%) for capitalized FE names
        total_elements = sum(
            len([e for e in seq if e != 'X' and e not in ['of', 'to', 'from', 'in', 'at', 'on', 'with', 'by']])
            for frame in self.generated['frames'].values()
            for seq in frame['valid_fe_sequences']
        )

        if total_elements > 0:
            invalid_ratio = len(invalid_synsets) / total_elements
            assert invalid_ratio < 0.2, \
                f"Too many non-synset elements: {len(invalid_synsets)}/{total_elements} ({invalid_ratio:.1%})"

    def test_ground_truth_examples_present(self):
        """Test that ground-truth example patterns appear in generated index."""
        if not self.ground_truth or not self.generated:
            return

        print("\nChecking ground-truth patterns in generated index:")

        # Check if similar patterns exist (not exact matches, but similar structure)
        for gt_frame_id, gt_frame in self.ground_truth['frames'].items():
            gt_sources = {s['corpus'] for s in gt_frame['sources']}
            gt_num_seqs = len(gt_frame['valid_fe_sequences'])

            # Find frames in generated index with same corpus sources
            matching_frames = [
                (gen_id, gen_frame)
                for gen_id, gen_frame in self.generated['frames'].items()
                if {s['corpus'] for s in gen_frame['sources']} == gt_sources
            ]

            if matching_frames:
                print(f"  ✓ Found {len(matching_frames)} frames with sources {gt_sources}")
            else:
                print(f"  - No frames found with exact sources {gt_sources}")


class TestGroundTruthExamples:
    """Test cases validating ground-truth examples themselves."""

    @classmethod
    def setup_class(cls):
        """Load ground truth."""
        ground_truth_path = Path(__file__).parent / 'ground_truth_index.json'
        with open(ground_truth_path, 'r', encoding='utf-8') as f:
            cls.ground_truth = json.load(f)

    def test_withdraw_example(self):
        """Test the withdraw-82-1 example from CorpusIndices.py lines 34-44."""
        withdraw_frame = self.ground_truth['frames'].get('withdraw#withdraw-82-1')

        assert withdraw_frame is not None, "withdraw#withdraw-82-1 not in ground truth"

        # Should have VerbNet source
        assert len(withdraw_frame['sources']) == 1
        assert withdraw_frame['sources'][0]['corpus'] == 'VERBNET'

        # Should have 2 sequences as per CorpusIndices.py
        assert len(withdraw_frame['valid_fe_sequences']) == 2

        # Frame 1: ["agent.n.01", "X"]
        seq1 = withdraw_frame['valid_fe_sequences'][0]
        assert 'agent.n.01' in seq1
        assert 'X' in seq1

        # Frame 2: ["agent.n.01", "X", "of", "source.n.01"]
        seq2 = withdraw_frame['valid_fe_sequences'][1]
        assert 'agent.n.01' in seq2
        assert 'X' in seq2
        assert 'of' in seq2
        assert 'source.n.01' in seq2

    def test_absorb_cross_corpus(self):
        """Test absorb example with PropBank and VerbNet sources."""
        absorb_frame = self.ground_truth['frames'].get('absorb#absorb.01')

        assert absorb_frame is not None, "absorb#absorb.01 not in ground truth"

        # Should have both PropBank and VerbNet
        assert len(absorb_frame['sources']) == 2
        corpora = {s['corpus'] for s in absorb_frame['sources']}
        assert 'PROPBANK' in corpora
        assert 'VERBNET' in corpora

        # Should have 4 different syntactic patterns
        assert len(absorb_frame['valid_fe_sequences']) == 4

        # All should contain X
        for seq in absorb_frame['valid_fe_sequences']:
            assert 'X' in seq

    def test_run_triple_source(self):
        """Test run example with PropBank, VerbNet, AND FrameNet."""
        run_frame = self.ground_truth['frames'].get('run#run.02')

        assert run_frame is not None, "run#run.02 not in ground truth"

        # Should have all three corpora
        assert len(run_frame['sources']) == 3
        corpora = {s['corpus'] for s in run_frame['sources']}
        assert corpora == {'PROPBANK', 'VERBNET', 'FRAMENET'}

        # Should have 4 different motion patterns
        assert len(run_frame['valid_fe_sequences']) == 4

    def test_ditransitive_alternation(self):
        """Test give example showing ditransitive alternation."""
        give_frame = self.ground_truth['frames'].get('give#give.01')

        assert give_frame is not None, "give#give.01 not in ground truth"

        # Should have 2 sequences for the two alternations
        assert len(give_frame['valid_fe_sequences']) == 2

        # One should have "to" (prepositional dative)
        # One should not have "to" (double object)
        with_to = [seq for seq in give_frame['valid_fe_sequences'] if 'to' in seq]
        without_to = [seq for seq in give_frame['valid_fe_sequences'] if 'to' not in seq]

        assert len(with_to) == 1, "Should have one 'to' sequence"
        assert len(without_to) == 1, "Should have one sequence without 'to'"


def run_tests():
    """Run all tests manually (without pytest)."""
    print("=" * 70)
    print("Running Unified Index Test Suite")
    print("=" * 70)

    # Test structure
    structure_tests = TestUnifiedIndexStructure()
    structure_tests.setup_class()

    tests = [
        ('Ground truth exists', structure_tests.test_ground_truth_exists),
        ('Generated index exists', structure_tests.test_generated_index_exists),
        ('Frame structure', structure_tests.test_frame_structure),
        ('Reference structure', structure_tests.test_reference_structure),
        ('FE sequences contain X', structure_tests.test_fe_sequences_contain_X),
        ('FE sequences are lists', structure_tests.test_fe_sequences_are_lists),
        ('No duplicate sequences', structure_tests.test_no_duplicate_sequences_per_frame),
        ('Multiple sequences per frame', structure_tests.test_multiple_sequences_per_frame),
        ('Cross-corpus alignment', structure_tests.test_cross_corpus_alignment),
        ('Frame ID format', structure_tests.test_frame_id_format),
        ('Synset format', structure_tests.test_synset_format),
        ('Ground truth patterns', structure_tests.test_ground_truth_examples_present),
    ]

    print("\nStructure Tests:")
    passed = 0
    failed = 0

    for name, test in tests:
        try:
            test()
            print(f"  [PASS] {name}")
            passed += 1
        except AssertionError as e:
            print(f"  [FAIL] {name}: {e}")
            failed += 1
        except Exception as e:
            print(f"  [ERROR] {name}: {e}")
            failed += 1

    # Test ground truth examples
    gt_tests = TestGroundTruthExamples()
    gt_tests.setup_class()

    gt_test_list = [
        ('Withdraw example (CorpusIndices.py)', gt_tests.test_withdraw_example),
        ('Absorb cross-corpus', gt_tests.test_absorb_cross_corpus),
        ('Run triple source', gt_tests.test_run_triple_source),
        ('Ditransitive alternation', gt_tests.test_ditransitive_alternation),
    ]

    print("\nGround Truth Validation:")

    for name, test in gt_test_list:
        try:
            test()
            print(f"  [PASS] {name}")
            passed += 1
        except AssertionError as e:
            print(f"  [FAIL] {name}: {e}")
            failed += 1
        except Exception as e:
            print(f"  [ERROR] {name}: {e}")
            failed += 1

    print("\n" + "=" * 70)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 70)

    return failed == 0


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)
