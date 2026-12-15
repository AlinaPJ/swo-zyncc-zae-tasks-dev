---
description: "Use when adding/extending FMW installation-path patterns in transformations/lookup_tables/fmw/partial_installation_paths.py from a batch of paths — step-by-step walkthrough, worked examples, templates."
excludeAgent: "code-review"
---
# FMW partial installation paths — authoring guide

Rules: `.github/instructions/transformations/lookup_tables/fmw.instructions.md`. This guide shows how
to turn a batch of analyst-provided paths into entries of `PARTIAL_INSTALLATION_PATHS`
(`transformations/lookup_tables/fmw/partial_installation_paths.py`).

## Step by step: adding patterns from a path batch

1. **Normalise.** Lowercase every path and strip whitespace — this is what `make_lookup_key`
   produces before matching.
2. **Check what already matches.** Run the paths through the lookup (snippet below). Paths already
   matched correctly need no change; a wrong match tells you which hint group and position to fix.
3. **Group.** If the analyst did not group the paths, group them yourself: same product and the same
   constant segments belong together.
4. **Choose the hint.** Take the longest literal substring common to all paths of a group that is
   specific to the product family. Search the file for it; reuse an existing hint group when it fits.
5. **Split constant and variable segments.** Constant segments become literal regex text. Variable
   segments become `.*`, `[a-z0-9_-]+` / `[a-z0-9._-]+`, `/?`, or an `ESCAPED_*` comprehension for
   known versions and names.
6. **Order.** Write the most constrained pattern first; add a broader fallback below it only if needed.
7. **Map.** Pick the `inventory/software.py` constant; add `'_'` sub-components when the path implies
   further products; add `**mapped_version` for versioned comprehensions; use `VALID` for recognised
   non-products. Flag uncertain mappings for the analyst.
8. **Pair OS forms.** Add the Linux entry (`/`) and, directly below, the Windows entry (`\\` in a raw
   string). Follow the convention of the neighbouring entries.
9. **Insert.** Existing hint: at the position that respects specificity. New hint: as a new group
   between existing groups (alphabetically or next to related hints), never inside another group and
   before the `''` catch-all.
10. **Verify.** Re-run the snippet for every path of the batch, then
    `make unittests tests=tests.test_transformations.test_lookup_tables` and `make linttest`.

### Checking paths

With zae-taskrunner on `PYTHONPATH` (as `make unittests` sets it):

```python
from transformations import base_validators
from transformations.lookup_tables.fmw.partial_installation_paths import PARTIAL_INSTALLATION_PATHS

for path in [
    '/u01/app/oracle/agent_13.4.0.0.0/jdk/bin/java',
    r'd:\oracle\agent_13.4.0.0.0\jdk\bin\java',
]:
    value, pattern = base_validators.is_in_regex_table(
        base_validators.make_lookup_key(path), PARTIAL_INSTALLATION_PATHS
    )
    print(path, pattern, value)
```

`(None, None)` means no pattern matched. The returned value still contains `'_'` and
`_references`; the transformer removes `_references` and the loader stores `'_'` entries separately.

## Templates

```python
# Static entry with a sub-component and a reference
LazyRegex(r'/arcsight/connector.*/jre/bin/java'): {
    'publisher': 'arcsight', 'type': SoftwareComponentType.MIDDLEWARE, 'name': 'arcsight connector',
    '_references': [Bib.ARCSIGHT_CONNECTORS_DOCUMENTATION],
    '_': [{**software.GENERIC_JRE}],
},

# Version-parameterised entry
**{LazyRegex(rf'/bip{found_version}/.*/wlserver/'): {
    **software.ORACLE_MIDDLEWARE, 'name': 'business intelligence publisher', **mapped_version,
} for found_version, mapped_version in fmw.ESCAPED_VERSIONS.items()},

# Name-parameterised entry
**{LazyRegex(rf'.*/user_project[s]?/domains/{found_domain}/?'): {
    **software.WEBLOGIC_SERVER, '_': [{**mapped_domain}],
} for found_domain, mapped_domain in domains.ESCAPED_DOMAINS.items()},

# Recognised path that is not a product
LazyRegex(r'/opt/couchbase/.*'): VALID,
```

The existing file writes each entry on one line; follow that layout.

## Worked examples

### Specific before general (`'domains'` group)

```python
'domains': {
    # path must contain a wcc domain AND ucm_server
    LazyRegex(r'.*/u01/app/oracle/middleware/oracle_home/user_projects/domains/[a-z0-9_-]*wcc[a-z0-9_-]*_domain.*/ucm_server.*'): {
        **software.WEBLOGIC_SERVER,
        '_': [{**software.ORACLE_MIDDLEWARE, 'name': 'webcenter content'},
              {**software.ORACLE_MIDDLEWARE, 'name': 'universal content management'}],
    },
    # any wcc domain
    LazyRegex(r'.*/u01/app/oracle/middleware/oracle_home/user_projects/domains/[a-z0-9_-]*wcc[a-z0-9_-]*_domain.*'): {
        **software.WEBLOGIC_SERVER,
        '_': [{**software.ORACLE_MIDDLEWARE, 'name': 'webcenter content'}],
    },
    # ...
},
```

`[a-z0-9_-]*` keeps the variable part inside one path segment.

### Versions with Linux/Windows pairs (`'agent'` group)

```python
'agent': {
    **{LazyRegex(rf'/agent_{found_version}/.*/jdk/bin/java'): {**software.ENTERPRISE_MANAGER_AGENT, **mapped_version, '_': [{**software.ORACLE_JDK}]} for found_version, mapped_version in fmw.ESCAPED_VERSIONS.items()},
    **{LazyRegex(rf'\\agent_{found_version}\\.*\\jdk\\bin\\java'): {**software.ENTERPRISE_MANAGER_AGENT, **mapped_version, '_': [{**software.ORACLE_JDK}]} for found_version, mapped_version in fmw.ESCAPED_VERSIONS.items()},
    **{LazyRegex(rf'/agent_{found_version}/'): {**software.ENTERPRISE_MANAGER_AGENT, **mapped_version} for found_version, mapped_version in fmw.ESCAPED_VERSIONS.items()},
    **{LazyRegex(rf'\\agent_{found_version}\\'): {**software.ENTERPRISE_MANAGER_AGENT, **mapped_version} for found_version, mapped_version in fmw.ESCAPED_VERSIONS.items()},
},
```

The JDK patterns (more specific) come before the bare agent directory; each Linux pattern is
followed by its Windows twin. Because `fmw.ESCAPED_VERSIONS` ends with the wildcard `.*\d.*`, an
unknown agent version still matches, without a version.

### From a batch to entries (illustrative)

Paths from the analyst, one product:

```
/u01/oracle/products/sag/saglogger/jre/bin/java
/u01/oracle/products/sag-2024/saglogger/jre/bin/java
```

- Constant: `/oracle/products/sag`, `/saglogger/jre/bin/java`. Variable: a suffix such as `-2024`.
- Hint: `'sag'` appears in both and already exists in the file, so add to that group.
- No `software.*` constant exists for this product, so an inline dict is used:

```python
'sag': {
    # ... existing entries ...
    LazyRegex(r'/oracle/products/sag[a-z0-9_-]*/saglogger/jre/bin/java'): {
        'publisher': 'software ag', 'name': 'saglogger', 'type': SoftwareComponentType.MIDDLEWARE,
        '_': [{**software.GENERIC_JRE}],
    },
    LazyRegex(r'\\oracle\\products\\sag[a-z0-9_-]*\\saglogger\\jre\\bin\\java'): {
        'publisher': 'software ag', 'name': 'saglogger', 'type': SoftwareComponentType.MIDDLEWARE,
        '_': [{**software.GENERIC_JRE}],
    },
    # broader fallback only after confirming with the analyst
    LazyRegex(r'/sag.*/saglogger/'): {
        'publisher': 'software ag', 'name': 'saglogger', 'type': SoftwareComponentType.MIDDLEWARE,
    },
},
```

## Common mistakes

```python
# WRONG: regex syntax in the hint, uppercase in the hint
'wlserver_.*': {...}
'WebLogic': {...}
# RIGHT
'wlserver': {...}
'weblogic': {...}

# WRONG: the general pattern matches first; the specific one is never reached
LazyRegex(r'/oracle/wls_domains'): {**software.WEBLOGIC_SERVER},
LazyRegex(r'/oracle/wls_domains/.*/osb'): {**software.WEBLOGIC_SERVER, '_': [...]},
# RIGHT
LazyRegex(r'/oracle/wls_domains/.*/osb'): {**software.WEBLOGIC_SERVER, '_': [...]},
LazyRegex(r'/oracle/wls_domains'): {**software.WEBLOGIC_SERVER},
```

- Adding a second group with an existing hint: it replaces the first group.
- Inline `publisher` / `name` / `type` dicts for products that have an `inventory/software.py` constant.
- Hard-coding versions or domain names that an `ESCAPED_*` table already covers.
- Parking patterns under `''` when a literal hint exists.

## Decision checklist

- [ ] Hints are plain lowercase literals; existing hints were reused where possible.
- [ ] No duplicate hint and no duplicate pattern in the table.
- [ ] Patterns are lowercase and ordered most specific first within each group.
- [ ] Linux and Windows entries are paired, following the neighbouring convention.
- [ ] `software.*` constants are used where they exist; `'_'` lists implied products.
- [ ] Versions and names use `ESCAPED_*` comprehensions.
- [ ] New hint groups sit between groups, before `''`; nothing new under `''` unless unavoidable.
- [ ] Every path of the batch was checked with the snippet; uncertain mappings are flagged.
