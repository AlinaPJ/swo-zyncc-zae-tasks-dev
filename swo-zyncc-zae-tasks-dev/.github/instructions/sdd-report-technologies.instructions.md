---
description: "Use when changing Software Deployment Details reports, microsoft_software_deployment_details.py, software_deployment_details.py, reporting technologies, hardware logic, virtualization logic, or technology-specific report behavior."
applyTo: "identification/reports/microsoft_software_deployment_details.py, identification/reports/software_deployment_details.py, identification/reporting_utils/technologies/**"
---
# Software Deployment Details — technology helpers

The Software Deployment Details (SDD) reports share hardware, virtualization and technology-specific
logic through `identification/reporting_utils/technologies/` (overview:
`identification/reporting_utils/technologies/README.md`). Ruff and lint do not detect duplicated
report logic, so these rules prevent it. Identification rules also apply
(`.github/instructions/identification.instructions.md`).

## Rules

- Classify the requested change first: hardware, virtualization, host/guest, machine-classification
  or other technology-specific logic belongs in a helper; report-wide layout, headers, pricing
  sheets and column mappings stay in the report module.
- Implement or extend the matching helper in `identification/reporting_utils/technologies/`
  instead of adding the same logic to several report modules. If no helper exists for the
  technology, create one there and call it from the report that needs it.
- Pass the report instance explicitly as the first argument to helper methods.
- Define or update the helper's `Protocol` with only the report attributes and methods the helper
  uses; add a member in the same change when the helper starts using it.
- Get report-module constants or functions through `get_report_module(report)`
  (`identification/reporting_utils/technologies/base.py`), not module-level imports of report
  modules — this avoids circular imports and picks the running variant.
- Keep Excel formulas and sheet-specific `ReportGroup` definitions inside the machine-line method
  that emits them, unless refactoring the whole affected technology area consistently.
- Preserve existing `select_related` paths and ordering when extracting report code. Do not replace
  a report-specific query with a broader superset unless the report owner accepts the behavior and
  performance change.
- Check nearby helpers before changing when a machine ID is added to
  `encountered_abstract_machines`; some helpers delay it because another technology section emits
  the machine later.
- Reuse paths from `shared/consolidated_paths.py`; add a path to the registry only when no suitable
  traversal exists.
- Update focused tests under `tests/test_identification/test_reporting_utils/test_technologies/`
  when helper behavior changes.

## Validate

- `make unittests tests=tests.test_identification.test_reporting_utils.test_technologies.test_<technology>`
  (one module per run; a package name does not recurse).
- `make unittests tests=tests.test_identification.test_reports.test_software_deployment_details`
  and `tests.test_identification.test_reports.test_microsoft_software_deployment_details`.
- `make linttest`.
