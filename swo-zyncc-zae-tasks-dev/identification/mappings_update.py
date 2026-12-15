# %%
import io

from textwrap import dedent, indent

import pandas

from taskrunner.task_utils.reporting import rename_unnamed_or_nonstring_columns

from identification.mappings import PRODUCT_MAPPING
from inventory.licenses import License
from inventory.products import ProductName


def get_new_training_data_code(excel_file):
    results = set()
    data = pandas.read_excel(
        io.BytesIO(excel_file),
        na_filter=False,
        dtype=str,
        sheet_name='Middleware Configuration',
        header=[2, 3],
        skiprows=[4, 5],
        engine='calamine',
    ).iloc[:, :-1]

    cleaned_data = data.rename(columns=rename_unnamed_or_nonstring_columns)

    grouped_rows = cleaned_data.groupby(
        [
            ('Machine', ''),
            ('Domain Name', ''),
        ],
    )

    for _, rows in grouped_rows:
        assigned_licenses = set(rows[('Licensable Product', 'Name')])
        if not assigned_licenses or any(license.startswith('*') for license in assigned_licenses):
            continue

        product_combination = []
        mapped_products = []

        for product in set(rows[('Software Components', 'Normalized Component')]):
            if product:
                try:
                    product_combination.append(ProductName(product))
                    mapped_products.append(f'ProductName.{ProductName(product).name}')
                except ValueError as error:
                    # Add something to product_combination to ensure it wont match any known entries
                    product_combination.append('this is not a product')
                    mapped_products.append(
                        f'# {error}. Add it to `inventory.products.ProductName` and recreate this data',
                    )
        if tuple(sorted(product_combination)) in PRODUCT_MAPPING:
            # This is a known combination, skip it
            continue

        licenses = []
        for license in assigned_licenses:
            try:
                License[license]
                licenses.append(f'License.{license}')
            except KeyError as error:
                licenses.append(
                    f'# {error} is not a valid License. Add it to `inventory.licenses.License` and recreate this data',
                )

        results.add(
            (
                ',\n                '.join(sorted(mapped_products)),
                ',\n                '.join(sorted(licenses)),
            ),
        )

    code_snippets = []
    for formatted_products, formatted_licenses in results:
        code_snippets.append(
            dedent(
                f"""\
                    (
                        {formatted_products},
                    ): (
                        {formatted_licenses},
                    ),
                """,
            ),
        )
    return indent(''.join(code_snippets), '    ')
