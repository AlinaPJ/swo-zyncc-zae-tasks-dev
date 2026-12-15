# Identification

## What does this do

This stage creates SoftwareProducts which cover ConsolidatedDbFeatures, ConsolidatedOemFeatures,
ConsolidatedSoftwareComponents, ConsolidatedSapTransactions, or ConsolidatedEbsResponsibilities.
The created products are also linked to either the ConsolidatedAbstractMachines on which these objects
are located or the ConsolidatedIndividuals related to them.

## Catalog structure

The catalog is a list of sections, each section is a dictionary. Each section
must have the following keys: `'name'`, `'model_class'`, and `'product'`.
Additionally, the following optional keys: `'filters'` and `'validator'`. For all models
which match the filters and pass the validator will be covered by a product as described
by the values for `'product'`. For example:

```python
(
    {
        'name': 'Holodeck at Quarks with Vic Fontaine',
        'model_class': infrastructure.ConsolidatedDbFeature,
        'filters': {
            'name': 'vic fontaine',
            'used': True,
        },
        'product': {
            'name': 'holodeck',
            'publisher': 'cardassian',
            'version': '9',
        },
        'validator': validators.is_only_a_paper_moon,
    },
)
```

The validator function receives the matched model as argument and can raise a ValidationError
if it does not meet the requirements for the product.

The values in the `'product'` dictionary can be functions which receive the matched model as
an argument and should return a value for that field. For example to extract values from the matched model:

```python
'product': {
    'name': ProductName.DATABASE.value,
    'publisher': attrgetter('publisher'),
    'edition': 'enterprise',
    'version': attrgetter('version'),
},
```

## Assigning licenses and updating training data

After the SoftwareProducts are linked to machines a `fmw_details` report is created.
In this report a classifier attempts to determine the required License for the set of products
on a machine. There are some known combinations defined in the `mappings` training data.
For any new combinations the classifier will attempt to suggest a combination of licenses.
In the report these will be marked with `*` and a probability that the license is relevant.

The File Path column lists the paths of the files that directly prove a reported software
component, one path per line. It is blank for components proven by other evidence, such as
SCCM, FNMS or script data, and for components without a directly linked file.

After reviewing these new combinations and correcting the assigned licenses in this
report, the user can assign the reviewed licenses (SoftwareProducts Covering the
SoftwareProducts created earlier) via the Licenses tab in the Tools interface.
Additionally, it is also possible to create new entries for the training data for the newly
encountered combinations of products via the same interface.

### Training data

The `mappings` module contains the training data to predict which licenses are relevant
for a given set of products on a machine. Each key-value pair in this dictionary are one
or more ProductNames mapped to one or more Licenses. For example:

```python
(
    ProductName.DOCUMENTUM_PLATFORM,
    ProductName.WEBLOGIC_SERVER,
    ProductName.WEBLOGIC_SERVER_CLUSTERING,
): (
    License.THIRD_PARTY_APP,
    License.WBL_EE,
),
```
