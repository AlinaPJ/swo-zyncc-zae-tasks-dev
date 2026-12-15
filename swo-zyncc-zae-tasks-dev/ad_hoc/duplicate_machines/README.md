# Duplicate Machines

## What does this do

Generates some test data for the purpose of testing the `duplicate_machines` report in identification.
Each group of machines should share the same name as that is how they will be grouped in the report.
All machines should display the associated evidence file.

It should generate the following abstract machines, raw data models, and associated evidence files:
- 2 machines proven by FNMS InventoryDevices where raw data records have different inventory/script execution dates `fnms_machine`
- 2 machines, one proven by FNMS and the other proven by CPU Queries with different inventory/script execution dates `fnms_cpu_queries_machine`
- 2 machines proven by SCCM `sccm_machine` where one is a standalone physical machine and the other is a VM on a cluster
- 1 machine with no duplicates `machine_1_publisher` (Does NOT show up in the report)
- 2 machines belonging to different publishers `machine_2_publisher` (1 machine with `middleware` publisher should NOT show up in the report)
- 3 machines belonging to different publishers `machine_3_publisher` (1 machine with `middleware` publisher should NOT show up in the report)
- 3 machines with the same virtual configuration `virtual_config_machine`
- 3 machines proven by Snow `snow_machine`
- 2 machines proven by Oracle DB `oracle_db_machine`

## How to use this

1. Run the ad_hoc file
2. Run the `duplicate_machines` report