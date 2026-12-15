# Reporting Technology Helpers

This folder contains report helper classes for infrastructure technologies such as
VMware, Hyper-V, Oracle Linux KVM, OVM, Solaris Zones, LDOMs, and unclassified
machines.

The helpers are used by the Software Deployment Details report variants. They are
not pipeline tasks and they do not write data to the database. Their job is to read
already-consolidated models, walk graph relationships, and return nested report
rows made from `ReportGroup` and `ReportField` objects.

## Main Pattern

Each file usually contains two things:

1. A `Protocol` class named after the expected report context, for example
   `PhysicalMachineReportContext` or `UnclassifiedMachineReportContext`.
2. A technology service class, for example `PhysicalMachineTechnology` or
   `UnclassifiedMachineTechnology`.

The service classes are called directly from report variants

The first argument, `self`, is the report instance. The `Protocol` describes the
attributes and methods that report instance must provide.

## Context Protocols

The protocol is a lightweight contract for contributors and type checkers. It tells
you what the technology helper expects from a report variant without requiring a
shared base class for every report.

Common report context attributes are:

- `encountered_abstract_machines`: set of machine IDs already emitted in the report.
- `is_microsoft_variant`: whether the caller is the Microsoft SDD variant.
- `sheet_name`: current report sheet name, for example `Windows` or `SQL Server`.
- `sheet_type`: standard SDD sheet type, for example `Complete`, `Database`, or `Middleware`.

Common report context methods are:

- `get_linetype_line(...)`: creates the main child line with Line Type and Source.
- `get_sheet_related_lines(...)`: returns product- or sheet-specific detail groups.
- `get_metric_columns(...)`: returns license metric fields for one or more model IDs.
- `get_oracle_processors_fields(...)`: returns Oracle processor metric fields.
- `get_software_component_counts(...)`: returns software component count fields.
- `join_warnings(...)`: combines report warning strings when supported by the caller.

Only include protocol members that the helper actually uses. If a helper starts
calling another report method, add it to the protocol in the same change.

## Variant Handling

Most helpers support both report variants:

- `identification/reports/software_deployment_details.py`
- `identification/reports/microsoft_software_deployment_details.py`

Use `is_microsoft_variant` to branch when the output shape differs between variants.
When a helper needs constants or functions from the active report module, use
`get_report_module(report)` from `base.py` (conventionally assigned to `report_module`)
instead of importing report modules at module import time. It returns the module that
defines the running report class, which also avoids circular imports.

## Graph Paths

Use paths from `shared.paths` . If an additional path is needed add it there and reference it following the pattern.

## Report Lines And Excel Formulas

Technology helper methods return dictionaries shaped like this:

```python
{
    'data': [
        ReportGroup(...),
    ],
    'children': [
        ...report.get_linetype_line(...),
        ...sheet_related_lines,
    ],
}
```

Keep Excel formulas and sheet-specific `ReportGroup` definitions inside the machine
line method that emits them. This is the current style used by the technology
helpers. If formula groups are extracted into helper methods, do that consistently
for the affected technology area rather than introducing a one-off helper for a
single branch.

## Encountered Machines

Reports use `encountered_abstract_machines` to avoid duplicate machine rows. A helper
should add a machine ID when it has decided that machine belongs to the technology
area being emitted, or when a related child machine has already been accounted for.

Check nearby technology implementations before changing this behavior. Some helpers
delay marking a host or VM as encountered because another technology, such as KVM or
Solaris Zones, may emit it later in a specific section.

## Adding A Technology Helper

1. Start from the report method that currently owns the technology logic.
2. Move one small behavior slice into `identification/reporting_utils/technologies/`.
3. Define a protocol with only the report attributes and methods that slice needs.
4. Pass the report instance explicitly as the first argument.
5. Keep report-specific formulas inside the line method that emits them.
6. Reuse `BaseTechnology` for common display and metric helpers.
7. Use existing paths from `shared.paths`; add new paths there only when no suitable
   traversal exists.
8. Add focused tests under `tests/test_identification/test_reporting_utils/test_technologies/`.

When tests are available, run them using:

`make coveragetest skip_database=false skip_regression='true'`

(for unittests only can set skip_regression to false if you also want to run regression tests)

and then run lint tests:

`make linttest`