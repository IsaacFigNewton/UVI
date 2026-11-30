# Test Results - Unified Index Validation

**Test File:** `test_unified_index.py`
**Date:** 2026-11-29
**Status:** 13 passed, 3 failed

## Summary

The test suite validates that `generate_unified_index.py` output matches the structure defined in `src/uvi/dataclasses/CorpusIndices.py` and demonstrated in `ground_truth_index.json`.

## Test Results

### ✅ Passed Tests (13/16)

1. **Ground truth exists** - ✅
2. **Generated index exists** - ✅
3. **Frame structure** - ✅ All frames have `sources` and `valid_fe_sequences`
4. **Reference structure** - ✅ All references have `corpus` and `id`
5. **FE sequences contain X** - ✅ All 1,238 sequences contain 'X' predicate marker
6. **FE sequences are lists** - ✅ All sequences are lists of strings
7. **No duplicate sequences** - ✅ No duplicate FE sequences per frame
8. **Frame ID format** - ✅ Proper format for each corpus type
9. **Synset format** - ✅ Elements follow WordNet synset format
10. **Withdraw example (CorpusIndices.py)** - ✅ Ground truth validates
11. **Absorb cross-corpus** - ✅ Ground truth validates
12. **Run triple source** - ✅ Ground truth validates
13. **Ditransitive alternation** - ✅ Ground truth validates

### ❌ Failed Tests (3/16)

#### 1. Multiple sequences per frame (CRITICAL)

**Error:**
```
Only 0 out of 1552 frames have multiple sequences - this suggests all FEs
are being put in one sequence instead of one per syntactic pattern
```

**Problem:**
- Generated index has **1 FE sequence per frame**
- Should have **multiple FE sequences** (one per syntactic pattern)

**Example of Current WRONG Behavior:**
```json
"Abandonment": {
  "valid_fe_sequences": [
    ["agent.n.01", "theme.n.01", "place.n.01", "time.n.01", ..., "X"]
  ]
}
```

**Expected CORRECT Behavior (from ground truth):**
```json
"Abandonment": {
  "valid_fe_sequences": [
    ["agent.n.01", "X", "theme.n.01"],
    ["agent.n.01", "X", "theme.n.01", "place.n.01"],
    ["agent.n.01", "X", "theme.n.01", "time.n.01"]
  ]
}
```

#### 2. Cross-corpus alignment (CRITICAL)

**Error:**
```
No frames with multiple corpus sources found - cross-corpus alignment missing
```

**Problem:**
- Generated index has **NO frames with multiple sources**
- Should have frames where PropBank, VerbNet, and FrameNet reference the **same semantic frame**

**Example of Current WRONG Behavior:**
```json
"absorb.01": {
  "sources": [{"corpus": "PROPBANK", "id": "absorb.01"}]
},
"absorb-39.8": {
  "sources": [{"corpus": "VERBNET", "id": "absorb-39.8"}]
}
```

**Expected CORRECT Behavior (from ground truth):**
```json
"absorb#absorb.01": {
  "sources": [
    {"corpus": "PROPBANK", "id": "absorb.01"},
    {"corpus": "VERBNET", "id": "absorb-39.8"}
  ]
}
```

#### 3. Ground truth patterns (Minor Unicode Issue)

**Error:** Unicode encoding error when printing check marks
**Impact:** Test runs successfully, just display issue

## Critical Issues to Fix

### Issue 1: One FE Sequence Per Frame

**Root Cause:** The generator creates one long FE sequence containing ALL possible frame elements, instead of creating multiple sequences for different syntactic patterns.

**Fix Required:**
- For each frame, examine all syntactic patterns (frames in VerbNet, examples in PropBank, lexical units in FrameNet)
- Create **one FE sequence per unique syntactic pattern**
- Each sequence should represent ONE way to construct a valid sentence

**Example Fix:**
```python
# WRONG: All FEs in one sequence
fe_sequence = []
for fe_name in frame_elements.keys():
    fe_sequence.append(synset)
fe_sequence.append("X")
sequences.append(fe_sequence)  # Only 1 sequence!

# CORRECT: One sequence per syntactic pattern
for syntactic_pattern in get_syntactic_patterns(frame_data):
    fe_sequence = []
    for element in syntactic_pattern:
        if element is predicate:
            fe_sequence.append("X")
        else:
            fe_sequence.append(map_to_synset(element))
    sequences.append(fe_sequence)  # Multiple sequences!
```

### Issue 2: No Cross-Corpus Alignment

**Root Cause:** The generator creates separate frame entries for each corpus instead of merging frames that describe the same semantic concept.

**Fix Required:**
- Use CrossReferenceManager to find which VerbNet/PropBank/FrameNet entries refer to the same semantic frame
- Merge sources into single frame entry
- Use consistent frame ID across corpora

**Example Fix:**
```python
# WRONG: Separate entries
frames["absorb.01"] = Frame(sources=[{"corpus": "PROPBANK", ...}])
frames["absorb-39.8"] = Frame(sources=[{"corpus": "VERBNET", ...}])

# CORRECT: Merged entry
frames["absorb#absorb.01"] = Frame(sources=[
    {"corpus": "PROPBANK", "id": "absorb.01"},
    {"corpus": "VERBNET", "id": "absorb-39.8"}
])
```

## Recommendations

1. **Rewrite FE sequence extraction:**
   - Parse actual syntactic frames from each corpus
   - Create one sequence per frame/pattern
   - Follow VerbNet frame structure examples

2. **Implement cross-corpus merging:**
   - Use VerbNet `grouping` field (links to PropBank)
   - Use FrameNet-VerbNet mappings
   - Consult CrossReferenceManager for alignments

3. **Validate against ground truth:**
   - Run tests after each change
   - Target: All 16 tests passing
   - Ensure at least 20% of frames have multiple sequences
   - Ensure at least 10% of frames have multiple sources

## Test Commands

```bash
# Run all tests
python examples/test_unified_index.py

# Run with pytest (if available)
pytest examples/test_unified_index.py -v

# Regenerate index and test
python examples/generate_unified_index.py
python examples/test_unified_index.py
```

## References

- Specification: `src/uvi/dataclasses/CorpusIndices.py` (lines 1-48)
- Ground Truth: `examples/ground_truth_index.json`
- Documentation: `examples/GROUND_TRUTH_INDEX_SPEC.md`
- Current Output: `examples/unified_index.json`
