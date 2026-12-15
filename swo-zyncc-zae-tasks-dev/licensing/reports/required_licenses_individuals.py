# %%
import math

from zae_data_models import licensing

from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField

from licensing.quantifiers import get_quantifier

# %%
INPUT = ['quantifications']
OUTPUT = ['file~7_required_licenses_individuals.xlsx']


# %%
def get_required_license_summary():
    lines = [
        [
            ReportField('Publisher', value=quantification.publisher.upper() if quantification.publisher else None),
            ReportField('Product Name', value=quantification.name.upper() if quantification.name else None),
            ReportField('Metric', value=get_quantifier(quantification.quantifier).category.value),
            ReportField('Quantity', value=quantification.quantity if quantification.quantity != math.inf else 'error'),
        ]
        for quantification in db.filter_iter(licensing.RequiredLicense, level=licensing.QuantificationLevel.INDIVIDUAL)
        if quantification.quantity
    ]

    header = [
        ReportField('Publisher'),
        ReportField('Product Name'),
        ReportField('Metric'),
        ReportField('Quantity'),
    ]

    return {'data': lines, 'header': header}


# %%
def generate_report():
    with ExcelReport('7_required_licenses_individuals.xlsx') as report:
        report.add_styled_data_sheet(
            **get_required_license_summary(),
            name='Required Licenses Summary',
        )


# %%
def run(*args):
    generate_report()

    return {'file~7_required_licenses_individuals.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
