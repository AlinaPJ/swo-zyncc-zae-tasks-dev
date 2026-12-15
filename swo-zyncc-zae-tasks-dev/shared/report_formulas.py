# %%
"""Commonly used report formulas.

Use `report_formulas.Formula` to easily reference common formulas in a report.
To use the formulas in the header of a column use:

    ReportField('Instances', formula=Formula.COUNT_UNIQUE),

To use a formula in a cell in the report use:

    ReportField('Instances', value=Formula.COUNT),

Formulas can contain replacement fields which are filled in when the formulas is
written to the report. The following fields are supported:

- `start_row`: The row number for the first row with data.
- `end_row`: The last row number containing data in the report.
- `start`: A reference to the first data cell in the current column.
- `end`: A reference to the last data cell in the current column.

"""

from enum import StrEnum


class Formula(StrEnum):
    COUNT = '=COUNTA({start}:{end})'
    COUNT_UNIQUE = '=COUNTA(UNIQUE({start}:{end}))'
    COUNT_UNIQUE_NON_BLANK = '=COUNTA(UNIQUE({start}:{end})) - IF(COUNTBLANK({start}:{end}), 1, 0)'
    COUNT_VALID = '=COUNTIF({start}:{end}, "valid")'
    COUNT_YES = '=COUNTIFS({start}:{end}, "Yes")'
    SUBTOTAL_SUM = '=SUBTOTAL(9,{start}:{end})'
    SUM = '=SUM({start}:{end})'
