# %%
"""Pattern Specificity Calculator for partial_installation_paths.py.

This script analyzes regex patterns in partial_installation_paths.py to:
1. Calculate objective specificity scores for each pattern
2. Detect potential ordering issues within hint groups
3. Provide reordered sections ready to copy-paste

Specificity is calculated based on:
- Regex complexity (literal chars, wildcards, anchors, etc.)
- Number of software products returned by the pattern
"""

import ast
import inspect
import re

from pathlib import Path

from transformations.lookup_tables.fmw import partial_installation_paths


# %%
def count_literal_characters(pattern: str) -> int:
    """Count non-wildcard, non-metacharacter literal characters in regex."""
    # Remove escaped characters and count what remains
    cleaned = re.sub(r'\\[/\\]', '', pattern)  # Remove path separators
    cleaned = re.sub(r'\\.', '', cleaned)  # Remove other escaped chars
    cleaned = re.sub(r'\[.*?\]', '', cleaned)  # Remove character classes
    cleaned = re.sub(r'[.*+?{}()|\[\]^$]', '', cleaned)  # Remove metacharacters
    return len(cleaned)


# %%
def count_wildcards(pattern: str) -> dict[str, int]:
    """Count different types of wildcards in the pattern."""
    return {
        'dot_star': pattern.count('.*'),
        'dot_plus': pattern.count('.+'),
        'dot': pattern.count('.') - pattern.count('.*') - pattern.count('.+'),
        'question': pattern.count('?') - pattern.count('.*') - pattern.count('.+'),
        'asterisk': pattern.count('*') - pattern.count('.*'),
        'plus': pattern.count('+') - pattern.count('.+'),
    }


# %%
def count_path_depth(pattern: str) -> int:
    """Count number of path separators to determine depth."""
    return pattern.count('[/\\]') + pattern.count('/') + pattern.count('\\')


# %%
def count_character_classes(pattern: str) -> int:
    """Count character class occurrences."""
    return len(re.findall(r'\[.*?\]', pattern))


# %%
def check_anchoring(pattern: str) -> dict[str, bool]:
    """Check if pattern has start/end anchoring."""
    return {
        'starts_with_separator': pattern.startswith(('[/\\]', '/', '.*[/\\]')),
        'has_caret': pattern.startswith('^'),
        'has_dollar': pattern.endswith('$'),
    }


# %%
def count_products_in_value(value_node) -> int:
    """Count the number of distinct software products in a pattern's value.

    Takes into account:
    - Base software (e.g., software.WEBLOGIC_SERVER)
    - Additional products in the '_' key (dependencies/related software)
    """
    if not isinstance(value_node, ast.Dict):
        return 0

    product_count = 1  # The base software itself

    # Look for '_' key which contains related/dependent software
    for key, value in zip(value_node.keys, value_node.values, strict=False):
        if isinstance(key, ast.Constant) and key.value == '_':
            if isinstance(value, ast.List):
                product_count += len(value.elts)
            elif isinstance(value, ast.Dict):
                product_count += 1

    return product_count


# %%
def calculate_specificity_score(
    pattern: str,
    literal_count: int,
    wildcards: dict[str, int],
    path_depth: int,
    char_classes: int,
    anchoring: dict[str, bool],
    product_count: int,
) -> float:
    """Calculate overall specificity score.

    Higher score = more specific pattern

    Weights:
    - Literal characters: +2 per char (high weight)
    - Product count: +10 per product (high weight - more products = more specific)
    - Lookup variables: +4 per {varname} (medium-high weight - constrained by lookup table)
    - Path depth: +3 per separator (medium weight)
    - Character classes: +2 per class (medium weight)
    - Wildcards: penalties
        - .* : -5 per occurrence (high penalty)
        - .+ : -3 per occurrence (medium penalty)
    - Anchoring: +5 if anchored (low weight)
    """
    score = 0.0

    # Positive factors
    score += literal_count * 2
    score += product_count * 10  # Major factor: more products = more specific
    score += path_depth * 3
    score += char_classes * 2

    # Count lookup variable references {varname} - these are lookups to specific tables
    import re

    lookup_vars = len(re.findall(r'\{[^}]+\}', pattern))
    score += lookup_vars * 4  # Bonus for lookup table constraints

    # Anchoring bonus
    if anchoring['starts_with_separator']:
        score += 3
    if anchoring['has_caret']:
        score += 5
    if anchoring['has_dollar']:
        score += 5

    # Wildcard penalties
    score -= wildcards['dot_star'] * 5
    score -= wildcards['dot_plus'] * 3
    score -= wildcards['dot'] * 1

    return score


# %%
def extract_pattern_info_from_source(source_file: Path) -> dict[str, list[tuple[str, int, str]]]:
    """Parse the partial_installation_paths.py file and extract patterns with their values.

    Returns: Dict mapping hint groups to list of (pattern_string, product_count, full_line) tuples
    in the order they appear in the file.
    """
    content = source_file.read_text()
    lines = content.splitlines()
    tree = ast.parse(content)

    hint_patterns = {}

    # Find the PARTIAL_INSTALLATION_PATHS dictionary
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if (
                    isinstance(target, ast.Name)
                    and target.id == 'PARTIAL_INSTALLATION_PATHS'
                    and isinstance(node.value, ast.Dict)
                ):
                    # Iterate through hint groups
                    for hint_key, hint_value in zip(node.value.keys, node.value.values, strict=False):
                        if isinstance(hint_key, ast.Constant):
                            hint_name = str(hint_key.value)
                            patterns = []

                            if isinstance(hint_value, ast.Dict):
                                # Extract patterns and their product counts
                                for pattern_key, pattern_value in zip(hint_value.keys, hint_value.values, strict=False):
                                    # Handle dictionary unpacking: **{LazyRegex(...): {...} for ...}
                                    if pattern_key is None and isinstance(pattern_value, ast.DictComp):
                                        # Dictionary comprehension - extract the pattern from the key
                                        pattern_str = extract_pattern_string(pattern_value.key)
                                        if pattern_str:
                                            product_count = count_products_in_value(pattern_value.value)
                                            # Extract the full line from source
                                            line_no = pattern_value.lineno - 1
                                            full_line = get_full_dict_entry(lines, line_no)
                                            patterns.append((pattern_str, product_count, full_line))
                                    else:
                                        # Regular pattern
                                        pattern_str = extract_pattern_string(pattern_key)
                                        if pattern_str:
                                            product_count = count_products_in_value(pattern_value)
                                            # Extract the full line from source
                                            line_no = pattern_key.lineno - 1
                                            full_line = get_full_dict_entry(lines, line_no)
                                            patterns.append((pattern_str, product_count, full_line))

                            hint_patterns[hint_name] = patterns

    return hint_patterns


# %%
def get_full_dict_entry(lines: list[str], start_line: int) -> str:
    """Extract the complete dictionary entry starting from start_line.

    Handles multi-line entries by tracking bracket depth.
    """
    entry_lines = []
    bracket_depth = 0
    brace_depth = 0
    in_entry = False

    for i in range(start_line, len(lines)):
        line = lines[i]
        entry_lines.append(line)

        # Count brackets and braces
        for char in line:
            if char == '(':
                bracket_depth += 1
                in_entry = True
            elif char == ')':
                bracket_depth -= 1
            elif char == '{':
                brace_depth += 1
                in_entry = True
            elif char == '}':
                brace_depth -= 1

        # Check if entry is complete (ends with comma or closing brace at depth 0)
        stripped = line.rstrip()
        if in_entry and bracket_depth == 0 and brace_depth == 0 and stripped.endswith((',', '}')):
            break

    return '\n'.join(entry_lines)


# %%
def extract_pattern_string(node) -> str:
    """Extract the regex pattern string from AST node."""
    if isinstance(node, ast.Call) and node.args:
        # LazyRegex(...) or similar
        arg = node.args[0]
        if isinstance(arg, ast.Constant):
            return arg.value
        elif isinstance(arg, ast.JoinedStr):
            # f-string pattern - reconstruct it with variable names preserved
            pattern = ''
            for value in arg.values:
                if isinstance(value, ast.Constant):
                    pattern += value.value
                elif isinstance(value, ast.FormattedValue):
                    # Preserve variable name as {varname} - these are lookup table references
                    var_name = ast.unparse(value.value)
                    pattern += '{' + var_name + '}'
            return pattern
    return ''


# %%
def analyze_patterns(source_file: Path) -> dict[str, list[dict]]:
    """Analyze all patterns in the file and return detailed metrics.

    Returns: Dict mapping hint groups to list of pattern analysis dicts
    """
    hint_patterns = extract_pattern_info_from_source(source_file)

    results = {}

    for hint_name, patterns in hint_patterns.items():
        pattern_analyses = []

        for idx, (pattern, product_count, full_line) in enumerate(patterns):
            if not pattern:  # Skip empty patterns from dict unpacking
                continue

            literal_count = count_literal_characters(pattern)
            wildcards = count_wildcards(pattern)
            path_depth = count_path_depth(pattern)
            char_classes = count_character_classes(pattern)
            anchoring = check_anchoring(pattern)

            score = calculate_specificity_score(
                pattern,
                literal_count,
                wildcards,
                path_depth,
                char_classes,
                anchoring,
                product_count,
            )

            analysis = {
                'index': idx,
                'pattern': pattern,
                'score': score,
                'full_line': full_line,
            }

            pattern_analyses.append(analysis)

        results[hint_name] = pattern_analyses

    return results


# %%
def detect_ordering_issues(analyses: dict[str, list[dict]]) -> dict[str, bool]:
    """Detect hint groups that have patterns in wrong order.

    Returns: Dict mapping hint groups to whether they have ordering issues
    """
    issues = {}

    for hint_name, patterns in analyses.items():
        has_issue = False

        for i in range(len(patterns) - 1):
            current = patterns[i]
            next_pattern = patterns[i + 1]

            # If a later pattern has higher specificity, it's misordered
            if next_pattern['score'] > current['score']:
                has_issue = True
                break

        issues[hint_name] = has_issue

    return issues


# %%
def print_analysis_report(analyses: dict[str, list[dict]], issues: dict[str, bool]):
    """Print a formatted analysis report with reordered sections."""
    print('=' * 100)
    print('PATTERN SPECIFICITY ANALYSIS REPORT')
    print('=' * 100)
    print()

    # Summary statistics
    total_patterns = sum(len(patterns) for patterns in analyses.values())
    total_hints = len(analyses)
    hints_with_issues = sum(1 for has_issue in issues.values() if has_issue)

    print(f'Total hint groups: {total_hints}')
    print(f'Total patterns analyzed: {total_patterns}')
    print(f'Hint groups with ordering issues: {hints_with_issues}')
    print()

    if hints_with_issues == 0:
        print('✓ No ordering issues detected! All patterns appear to be correctly ordered.')
        print()
        return

    # Show each hint group with issues
    print('=' * 100)
    print('HINT GROUPS WITH ORDERING ISSUES')
    print('=' * 100)
    print()

    for hint_name, patterns in sorted(analyses.items()):
        if not issues.get(hint_name, False):
            continue

        print(f'\n{"=" * 100}')
        print(f"HINT GROUP: '{hint_name}' ({len(patterns)} patterns)")
        print(f'{"=" * 100}\n')

        # Show current order with scores
        print('CURRENT ORDER (needs fixing):')
        print('-' * 100)
        for p in patterns:
            print(f'  Score: {p["score"]:6.1f}  |  {p["pattern"][:85]}')

        print()

        # Sort by score (descending - most specific first)
        sorted_patterns = sorted(patterns, key=lambda x: x['score'], reverse=True)

        # Show corrected order
        print('CORRECTED ORDER (by specificity score):')
        print('-' * 100)
        for p in sorted_patterns:
            print(f'  Score: {p["score"]:6.1f}  |  {p["pattern"][:85]}')

        print()

        # Provide copy-pasteable section
        print('COPY-PASTE THIS SECTION:')
        print('-' * 100)
        for p in sorted_patterns:
            print(p['full_line'])
        print('-' * 100)
        print()


# %%
def main():
    """Main execution function."""
    # Get the path to the module file
    source_file = Path(inspect.getfile(partial_installation_paths))

    print(f'Analyzing: {source_file}')
    print()

    # Perform analysis
    analyses = analyze_patterns(source_file)
    issues = detect_ordering_issues(analyses)

    # Print report
    print_analysis_report(analyses, issues)


# %%
if __name__ == '__main__':
    main()
