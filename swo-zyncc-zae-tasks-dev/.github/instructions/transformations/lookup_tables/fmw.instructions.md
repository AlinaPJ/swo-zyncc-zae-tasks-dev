---
description: "Use when editing transformations/lookup_tables/fmw/partial_installation_paths.py — FMW hint key structure, LazyRegex pattern specificity, cross-OS pairing, entry ordering."
applyTo: "transformations/lookup_tables/fmw/**"
---
# FMW lookup tables — partial installation paths: hints, LazyRegex patterns, ordering

Covers `transformations/lookup_tables/fmw/partial_installation_paths.py` and the tables it builds on
in `transformations/lookup_tables/fmw/`. General lookup-table rules:
`.github/instructions/transformations.instructions.md`. Worked examples and the path-batch procedure:
`.github/instructions/transformations/lookup_tables/fmw.authoring.instructions.md`.

`PARTIAL_INSTALLATION_PATHS` maps installation paths to software components. It is the regex
fallback of the exact table `INSTALLATION_PATHS` (`transformations/lookup_tables/fmw/installation_paths.py`)
in `base_validators.is_in_lookup_or_partial` / `base_transformers.lookup_or_partial`, used by the
unix, windows, sccm and generic transformations. The path is normalised with `make_lookup_key`
(lowercase, stripped, invisible characters removed). `is_in_regex_table` / `lookup_regex` then walk
the hints in dict order; for each hint contained in the path they try its regexes in order with
`.search()`. The first regex that matches, in the whole table, wins.

```python
PARTIAL_INSTALLATION_PATHS = {
    'hint': {  # plain lowercase substring, not a regex
        LazyRegex(r'most/specific/pattern'): {...},
        LazyRegex(r'less/specific'): {...},
    },
    '': {...},  # catch-all, last
}
```

## Rules

### Hint keys
- Write each hint as a plain lowercase literal that occurs in every path of its group. It is checked
  with `in`, so regex syntax in a hint (`'wlserver.*'`) only matches that literal text. Tests require
  `make_lookup_key(hint) == hint`.
- Search the file for an existing hint before adding one, and add to it when it covers the paths.
  A repeated hint literal silently replaces the earlier group; ruff F601 (`make linttest`) flags it.
- Pick the most specific literal common to the group, so unrelated paths skip the group quickly.
- Use the `''` catch-all only when no common literal exists: it is tried for every path. Keep it the
  last group.
- Insert a new hint group between groups (alphabetically or next to related hints), never inside
  another group. Group order is priority: an earlier hint whose regex matches beats a later one.

### Patterns
- Use `LazyRegex(r'...')` from `taskrunner.task_utils.utils`
  (zae-taskrunner: `taskrunner/task_utils/utils.py`). Do not use `IgnorecaseLazyRegex`; the path is
  already lowercase.
- Write literal characters in lowercase (escapes such as `\d` are fine): uppercase literals never match.
- Order patterns within a group from most to least specific; a general pattern above a specific one
  makes the specific one unreachable. Add a broader fallback only when needed.
- Keep every pattern unique across the table (enforced by `tests/test_transformations/test_lookup_tables.py`).
- Cross-OS: for each structure write the Linux entry (`/`) and, directly after it, the Windows entry
  (`\\` in a raw string, i.e. one literal backslash). The file does not use a combined `[/\\]`
  separator yet; adopt it only once the file does.
- Variable segments: `.*` for unknown content, `[a-z0-9_-]+` or `[a-z0-9._-]+` for one path segment,
  `/?` for an optional trailing slash. Use `.*` only when the set of values is open-ended.
- For known versions or names, use a dict comprehension over an `ESCAPED_*` table instead of
  duplicating entries:

| Import | Table | Keys |
| --- | --- | --- |
| `from transformations.lookup_tables.fmw.versions import fmw, generic, java, weblogic` | `<module>.ESCAPED_VERSIONS` | FMW, generic, Java, WebLogic versions |
| `from transformations.lookup_tables.fmw import domains` | `domains.ESCAPED_DOMAINS` | WebLogic domain names |
| `from transformations.lookup_tables.fmw import found_products` | `found_products.ESCAPED_PRODUCTS` | Middleware product directory names |
| `from transformations.lookup_tables.fmw import managed_servers` | `managed_servers.ESCAPED_MANAGED_SERVERS` | Managed server names |

  ```python
  **{LazyRegex(rf'/agent_{found_version}/'): {**software.ENTERPRISE_MANAGER_AGENT, **mapped_version}
     for found_version, mapped_version in fmw.ESCAPED_VERSIONS.items()},
  ```

### Mapping values
- Build values from `inventory/software.py` constants (`software.WEBLOGIC_SERVER`,
  `software.ENTERPRISE_MANAGER_AGENT`, `software.ORACLE_JDK`, `software.GENERIC_JRE`, …).
  `software.ORACLE_MIDDLEWARE`, `software.ORACLE_APPLICATION` and `software.ORACLE_DATABASE` need a
  `'name'`. Write an inline `publisher` / `name` / `type` dict only when no constant exists.
- List further products revealed by the same path under `'_'`; `base_loaders.store_software_and_related`
  stores each and relates the main component to it with `Uses`.
- `_references` is a list of `Bib` (`inventory/bibliography.py`); it is removed before storing.
- Map a recognised path that is not a product to `VALID` (`transformations.utils`): no error, nothing stored.
- Mark product mappings you are unsure of for analyst confirmation instead of guessing.

## Key modules
- `transformations/lookup_tables/fmw/partial_installation_paths.py` — `PARTIAL_INSTALLATION_PATHS`.
- `transformations/lookup_tables/fmw/installation_paths.py` — exact-path table, checked first.
- `transformations/lookup_tables/fmw/domains.py`, `transformations/lookup_tables/fmw/found_products.py`,
  `transformations/lookup_tables/fmw/managed_servers.py`, `transformations/lookup_tables/fmw/versions/`
  — name and version tables with their `ESCAPED_*` variants.
- `transformations/base_validators.py` (`is_in_regex_table`, `is_in_lookup_or_partial`),
  `transformations/base_transformers.py` (`lookup_regex`, `lookup_or_partial`).

## Gotchas
- `ESCAPED_*` keys are already `re.escape`d and sorted longest first (`escape_keys` in
  `transformations/utils.py`), and each table ends with a wildcard key (`.*`, or `.*\d.*` for
  versions) mapped to `{}`. A comprehension therefore also matches unknown names or versions, just
  without extra data; a static fallback below it is reached only by paths the wildcard cannot match.
- A hint that is present but whose regexes all fail does not stop the search: later hints, including
  `''`, are still tried.
- Every regex match adds an analyst message ("matched by regex pattern"), so the section shows a
  warning by design.
- A path found in `INSTALLATION_PATHS` never reaches this table.

## Validate
- `make unittests tests=tests.test_transformations.test_lookup_tables` (hints, uniqueness, stripped
  values, `_references`).
- `make unittests tests=tests.test_transformations.test_unix.test_catalog` (likewise `test_windows`,
  `test_sccm`, `test_generic`) and `make linttest`.
- Check sample paths with `base_validators.is_in_regex_table` as shown in the authoring guide.
