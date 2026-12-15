# Generate mock metadata file for product name debugging for SCO and RL reports

This ad hoc script automatically generates `product_metadata.json` and `product_type_mapping.json` files to debug the product name mapping functionality
as part of the metadata that will be passed to ZWF (for Interactive Reporting)

## Purpose

This is mainly to debug and test the logic within tasks, as the main logic that generates the metadata and sends it to ZWF will be in taskrunner.
By having this present in tasks, it is easier to debug locally as the actual logic for generating the mapping is in tasks and taskrunner
is only responsible for putting all the pieces together.

## Usage
1. `cd` to the `ad_hoc/get_sco_rl_reports_product_name_mapping` folder
2. Run `python generate_product_mapping_json.py`
3. Check `/data/output/` to verify output

## Output

### `product_metadata.json`
```json
{
  "generated_at": "2026-07-28T15:15:38.462320",
  "reports": {
    "version": "1.0",
    "reports": [
      {
        "report_name": "6_software_compliance_overview_vmware_cluster",
        "sheets": [
          {
            "sheet_name": "SCO - Business Units",
            "columns": [
              "..."
            ]
          },
        ]
      },
    ]
  },
  "product_mapping": [
    {
      "sco_product_type": "Db.ACCESS_MANAGEMENT_SUITE_PLUS",
      "sco_product_group": "Database Products",
      "sco_product_category": "Identity Management Products",
      "sco_product_name": "Access Management Suite Plus",
      "rl_product_type": "License.AMSP",
      "rl_product_category_group": "Fusion Middleware Products",
      "rl_product_sub_category": "Identity Management Products",
      "rl_product_name": "Access Management Suite Plus",
      "rl_product_edition": "n/a"
    },
  ]
}
```

### `product_type_mapping.json`

```json
[
  {
    "sco_product_type": "Db.DATABASE_ENTERPRISE_EDITION",
    "rl_product_type": "License.DB_EE"
  },
  {
    "sco_product_type": "Db.ACTIVE_DATA_GUARD",
    "rl_product_type": "ProductName.ORACLE_DB_OPTION_ACTIVE_DATA_GUARD"
  },
  {
    "sco_product_type": "Db.AUDIT_VAULT_AND_DATABASE_FIREWALL",
    "rl_product_type": null
  },
  {
    "sco_product_type": "Fmw.SOA_SUITE_FOR_ORACLE_MIDDLEWARE",
    "rl_product_type": "License.SOA"
  }
]
```
