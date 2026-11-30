# Ground-Truth Unified Index

This directory contains ground-truth examples of the unified index structure following `src/uvi/dataclasses/CorpusIndices.py`.

## Files

- **`ground_truth_index.json`** - Hand-crafted examples showing correct structure
- **`GROUND_TRUTH_INDEX_SPEC.md`** - Detailed specification and examples
- **`generate_unified_index.py`** - Script to generate full index (needs updating to match ground-truth)

## Quick Reference

### Structure Overview

```json
{
  "frames": {
    "frame_id": {
      "sources": [
        {"corpus": "PROPBANK|VERBNET|FRAMENET", "id": "corpus_specific_id"}
      ],
      "valid_fe_sequences": [
        ["role1.n.01", "X", "role2.n.01"],
        ["role1.n.01", "X", "role2.n.01", "prep", "role3.n.01"]
      ]
    }
  }
}
```

### Key Principles

1. **One frame entry per semantic concept**
   - Multiple corpora can reference the same frame
   - Listed in `sources` array

2. **Multiple FE sequences per frame**
   - One sequence for each syntactic pattern
   - Each MUST contain "X" for predicate

3. **Frame ID format:**
   - PropBank: `filename#predicate_lemma` (e.g., `absorb#absorb.01`)
   - VerbNet: `class_id#subclass_id` (e.g., `withdraw-82#withdraw-82-1`)
   - FrameNet: `frame_name` (e.g., `Abandonment`)

## Ground-Truth Examples

### Example 1: Multiple Sources (Cross-Corpus Alignment)

```json
"run#run.02": {
  "sources": [
    {"corpus": "PROPBANK", "id": "run.02"},
    {"corpus": "VERBNET", "id": "run-51.3.2"},
    {"corpus": "FRAMENET", "id": "Self_motion"}
  ],
  "valid_fe_sequences": [
    ["agent.n.01", "X"],
    ["agent.n.01", "X", "to", "goal.n.01"],
    ["agent.n.01", "X", "from", "source.n.01"],
    ["agent.n.01", "X", "from", "source.n.01", "to", "goal.n.01"]
  ]
}
```

**Key:** All three corpora describe the SAME semantic frame, with 4 different syntactic patterns.

### Example 2: Multiple FE Sequences (Syntactic Alternations)

```json
"give#give.01": {
  "sources": [
    {"corpus": "PROPBANK", "id": "give.01"},
    {"corpus": "VERBNET", "id": "give-13.1-1"}
  ],
  "valid_fe_sequences": [
    ["agent.n.01", "X", "theme.n.01", "to", "recipient.n.01"],
    ["agent.n.01", "X", "recipient.n.01", "theme.n.01"]
  ]
}
```

**Key:** Ditransitive alternation - "give book to John" vs "give John book"

### Example 3: From CorpusIndices.py (withdraw-82-1)

```json
"withdraw#withdraw-82-1": {
  "sources": [
    {"corpus": "VERBNET", "id": "withdraw-82#withdraw-82-1"}
  ],
  "valid_fe_sequences": [
    ["agent.n.01", "X"],
    ["agent.n.01", "X", "of", "source.n.01"]
  ]
}
```

**Key:** Directly from the CorpusIndices.py documentation (lines 34-44)

## Validation

All FE sequences MUST contain "X":
- ✅ Total frames: 8
- ✅ Total FE sequences: 23
- ✅ All sequences contain X: YES
- ✅ Frames with multiple sources: 3

## Common Mistakes

### ❌ WRONG: One sequence with all FEs
```json
["agent.n.01", "theme.n.01", "goal.n.01", "source.n.01", ..., "X"]
```

### ✅ CORRECT: Multiple sequences for different patterns
```json
[
  ["agent.n.01", "X", "theme.n.01"],
  ["agent.n.01", "X", "theme.n.01", "goal.n.01"],
  ["agent.n.01", "X", "theme.n.01", "from", "source.n.01"]
]
```

## Next Steps

To generate a complete index from the corpus data:
1. Read `GROUND_TRUTH_INDEX_SPEC.md` for full details
2. Update `generate_unified_index.py` to follow ground-truth structure
3. For each frame class/subclass:
   - Find all corpora that reference it
   - Extract all syntactic patterns
   - Create one FE sequence per pattern
   - Ensure each sequence contains "X"

## References

- Source: `src/uvi/dataclasses/CorpusIndices.py` (lines 1-48)
- Example: Lines 34-44 (withdraw-82-1 with 2 frames)
- Validation: All FE sequences must contain "X" (line 32)
