# Pattern Specificity Sorter for partial_installation_paths.py

## What does this do

This script analyzes regex patterns in `transformations/lookup_tables/fmw/partial_installation_paths.py` to:

1. **Calculate objective specificity scores** for each pattern based on multiple factors
2. **Detect ordering issues** where more specific patterns appear after less specific ones
3. **Provide copy-pasteable sections** with patterns correctly ordered by specificity

### Why is this needed?

In `partial_installation_paths.py`, patterns within each hint group are evaluated in order (first match wins). Currently, ordering relies on analyst intuition rather than objective metrics. This can lead to:
- Generic patterns matching before specific ones
- Inconsistent ordering decisions across hint groups
- Difficulty for code reviewers to validate pattern placement

### Specificity Scoring Algorithm

The script calculates a specificity score based on:

#### High Weight Factors (Most Important)
- **Literal characters** (+2 per character): More literal text = more specific
- **Product count** (+10 per product): More software products returned = more specific context
  - Example: `{**software.WEBLOGIC_SERVER, '_': [software.MIDDLEWARE, software.JDK]}` returns 3 products
  - Example: `{**software.WEBLOGIC_SERVER}` returns 1 product

#### Medium Weight Factors
- **Path depth** (+3 per separator): Deeper paths = more structural specificity
- **Character classes** (+2 per class): `[a-z0-9_-]+` is more restrictive than `.*`

#### Penalty Factors
- **`.*` wildcards** (-5 per occurrence): High penalty for "match anything"
- **`.+` wildcards** (-3 per occurrence): Medium penalty for "match at least one"
- **`.` single char wildcard** (-1 per occurrence): Low penalty for single char match

#### Bonus Factors (Low Weight)
- **Anchoring** (+3 to +5): Patterns starting with `/` or `[/\\]` are slightly more specific
- **Start/end anchors** (+5): `^` or `$` anchors provide specificity

## How to use this

### Running the Script

From the `zae-tasks` directory:

```bash
python3 -m ad_hoc.partial_installation_paths_sorter.partial_installation_paths_sorter
```

Or directly:

```bash
cd ad_hoc/partial_installation_paths_sorter
python3 partial_installation_paths_sorter.py
```

### Output Format

The script generates console output with:

1. **Summary**: Total hint groups analyzed and number with ordering issues

2. **For each hint group with issues:**
   - **CURRENT ORDER**: Shows existing pattern order with specificity scores
   - **CORRECTED ORDER**: Shows patterns sorted by specificity (highest first)
   - **COPY-PASTE THIS SECTION**: Ready-to-use code block to replace in the file

### Example Output

```
====================================================================================================
PATTERN SPECIFICITY ANALYSIS REPORT
====================================================================================================

Total hint groups: 66
Total patterns analyzed: 287
Hint groups with ordering issues: 23

====================================================================================================
HINT GROUPS WITH ORDERING ISSUES
====================================================================================================

====================================================================================================
HINT GROUP: '.jfr' (7 patterns)
====================================================================================================

CURRENT ORDER (needs fixing):
----------------------------------------------------------------------------------------------------
  Score:   85.0  |  [/\\]coverity.*cov-platform[/\\]logs.*.jfr
  Score:  112.0  |  .*[/\\]elasticsearch[/\\]jdk[/\\]legal[/\\].*jfr
  Score:   31.0  |  [/\\]__tmp.*.jfr
  ...

CORRECTED ORDER (by specificity score):
----------------------------------------------------------------------------------------------------
  Score:  112.0  |  .*[/\\]elasticsearch[/\\]jdk[/\\]legal[/\\].*jfr
  Score:  103.0  |  [/\\]soa.*[/\\]osb.*[/\\]jvm_flightrecording.*.jfr
  Score:   85.0  |  [/\\]coverity.*cov-platform[/\\]logs.*.jfr
  ...

COPY-PASTE THIS SECTION:
----------------------------------------------------------------------------------------------------
        LazyRegex(r'.*[/\\]elasticsearch[/\\]jdk[/\\]legal[/\\].*jfr'): {'publisher': 'elasticsearch', ...},
        LazyRegex(r'[/\\]soa.*[/\\]osb.*[/\\]jvm_flightrecording.*.jfr'): {**software.ORACLE_MIDDLEWARE, ...},
        ...
----------------------------------------------------------------------------------------------------
```

## How to Fix Ordering Issues

1. **Run the script** to generate the analysis
2. **Review the CORRECTED ORDER** to ensure it makes logical sense
3. **Copy the COPY-PASTE THIS SECTION** block
4. **Find the corresponding hint group** in `partial_installation_paths.py`
5. **Replace the old patterns** with the corrected section
6. **Run tests** to ensure no regressions

## Interpreting Results

### Understanding Scores

- **Higher scores** = more specific patterns (should appear earlier in hint group)
- **Negative scores** = very generic patterns (should appear later)
- **Similar scores** (within ±5): Order may be acceptable either way

### Product Count Impact

Product count is a **major specificity indicator**:
- Pattern returning 3 products is more specific than pattern returning 1
- More products = more contextual information = more specific match
- This is weighted heavily (10 points per product) in the scoring

### When to Override

Sometimes intentional ordering may override pure specificity:
- **Performance considerations**: Frequently matched patterns may be placed earlier
- **Edge case handling**: Specific edge cases may need special placement
- **Logical grouping**: Related patterns may be grouped together

Always use judgment when applying recommendations.

## Limitations

- **AST parsing**: Complex dictionary unpacking or dynamic patterns may not be fully captured
- **Context-insensitive**: Doesn't consider actual runtime behavior or path matching frequency
- **No automatic reordering**: Script only detects issues; manual review and application required
- **Scoring heuristics**: Weights are based on analysis patterns and may need tuning for edge cases

## Future Enhancements

Potential improvements:
- Integration with test suite to validate ordering changes don't break tests
- Configuration file for adjusting scoring weights per project needs
- Support for analyzing pattern coverage overlaps (patterns that match the same paths)
- Historical tracking to monitor ordering improvements over time
- Automated testing of pattern match priorities
