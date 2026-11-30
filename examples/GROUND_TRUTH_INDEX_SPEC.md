# Ground-Truth Index Specification

This document explains the correct structure for the unified index based on `src/uvi/dataclasses/CorpusIndices.py`.

## Key Principles

### 1. One Frame Entry Per Semantic Frame

A "frame" represents a unique semantic frame class/subclass combination. Multiple corpora can reference the **same** semantic frame.

**Example:**
```json
"run#run.02": {
  "sources": [
    {"corpus": "PROPBANK", "id": "run.02"},
    {"corpus": "VERBNET", "id": "run-51.3.2"},
    {"corpus": "FRAMENET", "id": "Self_motion"}
  ]
}
```

### 2. Multiple FE Sequences Per Frame

Each frame can have **multiple** FE (Frame Element) sequences - one for each distinct syntactic realization.

**From CorpusIndices.py lines 34-44:**
```
withdraw-82-1 has multiple frames:
  Frame 1: ["agent.n.01", "X"]              # NP V
  Frame 2: ["agent.n.01", "X", "of", "source.n.01"]  # NP V PP
```

**Key Point:** These are **different FE sequences** for the **same frame**, NOT different frames!

### 3. FE Sequence Structure

Each FE sequence is a **list** representing the syntactic structure:

```json
["agent.n.01", "X", "theme.n.01", "to", "recipient.n.01"]
```

Where:
- **WordNet synsets** (e.g., `agent.n.01`, `theme.n.01`) represent semantic roles
- **"X"** marks the predicate/verb position (REQUIRED in every sequence!)
- **Prepositions/closed-class words** (e.g., `to`, `from`, `of`) are kept as-is

### 4. Frame ID Format

**PropBank:**
- Format: `filename#predicate_lemma`
- Example: `absorb#absorb.01`
  - Frame class: `absorb` (the filename)
  - Frame subclass: `absorb.01` (the predicate lemma/roleset)

**VerbNet:**
- Format: `vnclass_id#vnsubclass_id` or just `vnclass_id`
- Example: `withdraw-82#withdraw-82-1`
  - Frame class: `withdraw-82` (VNCLASS ID)
  - Frame subclass: `withdraw-82-1` (VNSUBCLASS ID)

**FrameNet:**
- Format: `frame_name` (no subclass)
- Example: `Abandonment`
  - Frame class: `Abandonment`
  - Frame subclass: none

## Common Mistakes to Avoid

### ❌ WRONG: One Long FE Sequence Per Frame

```json
"Abandonment": {
  "sources": [{"corpus": "FRAMENET", "id": "Abandonment"}],
  "valid_fe_sequences": [
    ["agent.n.01", "theme.n.01", "place.n.01", "time.n.01", "manner.n.01", ..., "X"]
  ]
}
```

This incorrectly puts ALL possible frame elements in ONE sequence!

### ✅ CORRECT: Multiple FE Sequences for Different Syntactic Patterns

```json
"Abandonment": {
  "sources": [{"corpus": "FRAMENET", "id": "Abandonment"}],
  "valid_fe_sequences": [
    ["agent.n.01", "X", "theme.n.01"],
    ["agent.n.01", "X", "theme.n.01", "place.n.01"],
    ["agent.n.01", "X", "theme.n.01", "time.n.01"]
  ]
}
```

Each sequence represents a different valid sentence structure.

### ❌ WRONG: Separate Frames for Same Semantic Concept Across Corpora

```json
"absorb.01": {
  "sources": [{"corpus": "PROPBANK", "id": "absorb.01"}]
},
"absorb-39.8": {
  "sources": [{"corpus": "VERBNET", "id": "absorb-39.8"}]
}
```

### ✅ CORRECT: One Frame with Multiple Sources

```json
"absorb#absorb.01": {
  "sources": [
    {"corpus": "PROPBANK", "id": "absorb.01"},
    {"corpus": "VERBNET", "id": "absorb-39.8"}
  ]
}
```

## Real Examples

### Example 1: PropBank "absorb.01"

**4 argument structures = 4 FE sequences:**

1. Arg0 + Arg1: `["agent.n.01", "X", "liquid.n.01"]`
   - "Salt absorbs water"

2. Arg0 + Arg1 + Arg2: `["agent.n.01", "X", "liquid.n.01", "into", "sponge.n.01"]`
   - "Water is absorbed into the sponge"

3. Arg0 + Arg1 + Arg3: `["agent.n.01", "X", "liquid.n.01", "from", "source.n.01"]`
   - "Salt absorbs water from the meat"

4. Arg1 only (passive): `["sponge.n.01", "X", "liquid.n.01"]`
   - "The sponge absorbs water"

### Example 2: VerbNet "withdraw-82-1" (from CorpusIndices.py)

**2 frames = 2 FE sequences:**

1. Frame 1 (NP V): `["agent.n.01", "X"]`
   - "John withdrew"

2. Frame 2 (NP V PP): `["agent.n.01", "X", "of", "source.n.01"]`
   - "John withdrew from the account"

### Example 3: Ditransitive "give.01"

**2 alternations = 2 FE sequences:**

1. Prepositional dative: `["agent.n.01", "X", "theme.n.01", "to", "recipient.n.01"]`
   - "John gave the book to Mary"

2. Double object: `["agent.n.01", "X", "recipient.n.01", "theme.n.01"]`
   - "John gave Mary the book"

## Validation Rules

Every FE sequence MUST:
1. ✅ Contain exactly one "X" (predicate marker)
2. ✅ Represent a unique syntactic pattern
3. ✅ Use WordNet synsets for semantic roles where possible
4. ✅ Preserve prepositions and closed-class words as-is

## Reference Structure

Each source reference contains:

```json
{
  "corpus": "PROPBANK|VERBNET|FRAMENET|WORDNET",
  "id": "corpus-specific identifier"
}
```

**ID formats:**
- PropBank: roleset ID (e.g., "absorb.01")
- VerbNet: class#subclass (e.g., "withdraw-82#withdraw-82-1") or just class
- FrameNet: frame name (e.g., "Abandonment")
- WordNet: synset name (e.g., "agent.n.01")

## Summary

The unified index should:
- Have **ONE entry** per unique semantic frame
- List **MULTIPLE sources** when different corpora describe the same frame
- Provide **MULTIPLE FE sequences** for different syntactic realizations
- Ensure **ALL sequences contain "X"** for validation

See `ground_truth_index.json` for complete examples.
