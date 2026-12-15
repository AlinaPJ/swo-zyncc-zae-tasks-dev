# %%
from zae_data_models import infrastructure, products

from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField

from identification import classifier
from inventory.utils import get_machine_name_field
from shared import consolidated_paths as paths

# %%
INPUT = ['identification']
OUTPUT = ['file~5_machine_profile.xlsx']


# %%
def get_software_products_per_machine(machine):
    # TODO: Any other relations/products that need to be taken into account?
    path_through_software_component = paths.ConsolidatedAbstractMachine.to_software_product_via_software_component
    return [
        *db.get_related(machine, path_through_software_component),
    ]


# %%
def get_machine_profile_view():
    all_product_names = sorted({product.name for product in db.all_iter(products.SoftwareProduct)})

    profiles = {}

    lines = []

    for machine in db.all_iter(infrastructure.ConsolidatedAbstractMachine):
        products_for_machine = get_software_products_per_machine(machine)
        product_names = {product.name for product in products_for_machine}

        product_data = classifier.create_data(products_for_machine)
        known_combination, licenses, probabilities = classifier.get_licenses(product_data)
        if known_combination:
            licenses = ', '.join(licenses)
        else:
            licenses = '*' + ', '.join(
                f'{license} ({int(probability)}%)' for license, probability in zip(licenses, probabilities, strict=True)
            )

        try:
            profile = profiles[tuple(product_data)]
        except KeyError:
            profile = str(len(profiles) + 1)
            profiles[tuple(product_data)] = profile

        product_flags = [
            ReportField(product_name, value='TRUE' if product_name in product_names else 'FALSE')
            for product_name in all_product_names
        ]

        lines.append(
            [
                ReportField('Machine Name', machine, get_machine_name_field(machine)),
                ReportField('Machine Domain', machine, 'domain_name'),
                *product_flags,
                ReportField('License', value=licenses),
                ReportField('Profile', value=profile),
                ReportField('Comments', value=''),
            ],
        )

    header = [
        ReportField('Machine Name'),
        ReportField('Machine Domain'),
        *[ReportField(product_name) for product_name in all_product_names],
        ReportField('License'),
        ReportField('Profile'),
        ReportField('Comments'),
    ]

    return {'header': header, 'data': lines}


# %%
def generate_product_deployment_report():
    with ExcelReport('5_machine_profile.xlsx') as report:
        report.add_styled_data_sheet(
            **get_machine_profile_view(),
            name='Machine Profile',
        )


# %%
def run(*args):
    generate_product_deployment_report()
    return {'file~5_machine_profile.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
