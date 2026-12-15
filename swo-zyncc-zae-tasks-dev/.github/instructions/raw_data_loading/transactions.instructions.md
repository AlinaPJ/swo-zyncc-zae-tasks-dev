---
description: "Use when changing transaction-based raw data loading in raw_data_loading/transactions/ — multi-row headers, tuple mappings, the pre_processor hook."
applyTo: "raw_data_loading/transactions/**"
---
# Transactions raw data loading — multi-row headers and the pre_processor hook

Covers `raw_data_loading/transactions/` (currently the Software Entitlement Overview workbook). It
adds to `.github/instructions/raw_data_loading.instructions.md`; format reference in
`raw_data_loading/README.md` ("Catalog for xlsx").

## Rules

- With two or more `header_rows`, write every `mapping` and `ignored_columns` key as a tuple with one
  element per header row; an empty header cell is `''` (Purchase details: `('', 'Entitlement')`,
  `('SAM tools', 'PO Number')`; Price list: `('Category', '')`, `('License list value (USD)', 'NUP')`).
- Map or ignore every non-empty column: for multi-row headers `apply_column_mapping_to_data` looks up
  each column directly, so an unknown tuple raises `KeyError` (unhandled error), not only the
  `MappingKeyNotFoundError` status.
- Write the tuples as pandas produces them, after any `pre_processor`. pandas forward-fills an empty
  group-header cell from the cell to its left, so a column after a merged group inherits the group
  label (e.g. `CSI` becomes `('SAM tools', 'CSI')` instead of `('', 'CSI')`).
- Use `pre_processor` only as a last resort, when standard xlsx loading yields wrong column headers
  because of the file structure (merged cells). Never use it to transform data — that belongs in
  `transformations/`.
- A `pre_processor` has the signature `(section_data, evidence_file, *, sheet_name, header_rows)` and
  returns the corrected `DataFrame`. Reference it directly in the catalog, without `partial()`:
  `process_xlsx` passes `sheet_name` and `header_rows` from the section. `CatalogTestMixin` checks the
  signature binds.
- Atomic deployment: when a `pre_processor` changes column tuples (e.g. `('SAM tools', 'CSI')` →
  `('', 'CSI')`), update `mapping` and `ignored_columns` in the same commit; a mismatch raises
  `KeyError` at runtime with no fallback.
- Give each new transactions catalog a `CatalogTestMixin` subclass in
  `tests/test_raw_data_loading/test_transactions/`, and test a new `pre_processor` against small
  generated workbooks (see `NormalizeEntitlementHeadersTestCase`).

## Key modules

- `raw_data_loading/transactions/software_entitlement_overview/catalog.py` — `Price list` and
  `Purchase details` sections, `PURCHASE_DETAIL_MAPPING`.
- `raw_data_loading/transactions/software_entitlement_overview/processors.py` —
  `normalize_entitlement_headers` (the `pre_processor`) and `process_xlsx_data`.
- `raw_data_loading/transactions/software_entitlement_overview/software_entitlement_overview_xlsx.py`
  — the task.
- `raw_data_loading/utils.py` — `process_xlsx` (order: parse, `pre_processor`, `lower_case_header`,
  `Unnamed: …` → `''`, mandatory `header` check, drop all-empty columns, mapping, processor).

## Gotchas

- `normalize_entitlement_headers` reads the merged ranges with openpyxl: cells inside a merge keep
  the merge's top-left value, other empty cells become `''`. It returns `.xls` files unchanged
  (openpyxl cannot read them), so their headers keep pandas' forward-fill.
- `PURCHASE_DETAIL_MAPPING` maps both `('SAM tools', …)` and `('', …)` variants of the SAM tools
  columns to the same fields; keep both when editing.
- The Price list section passes `fill_missing=True`: `process_xlsx_data` forward-fills
  `product_group` and `category` down the rows. This is row data, unrelated to header forward-fill.
- `process_xlsx_data` drops all-empty rows, skips empty cells and lowercases and strips values.
- The task raises `UserInputRequired` when a data set contains more than one Software Entitlement
  Overview: only one can be used.

## Validate

- `make unittests tests=tests.test_raw_data_loading.test_transactions.test_software_entitlement_overview`
  (catalog test and `normalize_entitlement_headers` tests).
- `make linttest`.
